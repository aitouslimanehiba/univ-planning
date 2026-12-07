import json
import os
import shutil
import threading
import uuid
from datetime import datetime

import webview
from flask import Flask, redirect, render_template, request, send_file, session, url_for

from config.database_manager import DatabaseManager
from config.settings import CRENEAUX_HORAIRES, JOURS_SEMAINE
from controllers.admin_controller import AdminController
from controllers.auth_controller import AuthController
from controllers.etud_controller import EtudController
from controllers.prof_controller import ProfController
from services.export_service import ExportService

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "UNIV_tanger_secret_key_2026")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FOLDER = os.path.join(BASE_DIR, "database")
BACKUPS_FOLDER = os.path.join(BASE_DIR, "backups")

db = DatabaseManager(db_folder=DB_FOLDER)
auth_ctrl = AuthController(db)
export_service = ExportService(db)
main_window = None


def sauvegarder_collection(table, items):
    if hasattr(db, "save_all"):
        return db.save_all(table, items)
    if hasattr(db, "save_table"):
        return db.save_table(table, items)
    if hasattr(db, "write_all"):
        return db.write_all(table, items)

    os.makedirs(DB_FOLDER, exist_ok=True)
    chemin = os.path.join(DB_FOLDER, f"{table}.json")
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def _dedupliquer_par_id(items):
    vus = set()
    resultat = []
    for item in items:
        if not isinstance(item, dict):
            continue
        item_id = str(item.get("id", "")).strip()
        cle = item_id.lower()
        if cle and cle in vus:
            continue
        if cle:
            vus.add(cle)
        resultat.append(item)
    return resultat


def get_referentiels():
    users = {
        str(u.get("id")): f"{u.get('prenom', '')} {u.get('nom', '')}".strip()
        for u in db.get_all("utilisateurs")
    }
    enseignants = []
    for e in db.get_all("enseignants"):
        uid = str(e.get("utilisateur_id", e.get("id")))
        enseignants.append(
            {
                "id": e.get("id"),
                "nom": users.get(uid, e.get("nom", e.get("id"))),
            }
        )

    return {
        "filieres": _dedupliquer_par_id(db.get_all("filieres")),
        "groupes": _dedupliquer_par_id(db.get_all("groupes")),
        "salles": _dedupliquer_par_id(db.get_all("salles")),
        "matieres": _dedupliquer_par_id(db.get_all("matieres")),
        "enseignants": _dedupliquer_par_id(enseignants),
    }


def enrichir_seances(seances):
    matieres = {
        str(m.get("id")): m.get("nom", m.get("id")) for m in db.get_all("matieres")
    }
    salles = {str(s.get("id")): s.get("nom", s.get("id")) for s in db.get_all("salles")}
    filieres = {
        str(f.get("id")): f.get("nom", f.get("id")) for f in db.get_all("filieres")
    }
    groupes_obj = {str(g.get("id")): g for g in db.get_all("groupes")}
    users = {
        str(u.get("id")): f"{u.get('prenom', '')} {u.get('nom', '')}".strip()
        for u in db.get_all("utilisateurs")
    }
    profs = {
        str(e.get("id")): users.get(
            str(e.get("utilisateur_id", e.get("id"))), e.get("nom", e.get("id"))
        )
        for e in db.get_all("enseignants")
    }

    res = []
    for s in seances:
        item = dict(s)
        grp = groupes_obj.get(str(s.get("groupe_id")), {})
        fid = (s.get("filiere_id") or grp.get("filiere_id") or "").strip()
        item["filiere_id"] = fid
        item["filiere_nom"] = filieres.get(str(fid), fid)
        item["matiere_nom"] = matieres.get(
            str(s.get("matiere_id")), s.get("matiere_id") or "Non définie"
        )
        item["salle_nom"] = salles.get(
            str(s.get("salle_id")), s.get("salle_id") or "Non définie"
        )
        item["groupe_nom"] = grp.get(
            "nom", s.get("groupe_id") or "Groupe non défini"
        )
        item["enseignant_nom"] = profs.get(
            str(s.get("enseignant_id")), s.get("enseignant_id") or "Non défini"
        )
        res.append(item)
    return res


