from datetime import datetime
from config.database_manager import DatabaseManager
from services.conflict_detector import ConflictDetector


class RoomFinder:

    def __init__(self, db: DatabaseManager):
        self.db = db
        self.detector = ConflictDetector(db)

    def _date_vers_jour(self, date_str: str) -> str:
        jours_fr = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            return jours_fr[dt.weekday()]
        except Exception:
            return date_str

    def rechercher_salles_libres(
        self,
        jour: str,
        creneau: str,
        capacite_min: int = 1,
        equipements_requis: list = None
    ) -> list:
        """Retourne les salles disponibles correspondant aux critères demandés, triées par capacité croissante."""
        if equipements_requis is None:
            equipements_requis = []

        eq_norm = [str(e).strip().lower() for e in equipements_requis if str(e).strip()]
        salles = self.db.get_all("salles")
        seances = self.db.get_all("seances")
        reservations = self.db.get_all("reservations")

        salles_dispo = []

        for salle in salles:
            # 1. Vérifier la capacité
            if int(salle.get("capacite", 0)) < int(capacite_min):
                continue

            # 2. Vérifier les équipements (insensible à la casse)
            eq_salle = [str(e).strip().lower() for e in salle.get("equipements", [])]
            if not all(eq in eq_salle for eq in eq_norm):
                continue

            # 3. Vérifier les plages bloquées
            plages_bloquees = salle.get("plages_bloquees", [])
            if any(b.get("jour") == jour and b.get("creneau") == creneau for b in plages_bloquees):
                continue

            # 4. Vérifier les séances confirmées
            salle_id = str(salle.get("id"))
            occupee_seance = any(
                str(s.get("salle_id")) == salle_id
                and s.get("jour") == jour
                and s.get("creneau") == creneau
                and s.get("statut") == "confirmee"
                for s in seances
            )
            if occupee_seance:
                continue

            # 5. Vérifier les réservations validées
            occupee_res = any(
                str(r.get("salle_id")) == salle_id
                and r.get("statut") == "validee"
                and r.get("creneau") == creneau
                and self._date_vers_jour(r.get("date", "")) == jour
                for r in reservations
            )
            if not occupee_res:
                salles_dispo.append(salle)

        return sorted(salles_dispo, key=lambda s: int(s.get("capacite", 0)))
