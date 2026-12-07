class Filiere:
    def __init__(self, id: str, nom: str, departement: str = "", niveau: str = ""):
        self.id = id
        self.nom = nom
        self.departement = departement
        self.niveau = niveau

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nom": self.nom,
            "departement": self.departement,
            "niveau": self.niveau,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Filiere":
        return cls(
            id=data["id"],
            nom=data["nom"],
            departement=data.get("departement", ""),
            niveau=data.get("niveau", ""),
        )


class Groupe:
    def __init__(self, id: str, nom: str, filiere_id: str, type: str, effectif: int):
        self.id = id
        self.nom = nom
        self.filiere_id = filiere_id
        self.type = type
        self.effectif = int(effectif)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nom": self.nom,
            "filiere_id": self.filiere_id,
            "type": self.type,
            "effectif": self.effectif,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Groupe":
        return cls(
            id=data["id"],
            nom=data["nom"],
            filiere_id=data.get("filiere_id", ""),
            type=data.get("type", "TD"),
            effectif=data.get("effectif", 0),
        )


class Matiere:
    def __init__(self, id: str, nom: str, filiere_id: str, enseignant_id: str,
                 heures_cm: int = 0, heures_td: int = 0, heures_tp: int = 0,
                 equipements_requis_cm: list = None, equipements_requis_tp: list = None):
        self.id = id
        self.nom = nom
        self.filiere_id = filiere_id
        self.enseignant_id = enseignant_id
        self.heures_cm = int(heures_cm)
        self.heures_td = int(heures_td)
        self.heures_tp = int(heures_tp)
        self.equipements_requis_cm = list(equipements_requis_cm) if equipements_requis_cm else []
        self.equipements_requis_tp = list(equipements_requis_tp) if equipements_requis_tp else []

    def volume_horaire_total(self) -> int:
        return self.heures_cm + self.heures_td + self.heures_tp

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nom": self.nom,
            "filiere_id": self.filiere_id,
            "enseignant_id": self.enseignant_id,
            "heures_cm": self.heures_cm,
            "heures_td": self.heures_td,
            "heures_tp": self.heures_tp,
            "equipements_requis_cm": self.equipements_requis_cm,
            "equipements_requis_tp": self.equipements_requis_tp,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Matiere":
        return cls(
            id=data["id"],
            nom=data["nom"],
            filiere_id=data.get("filiere_id", ""),
            enseignant_id=data.get("enseignant_id", ""),
            heures_cm=data.get("heures_cm", 0),
            heures_td=data.get("heures_td", 0),
            heures_tp=data.get("heures_tp", 0),
            equipements_requis_cm=data.get("equipements_requis_cm", []),
            equipements_requis_tp=data.get("equipements_requis_tp", []),
        )
