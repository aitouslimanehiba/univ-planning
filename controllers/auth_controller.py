from typing import Optional
from config.database_manager import DatabaseManager
from models.utilisateur import (
    Utilisateur,
    Administrateur,
    Enseignant,
    Etudiant
)


class AuthController:

    def __init__(self, db: DatabaseManager):
        self.db = db
        self.utilisateur_connecte: Optional[Utilisateur] = None

    def se_connecter(
        self,
        email: str,
        mot_de_passe: str
    ) -> tuple[bool, str, Optional[Utilisateur]]:
        """Tente de connecter un utilisateur via son email et son mot de passe."""
        if not isinstance(email, str) or not email.strip():
            return False, "Veuillez saisir un email valide.", None
        if not isinstance(mot_de_passe, str) or not mot_de_passe:
            return False, "Veuillez saisir votre mot de passe.", None

        email_nettoye = email.strip().lower()
        utilisateurs = self.db.get_all("utilisateurs")

        if not isinstance(utilisateurs, list):
            return False, "Erreur de format des données utilisateurs.", None

        user_data = next(
            (
                u for u in utilisateurs
                if isinstance(u, dict)
                and isinstance(u.get("email"), str)
                and u["email"].strip().lower() == email_nettoye
            ),
            None
        )

        if user_data is None:
            return False, "Aucun compte associé à cet email.", None

        if user_data.get("mot_de_passe") != mot_de_passe:
            return False, "Mot de passe incorrect.", None

        role = str(user_data.get("role", "")).strip().lower()

        if role == "administrateur":
            user_obj = Administrateur(
                id=user_data["id"],
                nom=user_data["nom"],
                prenom=user_data["prenom"],
                email=user_data["email"],
                mot_de_passe=user_data["mot_de_passe"]
            )
        elif role == "enseignant":
            prof_list = self.db.find("enseignants", utilisateur_id=user_data["id"])
            if not prof_list or not isinstance(prof_list[0], dict):
                return False, "Profil enseignant introuvable dans la base.", None
            prof_data = prof_list[0]
            user_obj = Enseignant(
                id=user_data["id"],
                nom=user_data["nom"],
                prenom=user_data["prenom"],
                email=user_data["email"],
                mot_de_passe=user_data["mot_de_passe"],
                enseignant_id=prof_data["id"],
                departement=prof_data.get("departement", ""),
                specialite=prof_data.get("specialite", ""),
                matieres_ids=prof_data.get("matieres_ids", [])
            )
        elif role == "etudiant":
            etu_list = self.db.find("etudiants", utilisateur_id=user_data["id"])
            if not etu_list or not isinstance(etu_list[0], dict):
                return False, "Profil étudiant introuvable dans la base.", None
            etu_data = etu_list[0]
            user_obj = Etudiant(
                id=user_data["id"],
                nom=user_data["nom"],
                prenom=user_data["prenom"],
                email=user_data["email"],
                mot_de_passe=user_data["mot_de_passe"],
                etudiant_id=etu_data["id"],
                cne=etu_data.get("cne", ""),
                filiere_id=etu_data.get("filiere_id", ""),
                groupe_id=etu_data.get("groupe_id", "")
            )
        else:
            return False, f"Rôle inconnu : {role}", None

        self.utilisateur_connecte = user_obj
        return True, f"Bienvenue {user_obj.nom_complet()} ({role})", user_obj

    def changer_mot_de_passe(self, user_id: str, ancien_mdp: str, nouveau_mdp: str) -> tuple[bool, str]:
        user = self.db.get_by_id("utilisateurs", user_id)
        if not user:
            return False, "Utilisateur introuvable."
        if user.get("mot_de_passe") != ancien_mdp:
            return False, "L'ancien mot de passe est incorrect."
        if len(nouveau_mdp) < 4:
            return False, "Le nouveau mot de passe doit contenir au moins 4 caractères."
        self.db.update("utilisateurs", user_id, {"mot_de_passe": nouveau_mdp})
        return True, "Mot de passe mis à jour avec succès."

    def se_deconnecter(self):
        self.utilisateur_connecte = None
