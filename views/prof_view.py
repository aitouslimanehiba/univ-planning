import customtkinter as ctk
from tkinter import messagebox
from controllers.prof_controller import ProfController
from config.settings import JOURS_SEMAINE, CRENEAUX_HORAIRES


class ProfView(ctk.CTk):
    def __init__(self, prof_controller: ProfController):
        super().__init__()
        self.controller = prof_controller
        self.prof = prof_controller.prof

        self.title(f"Espace Enseignant - {self.prof.nom_complet()}")
        self.geometry("1000x620")
        self._construire_interface()

    def _construire_interface(self):
        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        sidebar.pack(side="left", fill="y")

        ctk.CTkLabel(
            sidebar, text="ESPACE ENSEIGNANT", font=ctk.CTkFont(size=17, weight="bold")
        ).pack(pady=(25, 5), padx=20)

        ctk.CTkLabel(sidebar, text=self.prof.nom_complet(), text_color="gray").pack(pady=(0, 25))

        boutons = [
            ("Mon Emploi du Temps", self._vue_edt),
            ("Rechercher Salle Vacante", self._vue_recherche_salle),
            ("Demander Réservation", self._vue_reservation),
            ("Signaler Indisponibilité", self._vue_indisponibilite),
        ]
        for texte, cmd in boutons:
            ctk.CTkButton(sidebar, text=texte, width=185, height=38, command=cmd).pack(pady=8, padx=18)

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
            self.main_area, text="Mon Emploi du Temps Personnalisé",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=20)

        box = ctk.CTkTextbox(self.main_area, width=700, height=420)
        box.pack(pady=10, padx=20)

        seances = self.controller.consulter_emploi_du_temps()
        if not seances:
            box.insert("end", "Aucune séance planifiée pour le moment.\n")
            return

        for s in seances:
            box.insert(
                "end",
                f"[{s['jour']} | {s['creneau']}] {s['type_seance']} - Matière: {s['matiere_id']} | Groupe: {s['groupe_id']} | Salle: {s['salle_id']}\n"
            )

    def _vue_recherche_salle(self):
        self._vider_zone()
        ctk.CTkLabel(
            self.main_area, text="Rechercher une Salle Vacante",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=15)

        form = ctk.CTkFrame(self.main_area, fg_color="transparent")
        form.pack(pady=10)

        self.jour_cb = ctk.CTkComboBox(form, values=JOURS_SEMAINE, width=130)
        self.jour_cb.pack(side="left", padx=5)

        self.creneau_cb = ctk.CTkComboBox(form, values=CRENEAUX_HORAIRES, width=140)
        self.creneau_cb.pack(side="left", padx=5)

        self.cap_entry = ctk.CTkEntry(form, placeholder_text="Capacité min", width=110)
        self.cap_entry.insert(0, "20")
        self.cap_entry.pack(side="left", padx=5)

        self.eq_entry = ctk.CTkEntry(form, placeholder_text="Équipements (ex: videoprojecteur)", width=200)
        self.eq_entry.pack(side="left", padx=5)

        ctk.CTkButton(form, text="Rechercher", width=100, command=self._lancer_recherche).pack(side="left", padx=5)

        self.res_salles_box = ctk.CTkTextbox(self.main_area, width=700, height=340)
        self.res_salles_box.pack(pady=15)

    def _lancer_recherche(self):
        jour = self.jour_cb.get()
        creneau = self.creneau_cb.get()
        cap = int(self.cap_entry.get() or 1)
        eq = [e.strip() for e in self.eq_entry.get().split(",") if e.strip()]

        salles = self.controller.rechercher_salle(jour, creneau, cap, eq)
        self.res_salles_box.delete("1.0", "end")
        if not salles:
            self.res_salles_box.insert("end", "Aucune salle libre ne correspond à vos critères.\n")
            return
        for s in salles:
            self.res_salles_box.insert(
                "end", f"- {s['id']} : {s['nom']} ({s['type']}) | Capacité: {s['capacite']} | Équipements: {', '.join(s['equipements'])}\n"
            )

    def _vue_reservation(self):
        self._vider_zone()
        ctk.CTkLabel(
            self.main_area, text="Demande de Réservation Ponctuelle (Rattrapage)",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=20)

        self.res_groupe = ctk.CTkEntry(self.main_area, placeholder_text="ID Groupe (ex: GRP_02)", width=300)
        self.res_groupe.pack(pady=8)

        self.res_salle = ctk.CTkEntry(self.main_area, placeholder_text="ID Salle (ex: SAL_03)", width=300)
        self.res_salle.pack(pady=8)

        self.res_date = ctk.CTkEntry(self.main_area, placeholder_text="Date (ex: 2026-12-05)", width=300)
        self.res_date.pack(pady=8)

        self.res_creneau = ctk.CTkComboBox(self.main_area, values=CRENEAUX_HORAIRES, width=300)
        self.res_creneau.pack(pady=8)

        self.res_motif = ctk.CTkEntry(self.main_area, placeholder_text="Motif (ex: Séance de rattrapage)", width=300)
        self.res_motif.pack(pady=8)

        ctk.CTkButton(
            self.main_area, text="Envoyer la demande", width=220, height=40, fg_color="#27AE60",
            command=self._soumettre_reservation
        ).pack(pady=20)

    def _soumettre_reservation(self):
        msg = self.controller.demander_reservation(
            self.res_groupe.get().strip(),
            self.res_salle.get().strip(),
            self.res_date.get().strip(),
            self.res_creneau.get(),
            self.res_motif.get().strip()
        )
        messagebox.showinfo("Demande envoyée", msg)

    def _vue_indisponibilite(self):
        self._vider_zone()
        ctk.CTkLabel(
            self.main_area, text="Signaler une Indisponibilité (Réajustement Automatique)",
            font=ctk.CTkFont(size=19, weight="bold")
        ).pack(pady=20)

        self.ind_jour = ctk.CTkComboBox(self.main_area, values=JOURS_SEMAINE, width=300)
        self.ind_jour.pack(pady=8)

        self.ind_creneau = ctk.CTkComboBox(self.main_area, values=CRENEAUX_HORAIRES, width=300)
        self.ind_creneau.pack(pady=8)

        self.ind_motif = ctk.CTkEntry(self.main_area, placeholder_text="Motif de l'absence", width=300)
        self.ind_motif.pack(pady=8)

        ctk.CTkButton(
            self.main_area, text="Signaler et Réajuster l'EDT", width=240, height=40, fg_color="#E67E22",
            command=self._valider_indisponibilite
        ).pack(pady=20)

    def _valider_indisponibilite(self):
        msg = self.controller.signaler_indisponibilite_et_reajuster(
            self.ind_jour.get(),
            self.ind_creneau.get(),
            self.ind_motif.get().strip()
        )
        messagebox.showinfo("Réajustement", msg)