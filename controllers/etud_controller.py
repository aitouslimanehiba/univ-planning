from config.database_manager import DatabaseManager
from models.utilisateur import Etudiant
from services.room_finder import RoomFinder


class EtudController:
    def __init__(self, db: DatabaseManager, etudiant: Etudiant):
        self.db = db
        self.etudiant = etudiant
        self.room_finder = RoomFinder(db)

    def consulter_emploi_du_temps(self) -> list:
        """Retourne les cours magistraux (CM) de la filière et les TD/TP du groupe de l'étudiant."""
        groupes_filiere = self.db.find("groupes", filiere_id=self.etudiant.filiere_id)
        ids_cm = [str(g.get("id")) for g in groupes_filiere if str(g.get("type", "")).upper() == "CM"]
        mon_groupe = str(self.etudiant.groupe_id)

        toutes_seances = self.db.find("seances", statut="confirmee")
        return [
            s for s in toutes_seances
            if str(s.get("groupe_id")) == mon_groupe or str(s.get("groupe_id")) in ids_cm
        ]

    def rechercher_salle_revision(self, jour: str, creneau: str, nb_personnes: int = 1) -> list:
        """Recherche une salle libre pour des travaux de groupe ou révisions."""
        return self.room_finder.rechercher_salles_libres(jour, creneau, capacite_min=nb_personnes)
