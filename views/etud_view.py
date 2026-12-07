import customtkinter as ctk
from controllers.etud_controller import EtudController
from config.settings import JOURS_SEMAINE, CRENEAUX_HORAIRES


class EtudView(ctk.CTk):
    def __init__(self, etud_controller: EtudController):
        super().__init__()
        self.controller = etud_controller
        self.etudiant = etud_controller.etudiant

        self.title(f"Espace Étudiant - {self.etudiant.nom_complet()}")
        self.geometry("950x600")
        self._construire_interface()

    def _construire_interface(self):
        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        sidebar.pack(side="left", fill="y")

        ctk.CTkLabel(
            sidebar, text="ESPACE ÉTUDIANT", font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(25, 5), padx=20)

        ctk.CTkLabel(sidebar, text=self.etudiant.nom_complet(), text_color="gray").pack(pady=(0, 5))
        ctk.CTkLabel(
            sidebar, text=f"Filière: {self.etudiant.filiere_id} | Groupe: {self.etudiant.groupe_id}",
            font=ctk.CTkFont(size=12), text_color="gray"
        ).pack(pady=(0, 25))

        ctk.CTkButton(
            sidebar, text="Emploi du Temps", width=185, height=38, command=self._vue_edt
        ).pack(pady=8, padx=18)

        ctk.CTkButton(
            sidebar, text="Salle Libre (Révision)", width=185, height=38, command=self._vue_salle_revision
        ).pack(pady=8, padx=18)

        ctk.CTkButton(
            sidebar, text="Quitter", width=185, fg_color="#C0392B", hover_color="#922B21", command=self.destroy
        ).pack(side="bottom", pady=20, padx=18)

        self.main_area = ctk.CTkFrame(self, corner_radius=10)
        self.main_area.pack(side="right", fill="both", expand=True, padx=15, pady=15)

        self._vue_edt()

    def _vider_zone(self):
        for widget in self.main_area.winfo_children():
            widget.destroy()

    def _vue_edt(self):
        self._vider_zone()
        ctk.CTkLabel(
            self.main_area, text="Emploi du Temps de ma Filière / Groupe (Temps Réel)",
            font=ctk.CTkFont(size=19, weight="bold")
        ).pack(pady=20)

        box = ctk.CTkTextbox(self.main_area, width=660, height=400)
        box.pack(pady=10, padx=20)

        seances = self.controller.consulter_emploi_du_temps()
        if not seances:
            box.insert("end", "Aucun cours planifié pour votre groupe.\n")
            return

        for s in seances:
            box.insert(
                "end",
                f"[{s['jour']} | {s['creneau']}] {s['type_seance']} - Matière: {s['matiere_id']} | Salle: {s['salle_id']}\n"
            )

    def _vue_salle_revision(self):
        self._vider_zone()
        ctk.CTkLabel(
            self.main_area, text="Trouver une Salle Libre pour Réviser",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=20)

        form = ctk.CTkFrame(self.main_area, fg_color="transparent")
        form.pack(pady=10)

        self.jour_cb = ctk.CTkComboBox(form, values=JOURS_SEMAINE, width=140)
        self.jour_cb.pack(side="left", padx=6)

        self.creneau_cb = ctk.CTkComboBox(form, values=CRENEAUX_HORAIRES, width=150)
        self.creneau_cb.pack(side="left", padx=6)

        self.nb_entry = ctk.CTkEntry(form, placeholder_text="Nb personnes", width=110)
        self.nb_entry.insert(0, "4")
        self.nb_entry.pack(side="left", padx=6)

        ctk.CTkButton(form, text="Chercher", width=110, command=self._chercher_salle).pack(side="left", padx=6)

        self.res_box = ctk.CTkTextbox(self.main_area, width=660, height=340)
        self.res_box.pack(pady=15)

    def _chercher_salle(self):
        salles = self.controller.rechercher_salle_revision(
            self.jour_cb.get(),
            self.creneau_cb.get(),
            int(self.nb_entry.get() or 1)
        )
        self.res_box.delete("1.0", "end")
        if not salles:
            self.res_box.insert("end", "Aucune salle libre trouvée sur ce créneau.\n")
            return
        for s in salles:
            self.res_box.insert("end", f"- {s['nom']} ({s['type']}) | Capacité : {s['capacite']} places\n")