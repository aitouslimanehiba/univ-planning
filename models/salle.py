class Salle:
    def __init__(self, id: str, nom: str, type: str, capacite: int,
                 equipements: list = None, plages_bloquees: list = None):
        self.id = id
        self.nom = nom
        self.type = type
        self.capacite = int(capacite)
        self.equipements = list(equipements) if equipements else []
        self.plages_bloquees = list(plages_bloquees) if plages_bloquees else []

    def est_adaptee(self, effectif: int, equipements_requis: list = None) -> bool:
        if self.capacite < int(effectif):
            return False
        eq_salle = {str(e).strip().lower() for e in self.equipements}
        return all(str(eq).strip().lower() in eq_salle for eq in (equipements_requis or []))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nom": self.nom,
            "type": self.type,
            "capacite": self.capacite,
            "equipements": self.equipements,
            "plages_bloquees": self.plages_bloquees,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Salle":
        return cls(
            id=data["id"],
            nom=data["nom"],
            type=data.get("type", "Salle TD"),
            capacite=data.get("capacite", 0),
            equipements=data.get("equipements", []),
            plages_bloquees=data.get("plages_bloquees", []),
        )

    def __repr__(self) -> str:
        return f"<Salle {self.nom} ({self.type}, {self.capacite} pl.)>"