def enrichir_demandes(demandes):
    salles = {str(s.get("id")): s.get("nom", s.get("id")) for s in db.get_all("salles")}
    groupes = {
        str(g.get("id")): g.get("nom", g.get("id")) for g in db.get_all("groupes")
    }
    users = {
        str(u.get("id")): f"{u.get('prenom', '')} {u.get('nom', '')}".strip()
        for u in db.get_all("utilisateurs")
    }
    profs = {
        str(e.get("id")): users.get(
            str(e.get("utilisateur_id", e.get("id"))), e.get("nom", e.get("id"))
        )
        for e in db.get_all("enseignants")
    }

    res = []
    for d in demandes:
        item = dict(d)
        item["enseignant_nom"] = profs.get(
            str(d.get("enseignant_id")), d.get("enseignant_id", "")
        )
        item["groupe_nom"] = groupes.get(
            str(d.get("groupe_id")), d.get("groupe_id", "")
        )
        item["salle_nom"] = salles.get(str(d.get("salle_id")), d.get("salle_id", ""))
        res.append(item)
    return res


def verifier_conflit_seance(
    jour, creneau, salle_id, enseignant_id, groupe_id, ignorer_seance_id=None
):
    for s in db.get_all("seances"):
        if ignorer_seance_id and str(s.get("id")) == str(ignorer_seance_id):
            continue
        if s.get("statut") not in ("confirmee", "confirmée", None):
            continue
        if s.get("jour") == jour and s.get("creneau") == creneau:
            if str(s.get("salle_id")) == str(salle_id):
                return f"Conflit Salle : la salle {salle_id} est déjà occupée le {jour} ({creneau})."
            if str(s.get("enseignant_id")) == str(enseignant_id):
                return f"Conflit Enseignant : l'enseignant {enseignant_id} assure déjà un cours le {jour} ({creneau})."
            if str(s.get("groupe_id")) == str(groupe_id):
                return f"Conflit Groupe : le groupe {groupe_id} a déjà une séance le {jour} ({creneau})."
    return None


def get_current_user():
    if "email" not in session or "mdp" not in session:
        return None
    succes, _, user = auth_ctrl.se_connecter(session["email"], session["mdp"])
    return user if succes else None


@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        mdp = request.form.get("mdp") or ""
        succes, message, user = auth_ctrl.se_connecter(email, mdp)
        if succes:
            session.clear()
            session["email"] = email
            session["mdp"] = mdp
            session["role"] = user.role
            return redirect(url_for("dashboard"))
        error = message
    return render_template("login.html", error=error)


