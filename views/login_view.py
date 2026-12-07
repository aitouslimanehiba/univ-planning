import customtkinter as ctk
from controllers.auth_controller import AuthController

ctk.set_appearance_mode("System")  # Clair ou Sombre selon le système
ctk.set_default_color_theme("blue")


class LoginView(ctk.CTk):
    def __init__(self, auth_controller: AuthController, on_login_success):
        super().__init__()
        self.auth_controller = auth_controller
        self.on_login_success = on_login_success

        self.title("UNIV Tanger - Gestion des Emplois du Temps")
        self.geometry("450x420")
        self.resizable(False, False)

        self._construire_interface()

    def _construire_interface(self):
        frame = ctk.CTkFrame(self, corner_radius=15)
        frame.pack(pady=30, padx=30, fill="both", expand=True)

        ctk.CTkLabel(
            frame,
            text="Gestion des Emplois du Temps",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(25, 5))

        ctk.CTkLabel(
            frame,
            text="Faculté des Sciences et Techniques",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        ).pack(pady=(0, 25))

        self.email_entry = ctk.CTkEntry(frame, placeholder_text="Email universitaire", width=280, height=38)
        self.email_entry.pack(pady=10)

        self.mdp_entry = ctk.CTkEntry(frame, placeholder_text="Mot de passe", show="*", width=280, height=38)
        self.mdp_entry.pack(pady=10)
        self.mdp_entry.bind("<Return>", lambda event: self._tenter_connexion())

        self.msg_label = ctk.CTkLabel(frame, text="", text_color="#E74C3C", font=ctk.CTkFont(size=12))
        self.msg_label.pack(pady=5)

        ctk.CTkButton(
            frame,
            text="Se connecter",
            width=280,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._tenter_connexion
        ).pack(pady=(15, 20))

    def _tenter_connexion(self):
        email = self.email_entry.get()
        mdp = self.mdp_entry.get()
        succes, message, utilisateur = self.auth_controller.se_connecter(email, mdp)

        if succes:
            self.destroy()
            self.on_login_success(utilisateur)
        else:
            self.msg_label.configure(text=message)