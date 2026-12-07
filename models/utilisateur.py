class Utilisateur:
    def __init__(self, id: str, nom: str, prenom: str, email: str, mot_de_passe: str, role: str):
        self.id = id
        self.nom = nom
        self.prenom = prenom
        self.email = email
        self._mot_de_passe = mot_de_passe
        self.role = role

    def verifier_mot_de_passe(self, mdp: str) -> bool:
        return self._mot_de_passe == mdp

    def nom_complet(self) -> str:
        return f"{self.prenom} {self.nom}".strip()

    def to_dict(self, inclure_mdp: bool = False) -> dict:
        data = {
            "id": self.id,
            "nom": self.nom,
            "prenom": self.prenom,
            "email": self.email,
            "role": self.role,
        }
        if inclure_mdp:
            data["mot_de_passe"] = self._mot_de_passe
        return data

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} {self.nom_complet()} ({self.email})>"


class Administrateur(Utilisateur):
    def __init__(self, id: str, nom: str, prenom: str, email: str, mot_de_passe: str):
        super().__init__(id, nom, prenom, email, mot_de_passe, role="administrateur")


class Enseignant(Utilisateur):
    def __init__(self, id: str, nom: str, prenom: str, email: str, mot_de_passe: str,
                 enseignant_id: str, departement: str, specialite: str, matieres_ids: list = None):
        super().__init__(id, nom, prenom, email, mot_de_passe, role="enseignant")
        self.enseignant_id = enseignant_id
        self.departement = departement
        self.specialite = specialite
        self.matieres_ids = list(matieres_ids) if matieres_ids else []

    def to_dict(self, inclure_mdp: bool = False) -> dict:
        data = super().to_dict(inclure_mdp=inclure_mdp)
        data.update({
            "enseignant_id": self.enseignant_id,
            "departement": self.departement,
            "specialite": self.specialite,
            "matieres_ids": self.matieres_ids,
        })
        return data


class Etudiant(Utilisateur):
    def __init__(self, id: str, nom: str, prenom: str, email: str, mot_de_passe: str,
                 etudiant_id: str, cne: str, filiere_id: str, groupe_id: str):
        super().__init__(id, nom, prenom, email, mot_de_passe, role="etudiant")
        self.etudiant_id = etudiant_id
        self.cne = cne
        self.filiere_id = filiere_id
        self.groupe_id = groupe_id

    def to_dict(self, inclure_mdp: bool = False) -> dict:
        data = super().to_dict(inclure_mdp=inclure_mdp)
        data.update({
            "etudiant_id": self.etudiant_id,
            "cne": self.cne,
            "filiere_id": self.filiere_id,
            "groupe_id": self.groupe_id,
        })
        return data