@app.route("/dashboard")
def dashboard():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    msg = request.args.get("msg")
    err = request.args.get("err")
    filiere_selectionnee = (request.args.get("filiere_id") or "").strip()
    stats, demandes, mes_demandes = None, [], []
    etudiants_liste, enseignants_liste, filieres_detaillees = [], [], []

    if user.role == "administrateur":
        admin_ctrl = AdminController(db)
        seances_confirmees = [
            s
            for s in db.get_all("seances")
            if s.get("statut") in ("confirmee", "confirmée", None)
        ]
        seances = list(seances_confirmees)
        groupe_to_filiere = {
            str(g.get("id")): (g.get("filiere_id") or "").strip()
            for g in db.get_all("groupes")
        }
        if filiere_selectionnee:
            seances = [
                s
                for s in seances
                if (
                    (s.get("filiere_id") or "").strip()
                    or groupe_to_filiere.get(str(s.get("groupe_id")), "")
                )
                == filiere_selectionnee
            ]

        toutes_seances_enrichies = enrichir_seances(seances_confirmees)
        for f in _dedupliquer_par_id(db.get_all("filieres")):
            fid = str(f.get("id"))
            f_groupes = [
                g for g in db.get_all("groupes") if str(g.get("filiere_id")) == fid
            ]
            f_seances = [
                s
                for s in toutes_seances_enrichies
                if (
                    (s.get("filiere_id") or "").strip()
                    or groupe_to_filiere.get(str(s.get("groupe_id")), "")
                )
                == fid
            ]
            filieres_detaillees.append(
                {
                    **f,
                    "groupes": f_groupes,
                    "seances": f_seances,
                    "nb_seances": len(f_seances),
                }
            )

        stats = admin_ctrl.statistiques_occupation()
        demandes = enrichir_demandes(admin_ctrl.lister_demandes_reservation())
        etudiants_liste = admin_ctrl.lister_etudiants()
        enseignants_liste = admin_ctrl.lister_enseignants()
    elif user.role == "enseignant":
        seances = ProfController(db, user).consulter_emploi_du_temps()
        prof_id = getattr(user, "enseignant_id", None) or next(
            (
                e["id"]
                for e in db.get_all("enseignants")
                if str(e.get("utilisateur_id")) == str(user.id)
            ),
            user.id,
        )
        mes_demandes = enrichir_demandes(
            [
                r
                for r in db.get_all("reservations")
                if str(r.get("enseignant_id")) == str(prof_id)
            ]
        )
    else:
        seances = EtudController(db, user).consulter_emploi_du_temps()

    return render_template(
        "dashboard.html",
        nom=user.nom_complet(),
        role=user.role,
        seances=enrichir_seances(seances),
        filieres=filieres_detaillees,
        stats=stats,
        demandes=demandes,
        mes_demandes=mes_demandes,
        etudiants_liste=etudiants_liste,
        enseignants_liste=enseignants_liste,
        msg=msg,
        err=err,
        jours=JOURS_SEMAINE,
        creneaux=CRENEAUX_HORAIRES,
        salles_trouvees=None,
        filiere_selectionnee=filiere_selectionnee,
        ref=get_referentiels(),
    )


@app.route("/admin/backup")
def admin_backup():
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))
    os.makedirs(BACKUPS_FOLDER, exist_ok=True)
    horodatage = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(BACKUPS_FOLDER, f"db_{horodatage}")
    shutil.copytree(DB_FOLDER, dest, dirs_exist_ok=True)
    return redirect(url_for("dashboard", msg=f"Sauvegarde créée dans {dest}"))


@app.route("/admin/generer", methods=["POST"])
def admin_generer():
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))
    filiere_id = (request.form.get("filiere_id") or "").strip()
    res = AdminController(db).lancer_generation_edt(filiere_id)
    return redirect(
        url_for(
            "dashboard",
            filiere_id=filiere_id,
            msg=f"{res.get('creees', 0)} séance(s) générée(s) automatiquement.",
        )
    )


@app.route("/admin/reinitialiser_filiere", methods=["POST"])
def admin_reinitialiser_filiere():
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))

    filiere_id = (request.form.get("filiere_id") or "").strip()
    if not filiere_id:
        return redirect(
            url_for("dashboard", err="Veuillez choisir une filière à réinitialiser.")
        )

    groupes_filiere = {
        str(g.get("id"))
        for g in db.get_all("groupes")
        if (g.get("filiere_id") or "").strip() == filiere_id
    }
    seances_avant = db.get_all("seances")
    seances_restantes = [
        s
        for s in seances_avant
        if not (
            (s.get("filiere_id") or "").strip() == filiere_id
            or str(s.get("groupe_id")) in groupes_filiere
        )
    ]
    supprimees = len(seances_avant) - len(seances_restantes)
    sauvegarder_collection("seances", seances_restantes)
    return redirect(
        url_for(
            "dashboard",
            msg=f"{supprimees} séance(s) supprimée(s) pour la filière {filiere_id}.",
        )
    )


