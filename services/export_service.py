import os
import pandas as pd
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import landscape, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

from config.database_manager import DatabaseManager
from config.settings import EXPORT_DIR, JOURS_SEMAINE, CRENEAUX_HORAIRES


class ExportService:
    def __init__(self, db: DatabaseManager):
        self.db = db
        os.makedirs(EXPORT_DIR, exist_ok=True)

    def _nom_enseignant(self, enseignant_id: str) -> str:
        ens = self.db.get_by_id("enseignants", enseignant_id)
        if not ens:
            return str(enseignant_id)
        uid = ens.get("utilisateur_id", enseignant_id)
        user = self.db.get_by_id("utilisateurs", uid)
        if user:
            return f"{user.get('prenom', '')} {user.get('nom', '')}".strip()
        return ens.get("nom", str(enseignant_id))

    def _construire_grille(self, seances: list) -> pd.DataFrame:
        """Construit un tableau croisé (Créneaux x Jours) lisible avec les noms réels."""
        grille = {jour: {creneau: "" for creneau in CRENEAUX_HORAIRES} for jour in JOURS_SEMAINE}

        for s in seances:
            jour = s["jour"]
            creneau = s["creneau"]
            if jour in grille and creneau in grille[jour]:
                matiere = self.db.get_by_id("matieres", s["matiere_id"])
                salle = self.db.get_by_id("salles", s["salle_id"])
                groupe = self.db.get_by_id("groupes", s["groupe_id"])

                nom_matiere = matiere["nom"] if matiere else s["matiere_id"]
                nom_salle = salle["nom"] if salle else s["salle_id"]
                nom_groupe = groupe["nom"] if groupe else s["groupe_id"]
                nom_prof = self._nom_enseignant(s.get("enseignant_id", ""))

                texte = f"{nom_matiere} ({s['type_seance']})\n{nom_prof}\nSalle: {nom_salle} | {nom_groupe}"
                if grille[jour][creneau]:
                    grille[jour][creneau] += "\n---\n" + texte
                else:
                    grille[jour][creneau] = texte

        df = pd.DataFrame(grille, index=CRENEAUX_HORAIRES)
        df.index.name = "Créneau"
        return df

    def exporter_excel(self, seances: list, nom_fichier: str = "emploi_du_temps.xlsx") -> str:
        """Exporte l'emploi du temps au format Excel (.xlsx) avec colonnes ajustées."""
        df = self._construire_grille(seances)
        chemin = os.path.join(EXPORT_DIR, nom_fichier)
        with pd.ExcelWriter(chemin, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Emploi du Temps")
            ws = writer.sheets["Emploi du Temps"]
            ws.column_dimensions["A"].width = 18
            for col_letter in ["B", "C", "D", "E", "F", "G"]:
                ws.column_dimensions[col_letter].width = 28
            for row in ws.iter_rows(min_row=2, max_row=len(df) + 1):
                ws.row_dimensions[row[0].row].height = 55
                for cell in row:
                    cell.alignment = cell.alignment.copy(wrap_text=True, vertical="center", horizontal="center")
        return chemin

    def exporter_pdf(self, seances: list, titre: str = "Emploi du Temps — UNIV Tanger",
                     nom_fichier: str = "emploi_du_temps.pdf") -> str:
        """Exporte l'emploi du temps au format PDF paysage."""
        df = self._construire_grille(seances)
        chemin = os.path.join(EXPORT_DIR, nom_fichier)

        doc = SimpleDocTemplate(chemin, pagesize=landscape(A4))
        styles = getSampleStyleSheet()
        elements = [Paragraph(titre, styles["Title"]), Spacer(1, 12)]

        data = [["Créneau"] + list(df.columns)]
        for creneau, row in df.iterrows():
            data.append([creneau] + [row[col] for col in df.columns])

        table = Table(data, colWidths=[85] + [115] * len(df.columns))
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.lightgrey])
        ]))

        elements.append(table)
        doc.build(elements)
        return chemin

    def exporter_image(self, seances: list, titre: str = "Emploi du Temps — UNIV Tanger",
                       nom_fichier: str = "emploi_du_temps.png") -> str:
        """Exporte l'emploi du temps sous forme d'image PNG stylisée."""
        df = self._construire_grille(seances)
        chemin = os.path.join(EXPORT_DIR, nom_fichier)

        fig, ax = plt.subplots(figsize=(15, 7))
        ax.axis("off")
        ax.set_title(titre, fontsize=14, fontweight="bold", pad=16, color="#1F4E78")

        table = ax.table(
            cellText=df.values,
            rowLabels=df.index,
            colLabels=df.columns,
            loc="center",
            cellLoc="center"
        )
        table.auto_set_font_size(False)
        table.set_fontsize(7.5)
        table.scale(1, 3.8)

        for (row, col), cell in table.get_celld().items():
            cell.set_edgecolor("#cbd5e1")
            if row == 0 or col == -1:
                cell.set_facecolor("#1F4E78")
                cell.get_text().set_color("white")
                cell.get_text().set_weight("bold")
            elif row % 2 == 1:
                cell.set_facecolor("#f8fafc")

        plt.tight_layout()
        plt.savefig(chemin, dpi=200)
        plt.close(fig)
        return chemin
