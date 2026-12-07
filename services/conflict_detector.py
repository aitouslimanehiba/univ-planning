from typing import List, Tuple
from config.database_manager import DatabaseManager


class ConflictDetector:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def verifier_salle_disponible(
        self,
        salle_id: str,
        jour: str,
        creneau: str,
        effectif_requis: int = 0,
        equipements_requis: List[str] = None,
        seance_ignoree_id: str = None
    ) -> Tuple[bool, str]:
        salle = self.db.get_by_id("salles", salle_id)
        if not salle:
            return False, f"Salle introuvable ({salle_id})."

        if int(salle.get("capacite", 0)) < int(effectif_requis):
            return False, f"Capacité insuffisante ({salle.get('capacite')} < {effectif_requis})."

        equipements_salle = {str(e).strip().lower() for e in salle.get("equipements", [])}
        for eq in (equipements_requis or []):
            if str(eq).strip().lower() not in equipements_salle:
                return False, f"Équipement manquant : {eq}."

        for blocage in salle.get("plages_bloquees", []):
            if blocage.get("jour") == jour and blocage.get("creneau") == creneau:
                return False, f"Salle bloquée ({blocage.get('motif', 'Indisponible')})."

        seances = self.db.find("seances", salle_id=salle_id, jour=jour, creneau=creneau, statut="confirmee")
        for s in seances:
            if str(s.get("id")) != str(seance_ignoree_id):
                return False, "Salle déjà occupée par une autre séance."

        return True, "Salle disponible."

    def verifier_enseignant_disponible(
        self,
        enseignant_id: str,
        jour: str,
        creneau: str,
        seance_ignoree_id: str = None
    ) -> Tuple[bool, str]:
        indispos = self.db.find(
            "disponibilites",
            enseignant_id=enseignant_id,
            jour=jour,
            creneau=creneau,
            statut="indisponible"
        )
        if indispos:
            return False, f"Enseignant indisponible ({indispos[0].get('motif', 'Indisponible')})."

        seances = self.db.find(
            "seances",
            enseignant_id=enseignant_id,
            jour=jour,
            creneau=creneau,
            statut="confirmee"
        )
        for s in seances:
            if str(s.get("id")) != str(seance_ignoree_id):
                return False, "L'enseignant a déjà un cours sur ce créneau."

        return True, "Enseignant disponible."

    def verifier_groupe_disponible(
        self,
        groupe_id: str,
        jour: str,
        creneau: str,
        seance_ignoree_id: str = None
    ) -> Tuple[bool, str]:
        seances = self.db.find(
            "seances",
            groupe_id=groupe_id,
            jour=jour,
            creneau=creneau,
            statut="confirmee"
        )
        for s in seances:
            if str(s.get("id")) != str(seance_ignoree_id):
                return False, "Le groupe d'étudiants a déjà un cours sur ce créneau."

        return True, "Groupe disponible."

    def verifier_tout(
        self,
        salle_id: str,
        enseignant_id: str,
        groupe_id: str,
        jour: str,
        creneau: str,
        effectif_requis: int = 0,
        equipements_requis: List[str] = None,
        seance_ignoree_id: str = None
    ) -> Tuple[bool, str]:
        ok_salle, msg_salle = self.verifier_salle_disponible(
            salle_id, jour, creneau, effectif_requis, equipements_requis, seance_ignoree_id
        )
        if not ok_salle:
            return False, msg_salle

        ok_prof, msg_prof = self.verifier_enseignant_disponible(
            enseignant_id, jour, creneau, seance_ignoree_id
        )
        if not ok_prof:
            return False, msg_prof

        ok_grp, msg_grp = self.verifier_groupe_disponible(
            groupe_id, jour, creneau, seance_ignoree_id
        )
        if not ok_grp:
            return False, msg_grp

        return True, "Aucun conflit détecté."

    def verifier_disponibilite(
        self,
        jour: str,
        creneau: str,
        salle_id: str,
        enseignant_id: str,
        groupe_id: str,
        effectif_requis: int = 0,
        equipements_requis: List[str] = None,
        seance_ignoree_id: str = None
    ) -> Tuple[bool, str]:
        """Alias compatible avec SchedulerService."""
        return self.verifier_tout(
            salle_id=salle_id,
            enseignant_id=enseignant_id,
            groupe_id=groupe_id,
            jour=jour,
            creneau=creneau,
            effectif_requis=effectif_requis,
            equipements_requis=equipements_requis,
            seance_ignoree_id=seance_ignoree_id
        )
