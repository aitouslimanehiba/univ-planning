import uuid
from config.database_manager import DatabaseManager
from config.settings import JOURS_SEMAINE, CRENEAUX_HORAIRES
from models.utilisateur import Enseignant
from services.room_finder import RoomFinder
from services.scheduler_service import SchedulerService


class ProfController:
    def __init__(self, db: DatabaseManager, enseignant: Enseignant):
        self.db = db
        self.prof = enseignant
        self.room_finder = RoomFinder(db)
        self.scheduler = SchedulerService(db)

    def consulter_emploi_du_temps(self) -> list:
        """Retourne toutes les séances confirmées de l'enseignant."""
        return self.db.find("seances", enseignant_id=self.prof.enseignant_id, statut="confirmee")

    def rechercher_salle(self, jour: str, creneau: str, capacite_min: int, equipements: list) -> list:
        """Recherche une salle vacante selon des critères."""
        return self.room_finder.rechercher_salles_libres(jour, creneau, capacite_min, equipements)

    def demander_reservation(self, groupe_id: str, salle_id: str, date: str, creneau: str, motif: str) -> str:
        """Soumet une demande de réservation ponctuelle (ex: rattrapage) à l'administrateur."""
        res_id = f"RES_{uuid.uuid4().hex[:6].upper()}"
        nouvelle_res = {
            "id": res_id,
            "enseignant_id": self.prof.enseignant_id,
            "groupe_id": groupe_id,
            "salle_id": salle_id,
            "date": date,
            "creneau": creneau,
            "motif": motif,
            "statut": "en_attente"
        }
        self.db.insert("reservations", nouvelle_res)
        return f"Demande {res_id} enregistrée (en attente de validation par l'administrateur)."

    def signaler_indisponibilite_et_reajuster(
        self,
        jour: str,
        creneau: str,
        motif: str,
        type_indispo: str = "recurrente",
        date_specifique: str = None
    ) -> str:
        """Enregistre l'indisponibilité et déplace automatiquement toute séance impactée vers un créneau libre."""
        ind_id = f"DISP_{uuid.uuid4().hex[:6].upper()}"
        self.db.insert("disponibilites", {
            "id": ind_id,
            "enseignant_id": self.prof.enseignant_id,
            "jour": jour,
            "creneau": creneau,
            "statut": "indisponible",
            "type": type_indispo,
            "date_specifique": date_specifique,
            "motif": motif
        })

        seances_impactees = self.db.find(
            "seances", enseignant_id=self.prof.enseignant_id, jour=jour, creneau=creneau, statut="confirmee"
        )
        if not seances_impactees:
            return "Indisponibilité enregistrée. Aucune séance n'était prévue sur ce créneau."

        messages = []
        for seance in seances_impactees:
            groupe = self.db.get_by_id("groupes", seance["groupe_id"])
            matiere = self.db.get_by_id("matieres", seance["matiere_id"])
            effectif = groupe.get("effectif", 20) if groupe else 20
            grp_id = groupe["id"] if groupe else seance["groupe_id"]
            equipements = (
                matiere.get("equipements_requis_tp", [])
                if matiere and str(seance.get("type_seance", "")).upper() == "TP"
                else []
            )

            deplacee = False
            for j in JOURS_SEMAINE:
                for c in CRENEAUX_HORAIRES:
                    if j == jour and c == creneau:
                        continue
                    salle = self.scheduler.trouver_meilleure_salle(
                        j, c, effectif, equipements, self.prof.enseignant_id, grp_id
                    )
                    if salle:
                        self.db.update("seances", seance["id"], {
                            "jour": j,
                            "creneau": c,
                            "salle_id": salle["id"]
                        })
                        messages.append(f"Séance {seance['id']} déplacée au {j} ({c}) en salle {salle['nom']}.")
                        deplacee = True
                        break
                if deplacee:
                    break

            if not deplacee:
                self.db.update("seances", seance["id"], {"statut": "a_replanifier"})
                messages.append(f"Séance {seance['id']} mise en attente (aucun créneau de remplacement libre).")

        return " | ".join(messages)
