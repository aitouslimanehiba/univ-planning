import customtkinter as ctk
from tkinter import messagebox
from controllers.admin_controller import AdminController
from services.export_service import ExportService


class AdminView(ctk.CTk):
    def __init__(self, admin_controller: AdminController, export_service: ExportService, utilisateur):
        super().__init__()
        self.controller = admin_controller
        self.exporter = export_service
        self.utilisateur = utilisateur

        self.title(f"Espace Administrateur - {utilisateur.nom_complet()}")
        self.geometry("1050x650")

        self._construire_interface()

    def _construire_interface(self):
        # Barre latérale
        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        sidebar.pack(side="left", fill="y")

        ctk.CTkLabel(
            sidebar, text="ADMINISTRATION", font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(25, 5), padx=20)

        ctk.CTkLabel(
            sidebar, text=self.utilisateur.nom_complet(), text_color="gray"
        ).pack(pady=(0, 25))

        boutons = [
            ("Générer Emploi du Temps", self._vue_generation),
            ("Réservations en attente", self._vue_reservations),
            ("Statistiques & Occupation", self._vue_statistiques),
            ("Exporter EDT", self._vue_exports),
        ]
        for texte, cmd in boutons:
            ctk.CTkButton(sidebar, text=texte, width=180, height=38, command=cmd).pack(pady=8, padx=20)

        ctk.CTkButton(
            sidebar, text="Quitter", width=180, fg_color="#C0392B", hover_color="#922B21", command=self.destroy
        ).pack(side="bottom", pady=20, padx=20)

        # Zone principale dynamique
        self.main_area = ctk.CTkFrame(self, corner_radius=10)
        self.main_area.pack(side="right", fill="both", expand=True, padx=15, pady=15)

        self._vue_generation()

    def _vider_zone(self):
        for widget in self.main_area.winfo_children():
            widget.destroy()

    def _vue_generation(self):
        self._vider_zone()
        ctk.CTkLabel(
            self.main_area, text="Génération Automatique des Emplois du Temps",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=20)

        form = ctk.CTkFrame(self.main_area, fg_color="transparent")
        form.pack(pady=10)

        self.filiere_entry = ctk.CTkEntry(form, placeholder_text="ID Filière (ex: FIL_01)", width=220)
        self.filiere_entry.insert(0, "FIL_01")
        self.filiere_entry.pack(side="left", padx=10)

        ctk.CTkButton(
            form, text="Lancer la génération", fg_color="#27AE60", hover_color="#1E8449",
            command=self._executer_generation
        ).pack(side="left", padx=10)

        self.resultat_box = ctk.CTkTextbox(self.main_area, width=720, height=380)
        self.resultat_box.pack(pady=15, padx=20)
        self._afficher_seances_actuelles()

    def _executer_generation(self):
        fid = self.filiere_entry.get().strip()
        res = self.controller.lancer_generation_edt(fid)
        messagebox.showinfo("Génération terminée", f"Séances créées : {res['creees']}\nÉchecs : {len(res['echecs'])}")
        self._afficher_seances_actuelles()

    def _afficher_seances_actuelles(self):
        self.resultat_box.delete("1.0", "end")
        seances = self.controller.db.find("seances", statut="confirmee")
        if not seances:
            self.resultat_box.insert("end", "Aucune séance planifiée pour le moment.\n")
            return
        for s in seances:
            ligne = f"[{s['jour']} | {s['creneau']}] {s['type_seance']} - Matière: {s['matiere_id']} | Groupe: {s['groupe_id']} | Salle: {s['salle_id']}\n"
            self.resultat_box.insert("end", ligne)

    def _vue_reservations(self):
        self._vider_zone()
        ctk.CTkLabel(
            self.main_area, text="Demandes de Réservation (Rattrapages)",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=20)

        demandes = self.controller.lister_demandes_reservation()
        if not demandes:
            ctk.CTkLabel(self.main_area, text="Aucune demande en attente.").pack(pady=30)
            return

        for d in demandes:
            card = ctk.CTkFrame(self.main_area)
            card.pack(fill="x", padx=30, pady=8)

            info = f"{d['id']} | Prof: {d['enseignant_id']} | Salle: {d['salle_id']} | {d['date']} ({d['creneau']}) - {d['motif']}"
            ctk.CTkLabel(card, text=info).pack(side="left", padx=15, pady=12)

            ctk.CTkButton(
                card, text="Valider", width=80, fg_color="#27AE60",
                command=lambda rid=d["id"]: self._decider_res(rid, "validee")
            ).pack(side="right", padx=5)

            ctk.CTkButton(
                card, text="Rejeter", width=80, fg_color="#C0392B",
                command=lambda rid=d["id"]: self._decider_res(rid, "rejetee")
            ).pack(side="right", padx=5)

    def _decider_res(self, rid: str, decision: str):
        _, msg = self.controller.traiter_reservation(rid, decision)
        messagebox.showinfo("Réservation", msg)
        self._vue_reservations()

    def _vue_statistiques(self):
        self._vider_zone()
        stats = self.controller.statistiques_occupation()
        ctk.CTkLabel(
            self.main_area, text="Statistiques d'Occupation des Salles",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=20)

        ctk.CTkLabel(
            self.main_area,
            text=f"Séances confirmées : {stats['total_seances']}   |   Taux d'occupation global : {stats['taux_occupation_global']}%",
            font=ctk.CTkFont(size=15)
        ).pack(pady=10)

        box = ctk.CTkTextbox(self.main_area, width=600, height=320)
        box.pack(pady=15)
        for creneau, nb in stats["charge_par_creneau"].items():
            box.insert("end", f"{creneau} : {nb} salle(s) occupée(s)\n")

    def _vue_exports(self):
        self._vider_zone()
        ctk.CTkLabel(
            self.main_area, text="Exporter l'Emploi du Temps",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=25)

        seances = self.controller.db.find("seances", statut="confirmee")

        ctk.CTkButton(
            self.main_area, text="Exporter en PDF (.pdf)", width=250, height=42,
            command=lambda: messagebox.showinfo("Export PDF", f"Fichier créé :\n{self.exporter.exporter_pdf(seances)}")
        ).pack(pady=10)

        ctk.CTkButton(
            self.main_area, text="Exporter en Excel (.xlsx)", width=250, height=42,
            command=lambda: messagebox.showinfo("Export Excel", f"Fichier créé :\n{self.exporter.exporter_excel(seances)}")
        ).pack(pady=10)

        ctk.CTkButton(
            self.main_area, text="Exporter en Image (.png)", width=250, height=42,
            command=lambda: messagebox.showinfo("Export Image", f"Fichier créé :\n{self.exporter.exporter_image(seances)}")
        ).pack(pady=10)