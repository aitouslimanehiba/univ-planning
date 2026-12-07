import uuid
from datetime import datetime
from config.database_manager import DatabaseManager
from services.scheduler_service import SchedulerService


class AdminController:
    def __init__(self, db: DatabaseManager):
        self.db = db
        self.scheduler = SchedulerService(db)

    def _seances_confirmees(self) -> list:
        return [
            s for s in self.db.get_all("seances")
            if s.get("statut") in ("confirmee", "confirmée", None)
        ]

    def lancer_generation_edt(self, filiere_id: str) -> dict:
        return self.scheduler.generer_emploi_du_temps(filiere_id)

    def ajouter_salle(self, id: str, nom: str, type_salle: str, capacite: int, equipements: list):
        salle = {
            "id": id,
            "nom": nom,
            "type": type_salle,
            "capacite": capacite,
            "equipements": equipements,
            "plages_bloquees": []
        }
        return self.db.insert("salles", salle)

    def bloquer_plage_salle(self, salle_id: str, jour: str, creneau: str, motif: str) -> bool:
        salle = self.db.get_by_id("salles", salle_id)
        if not salle:
            return False
        salle.setdefault("plages_bloquees", []).append({"jour": jour, "creneau": creneau, "motif": motif})
        return self.db.update("salles", salle_id, {"plages_bloquees": salle["plages_bloquees"]})

    # --- GESTION DES COMPTES ÉTUDIANTS & ENSEIGNANTS ---
    def lister_etudiants(self) -> list:
        users = {str(u.get("id")): u for u in self.db.get_all("utilisateurs")}
        filieres = {str(f.get("id")): f.get("nom", f.get("id")) for f in self.db.get_all("filieres")}
        groupes = {str(g.get("id")): g.get("nom", g.get("id")) for g in self.db.get_all("groupes")}
        resultat = []
        for etu in self.db.get_all("etudiants"):
            u = users.get(str(etu.get("utilisateur_id")), {})
            resultat.append({
                "id": etu.get("id"),
                "utilisateur_id": etu.get("utilisateur_id"),
                "nom": u.get("nom", ""),
                "prenom": u.get("prenom", ""),
                "email": u.get("email", ""),
                "cne": etu.get("cne", ""),
                "filiere_nom": filieres.get(str(etu.get("filiere_id")), etu.get("filiere_id", "")),
                "groupe_nom": groupes.get(str(etu.get("groupe_id")), etu.get("groupe_id", "")),
            })
        return resultat

    def lister_enseignants(self) -> list:
        users = {str(u.get("id")): u for u in self.db.get_all("utilisateurs")}
        resultat = []
        for ens in self.db.get_all("enseignants"):
            u = users.get(str(ens.get("utilisateur_id")), {})
            resultat.append({
                "id": ens.get("id"),
                "utilisateur_id": ens.get("utilisateur_id"),
                "nom": u.get("nom", ""),
                "prenom": u.get("prenom", ""),
                "email": u.get("email", ""),
                "departement": ens.get("departement", ""),
                "specialite": ens.get("specialite", ""),
            })
        return resultat

    def ajouter_etudiant(self, nom: str, prenom: str, email: str, mot_de_passe: str, cne: str, filiere_id: str, groupe_id: str) -> tuple[bool, str]:
        email_clean = (email or "").strip().lower()
        cne_clean = (cne or "").strip().upper()

        if any(str(u.get("email", "")).strip().lower() == email_clean for u in self.db.get_all("utilisateurs")):
            return False, "Erreur : cet email est déjà utilisé par un autre compte."

        if any(str(e.get("cne", "")).strip().upper() == cne_clean for e in self.db.get_all("etudiants")):
            return False, "Erreur : ce CNE existe déjà."

        uid = f"U_{uuid.uuid4().hex[:5].upper()}"
        self.db.insert("utilisateurs", {
            "id": uid,
            "nom": (nom or "").strip(),
            "prenom": (prenom or "").strip(),
            "email": email_clean,
            "mot_de_passe": (mot_de_passe or "").strip(),
            "role": "etudiant"
        })
        self.db.insert("etudiants", {
            "id": f"ETU_{uuid.uuid4().hex[:5].upper()}",
            "utilisateur_id": uid,
            "cne": cne_clean,
            "filiere_id": (filiere_id or "").strip(),
            "groupe_id": (groupe_id or "").strip()
        })
        return True, f"Compte étudiant créé pour {prenom.strip()} {nom.strip()}."

    def ajouter_enseignant(self, nom: str, prenom: str, email: str, mot_de_passe: str, departement: str, specialite: str) -> tuple[bool, str]:
        email_clean = (email or "").strip().lower()

        if any(str(u.get("email", "")).strip().lower() == email_clean for u in self.db.get_all("utilisateurs")):
            return False, "Erreur : cet email est déjà utilisé par un autre compte."

        uid = f"U_{uuid.uuid4().hex[:5].upper()}"
        self.db.insert("utilisateurs", {
            "id": uid,
            "nom": (nom or "").strip(),
            "prenom": (prenom or "").strip(),
            "email": email_clean,
            "mot_de_passe": (mot_de_passe or "").strip(),
            "role": "enseignant"
        })
        self.db.insert("enseignants", {
            "id": f"ENS_{uuid.uuid4().hex[:5].upper()}",
            "utilisateur_id": uid,
            "departement": (departement or "").strip(),
            "specialite": (specialite or "").strip(),
            "matieres_ids": []
        })
        return True, f"Compte enseignant créé pour {prenom.strip()} {nom.strip()}."

    def supprimer_utilisateur(self, utilisateur_id: str) -> tuple[bool, str]:
        uid_str = str(utilisateur_id)
        users = [u for u in self.db.get_all("utilisateurs") if str(u.get("id")) != uid_str]
        self.db.save_all("utilisateurs", users)

        etudiants = [e for e in self.db.get_all("etudiants") if str(e.get("utilisateur_id")) != uid_str]
        self.db.save_all("etudiants", etudiants)

        enseignants = [e for e in self.db.get_all("enseignants") if str(e.get("utilisateur_id")) != uid_str]
        self.db.save_all("enseignants", enseignants)

        return True, "Compte supprimé avec succès."

    # --- RÉSERVATIONS & STATISTIQUES ---
    def lister_demandes_reservation(self) -> list:
        return self.db.find("reservations", statut="en_attente")

    def _date_vers_jour(self, date_str: str) -> str:
        jours_fr = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
        try:
            dt = datetime.strptime((date_str or "").strip(), "%Y-%m-%d")
            return jours_fr[dt.weekday()]
        except Exception:
            return date_str or ""

    def traiter_reservation(self, reservation_id: str, decision: str) -> tuple[bool, str]:
        res = self.db.get_by_id("reservations", reservation_id)
        if not res:
            return False, "Réservation introuvable."

        decision_clean = (decision or "").strip().lower()
        if decision_clean not in ("validee", "rejetee"):
            return False, "Décision invalide."

        if decision_clean == "validee":
            jour = self._date_vers_jour(res.get("date", ""))
            creneau = res.get("creneau", "")
            salle_id = res.get("salle_id", "")
            enseignant_id = res.get("enseignant_id", "")
            groupe_id = res.get("groupe_id", "")

            salles_map = {str(s.get("id")): s.get("nom", s.get("id")) for s in self.db.get_all("salles")}
            groupes_map = {str(g.get("id")): g for g in self.db.get_all("groupes")}

            for s in self._seances_confirmees():
                if s.get("jour") == jour and s.get("creneau") == creneau:
                    if str(s.get("salle_id")) == str(salle_id):
                        nom_salle = salles_map.get(str(salle_id), salle_id)
                        return False, f"Conflit détecté : la salle {nom_salle} est déjà occupée le {jour} ({creneau})."
                    if str(s.get("enseignant_id")) == str(enseignant_id):
                        return False, f"Conflit détecté : l'enseignant a déjà cours le {jour} ({creneau})."
                    if str(s.get("groupe_id")) == str(groupe_id):
                        nom_grp = groupes_map.get(str(groupe_id), {}).get("nom", groupe_id)
                        return False, f"Conflit détecté : le groupe {nom_grp} est déjà occupé le {jour} ({creneau})."

            grp_obj = groupes_map.get(str(groupe_id), {})
            filiere_id = (grp_obj.get("filiere_id") or "").strip()

            self.db.update("reservations", reservation_id, {"statut": "validee"})
            self.db.insert("seances", {
                "id": f"RAT_{uuid.uuid4().hex[:6].upper()}",
                "filiere_id": filiere_id,
                "jour": jour,
                "creneau": creneau,
                "type_seance": "Rattrapage",
                "matiere_id": res.get("motif", "Rattrapage"),
                "enseignant_id": enseignant_id,
                "groupe_id": groupe_id,
                "salle_id": salle_id,
                "statut": "confirmee",
            })
            return True, "Réservation validée et ajoutée à l'emploi du temps."

        self.db.update("reservations", reservation_id, {"statut": "rejetee"})
        return True, "Réservation rejetée."

    def statistiques_occupation(self) -> dict:
        salles = self.db.get_all("salles")
        seances = self._seances_confirmees()
        total_creneaux_possibles = len(salles) * 24
        taux = (len(seances) / total_creneaux_possibles * 100) if total_creneaux_possibles else 0

        charge_par_creneau = {}
        for s in seances:
            cle = f"{s.get('jour', '')} {s.get('creneau', '')}".strip()
            charge_par_creneau[cle] = charge_par_creneau.get(cle, 0) + 1

        return {
            "total_seances": len(seances),
            "taux_occupation_global": round(taux, 2),
            "charge_par_creneau": charge_par_creneau
        }