@app.route("/admin/ajouter_seance", methods=["POST"])
def admin_ajouter_seance():
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))

    jour = (request.form.get("jour") or "").strip()
    creneau = (request.form.get("creneau") or "").strip()
    type_seance = (request.form.get("type_seance") or "Cours").strip()
    matiere_id = (request.form.get("matiere_id") or "").strip()
    enseignant_id = (request.form.get("enseignant_id") or "").strip()
    groupe_id = (request.form.get("groupe_id") or "").strip()
    salle_id = (request.form.get("salle_id") or "").strip()

    if not all([jour, creneau, matiere_id, enseignant_id, groupe_id, salle_id]):
        return redirect(
            url_for(
                "dashboard",
                err="Veuillez remplir tous les champs obligatoires de la séance.",
            )
        )

    grp = db.get_by_id("groupes", groupe_id)
    filiere_id = (
        request.form.get("filiere_id")
        or (grp.get("filiere_id", "") if isinstance(grp, dict) else "")
    ).strip()

    conflit = verifier_conflit_seance(jour, creneau, salle_id, enseignant_id, groupe_id)
    if conflit:
        return redirect(url_for("dashboard", filiere_id=filiere_id, err=conflit))

    seances = db.get_all("seances")
    nouvelle_seance = {
        "id": f"SEA_{uuid.uuid4().hex[:6].upper()}",
        "filiere_id": filiere_id,
        "jour": jour,
        "creneau": creneau,
        "type_seance": type_seance,
        "matiere_id": matiere_id,
        "enseignant_id": enseignant_id,
        "groupe_id": groupe_id,
        "salle_id": salle_id,
        "statut": "confirmee",
    }
    seances.append(nouvelle_seance)
    sauvegarder_collection("seances", seances)
    return redirect(
        url_for(
            "dashboard",
            filiere_id=filiere_id,
            msg=f"Séance {nouvelle_seance['id']} enregistrée dans la base de données.",
        )
    )


@app.route("/admin/modifier_seance/<seance_id>", methods=["POST"])
def admin_modifier_seance(seance_id):
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))

    seances = db.get_all("seances")
    index = next(
        (i for i, s in enumerate(seances) if str(s.get("id")) == str(seance_id)), None
    )
    if index is None:
        return redirect(url_for("dashboard", err="Séance introuvable."))

    courante = seances[index]
    jour = (request.form.get("jour") or courante.get("jour", "")).strip()
    creneau = (request.form.get("creneau") or courante.get("creneau", "")).strip()
    type_seance = (
        request.form.get("type_seance") or courante.get("type_seance", "Cours")
    ).strip()
    matiere_id = (
        request.form.get("matiere_id") or courante.get("matiere_id", "")
    ).strip()
    enseignant_id = (
        request.form.get("enseignant_id") or courante.get("enseignant_id", "")
    ).strip()
    groupe_id = (request.form.get("groupe_id") or courante.get("groupe_id", "")).strip()
    salle_id = (request.form.get("salle_id") or courante.get("salle_id", "")).strip()

    conflit = verifier_conflit_seance(
        jour, creneau, salle_id, enseignant_id, groupe_id, ignorer_seance_id=seance_id
    )
    if conflit:
        return redirect(url_for("dashboard", err=conflit))

    seances[index] = {
        **courante,
        "jour": jour,
        "creneau": creneau,
        "type_seance": type_seance,
        "matiere_id": matiere_id,
        "enseignant_id": enseignant_id,
        "groupe_id": groupe_id,
        "salle_id": salle_id,
        "statut": "confirmee",
    }
    sauvegarder_collection("seances", seances)
    return redirect(url_for("dashboard", msg=f"Séance {seance_id} mise à jour."))


@app.route("/admin/supprimer_seance/<seance_id>", methods=["POST", "GET"])
def admin_supprimer_seance(seance_id):
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))
    seances = [s for s in db.get_all("seances") if str(s.get("id")) != str(seance_id)]
    sauvegarder_collection("seances", seances)
    return redirect(url_for("dashboard", msg="Séance supprimée du planning."))


@app.route("/admin/ajouter_salle", methods=["POST"])
def admin_ajouter_salle():
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))
    try:
        capacite = int(request.form.get("capacite", "0"))
    except ValueError:
        return redirect(url_for("dashboard", err="La capacité doit être un entier valide."))

    eq = [
        e.strip() for e in request.form.get("equipements", "").split(",") if e.strip()
    ]
    AdminController(db).ajouter_salle(
        (request.form.get("id") or "").strip(),
        (request.form.get("nom") or "").strip(),
        (request.form.get("type") or "").strip(),
        capacite,
        eq,
    )
    return redirect(url_for("dashboard", msg="Salle ajoutée avec succès."))


