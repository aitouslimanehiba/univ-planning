class Seance:
    def __init__(self, id: str, matiere_id: str, enseignant_id: str, groupe_id: str,
                 salle_id: str, type_seance: str, jour: str, creneau: str,
                 statut: str = "confirmee"):
        self.id = id
        self.matiere_id = matiere_id
        self.enseignant_id = enseignant_id
        self.groupe_id = groupe_id
        self.salle_id = salle_id
        self.type_seance = type_seance
        self.jour = jour
        self.creneau = creneau
        self.statut = statut

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "matiere_id": self.matiere_id,
            "enseignant_id": self.enseignant_id,
            "groupe_id": self.groupe_id,
            "salle_id": self.salle_id,
            "type_seance": self.type_seance,
            "jour": self.jour,
            "creneau": self.creneau,
            "statut": self.statut,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Seance":
        return cls(
            id=data["id"],
            matiere_id=data["matiere_id"],
            enseignant_id=data["enseignant_id"],
            groupe_id=data["groupe_id"],
            salle_id=data["salle_id"],
            type_seance=data["type_seance"],
            jour=data["jour"],
            creneau=data["creneau"],
            statut=data.get("statut", "confirmee"),
        )


class Reservation:
    def __init__(self, id: str, enseignant_id: str, groupe_id: str, salle_id: str,
                 date: str, creneau: str, motif: str, statut: str = "en_attente"):
        self.id = id
        self.enseignant_id = enseignant_id
        self.groupe_id = groupe_id
        self.salle_id = salle_id
        self.date = date
        self.creneau = creneau
        self.motif = motif
        self.statut = statut

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "enseignant_id": self.enseignant_id,
            "groupe_id": self.groupe_id,
            "salle_id": self.salle_id,
            "date": self.date,
            "creneau": self.creneau,
            "motif": self.motif,
            "statut": self.statut,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Reservation":
        return cls(
            id=data["id"],
            enseignant_id=data["enseignant_id"],
            groupe_id=data["groupe_id"],
            salle_id=data["salle_id"],
            date=data["date"],
            creneau=data["creneau"],
            motif=data.get("motif", ""),
            statut=data.get("statut", "en_attente"),
        )


class Disponibilite:
    def __init__(self, id: str, enseignant_id: str, jour: str, creneau: str,
                 statut: str = "indisponible", type: str = "recurrente",
                 date_specifique: str = None, motif: str = ""):
        self.id = id
        self.enseignant_id = enseignant_id
        self.jour = jour
        self.creneau = creneau
        self.statut = statut
        self.type = type
        self.date_specifique = date_specifique
        self.motif = motif

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "enseignant_id": self.enseignant_id,
            "jour": self.jour,
            "creneau": self.creneau,
            "statut": self.statut,
            "type": self.type,
            "date_specifique": self.date_specifique,
            "motif": self.motif,
        }