@app.route("/admin/ajouter_referentiel", methods=["POST"])
def admin_ajouter_referentiel():
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))

    type_ref = (request.form.get("type_ref") or "").strip()
    item_id = (request.form.get("id") or "").strip()
    nom = (request.form.get("nom") or "").strip()
    extra = (request.form.get("extra") or "").strip()

    if not item_id or not nom:
        return redirect(
            url_for("dashboard", err="L'identifiant et le nom sont requis.")
        )

    mapping = {
        "filiere": ("filieres", {"id": item_id, "nom": nom, "cycle": extra or "Licence"}, "Filière"),
        "groupe": ("groupes", {"id": item_id, "nom": nom, "filiere_id": extra}, "Groupe"),
        "matiere": ("matieres", {"id": item_id, "nom": nom, "filiere_id": extra}, "Matière"),
    }
    if type_ref not in mapping:
        return redirect(url_for("dashboard", err="Type de référentiel invalide."))

    table, payload, libelle = mapping[type_ref]
    items = db.get_all(table)
    if any(str(x.get("id")).strip().lower() == item_id.lower() for x in items):
        return redirect(url_for("dashboard", err=f"{libelle} {item_id} existe déjà."))

    items.append(payload)
    sauvegarder_collection(table, items)
    return redirect(url_for("dashboard", msg=f"{libelle} {nom} ajoutée."))


@app.route("/admin/ajouter_etudiant", methods=["POST"])
def admin_ajouter_etudiant():
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))
    ok, message = AdminController(db).ajouter_etudiant(
        request.form.get("nom", ""),
        request.form.get("prenom", ""),
        request.form.get("email", ""),
        request.form.get("mot_de_passe", ""),
        request.form.get("cne", ""),
        request.form.get("filiere_id", ""),
        request.form.get("groupe_id", ""),
    )
    return redirect(
        url_for("dashboard", msg=message if ok else None, err=None if ok else message)
    )


@app.route("/admin/ajouter_enseignant", methods=["POST"])
def admin_ajouter_enseignant():
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))
    ok, message = AdminController(db).ajouter_enseignant(
        request.form.get("nom", ""),
        request.form.get("prenom", ""),
        request.form.get("email", ""),
        request.form.get("mot_de_passe", ""),
        request.form.get("departement", ""),
        request.form.get("specialite", ""),
    )
    return redirect(
        url_for("dashboard", msg=message if ok else None, err=None if ok else message)
    )


@app.route("/admin/supprimer_utilisateur/<utilisateur_id>", methods=["POST", "GET"])
def admin_supprimer_utilisateur(utilisateur_id):
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))
    _, message = AdminController(db).supprimer_utilisateur(utilisateur_id)
    return redirect(url_for("dashboard", msg=message))


@app.route("/admin/reservation/<res_id>/<decision>", methods=["POST", "GET"])
def admin_decision_res(res_id, decision):
    user = get_current_user()
    if not user or user.role != "administrateur":
        return redirect(url_for("login"))
    _, msg = AdminController(db).traiter_reservation(res_id, decision)
    return redirect(url_for("dashboard", msg=msg))


@app.route("/export/<fmt>")
def export_edt(fmt):
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    if user.role == "administrateur":
        seances = db.find("seances", statut="confirmee")
        filiere_id = request.args.get("filiere_id")
        groupe_id = request.args.get("groupe_id")
        if filiere_id:
            groupe_to_filiere = {
                str(g.get("id")): g.get("filiere_id") for g in db.get_all("groupes")
            }
            seances = [
                s
                for s in seances
                if (
                    s.get("filiere_id")
                    or groupe_to_filiere.get(str(s.get("groupe_id")))
                )
                == filiere_id
            ]
        if groupe_id:
            seances = [s for s in seances if str(s.get("groupe_id")) == str(groupe_id)]
    elif user.role == "enseignant":
        seances = ProfController(db, user).consulter_emploi_du_temps()
    else:
        seances = EtudController(db, user).consulter_emploi_du_temps()

    if fmt == "pdf":
        chemin_temp = export_service.exporter_pdf(seances)
        ext, filtre = "pdf", ("Fichiers PDF (*.pdf)",)
    elif fmt == "excel":
        chemin_temp = export_service.exporter_excel(seances)
        ext, filtre = "xlsx", ("Fichiers Excel (*.xlsx)",)
    else:
        chemin_temp = export_service.exporter_image(seances)
        ext, filtre = "png", ("Images PNG (*.png)",)

    if main_window is not None:
        nom_defaut = f"Emploi_Du_Temps_UNIV_{datetime.now().strftime('%Y%m%d')}.{ext}"
        destination = main_window.create_file_dialog(
            webview.SAVE_DIALOG, save_filename=nom_defaut, file_types=filtre
        )
        if destination:
            dest_path = (
                destination[0]
                if isinstance(destination, (list, tuple))
                else destination
            )
            shutil.copyfile(chemin_temp, dest_path)
            return redirect(
                url_for(
                    "dashboard",
                    msg=f"Export enregistré : {os.path.basename(dest_path)}",
                )
            )
        return redirect(url_for("dashboard", msg="Exportation annulée."))

    return send_file(chemin_temp, as_attachment=True)


@app.route("/rechercher_salle", methods=["POST"])
def rechercher_salle():
    user = get_current_user()
    if not user:
        return redirect(url_for("login"))

    jour = request.form.get("jour")
    creneau = request.form.get("creneau")
    try:
        cap = int(request.form.get("capacite", "1"))
    except ValueError:
        cap = 1
    eq = [
        e.strip() for e in request.form.get("equipements", "").split(",") if e.strip()
    ]

    if user.role == "enseignant":
        ctrl = ProfController(db, user)
        salles = ctrl.rechercher_salle(jour, creneau, cap, eq)
        seances = ctrl.consulter_emploi_du_temps()
    elif user.role == "etudiant":
        ctrl = EtudController(db, user)
        salles = ctrl.rechercher_salle_revision(jour, creneau, cap)
        seances = ctrl.consulter_emploi_du_temps()
    else:
        return redirect(
            url_for("dashboard", msg="Réservé aux enseignants et étudiants.")
        )

    return render_template(
        "dashboard.html",
        nom=user.nom_complet(),
        role=user.role,
        seances=enrichir_seances(seances),
        filieres=[],
        stats=None,
        demandes=[],
        mes_demandes=[],
        etudiants_liste=[],
        enseignants_liste=[],
        msg=None,
        err=None,
        jours=JOURS_SEMAINE,
        creneaux=CRENEAUX_HORAIRES,
        salles_trouvees=salles,
        jour_selectionne=jour,
        creneau_selectionne=creneau,
        filiere_selectionnee="",
        ref=get_referentiels(),
    )


@app.route("/prof/reserver", methods=["POST"])
def prof_reserver():
    user = get_current_user()
    if not user or user.role != "enseignant":
        return redirect(url_for("login"))
    msg = ProfController(db, user).demander_reservation(
        request.form.get("groupe_id"),
        request.form.get("salle_id"),
        request.form.get("date"),
        request.form.get("creneau"),
        request.form.get("motif"),
    )
    return redirect(url_for("dashboard", msg=msg))


@app.route("/prof/indisponibilite", methods=["POST"])
def prof_indispo():
    user = get_current_user()
    if not user or user.role != "enseignant":
        return redirect(url_for("login"))
    msg = ProfController(db, user).signaler_indisponibilite_et_reajuster(
        request.form.get("jour"),
        request.form.get("creneau"),
        request.form.get("motif"),
    )
    return redirect(url_for("dashboard", msg=msg))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


def start_server():
    app.run(host="127.0.0.1", port=5000, use_reloader=False)


if __name__ == "__main__":
    t = threading.Thread(target=start_server, daemon=True)
    t.start()
    main_window = webview.create_window(
        "UNIV Mon Campus", "http://127.0.0.1:5000", width=1380, height=860
    )
    webview.start()