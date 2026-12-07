import os

# Chemins des dossiers
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "database")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")

# Grille horaire standard de la UNIV
JOURS_SEMAINE = [
    "Lundi",
    "Mardi",
    "Mercredi",
    "Jeudi",
    "Vendredi",
    "Samedi"
]

CRENEAUX_HORAIRES = [
    "08:30-10:30",
    "10:30-12:30",
    "14:30-16:30",
    "16:30-18:30"
]

# Rôles utilisateurs
ROLES = ["administrateur", "enseignant", "etudiant"]

# Types de séances et de salles
TYPES_SEANCE = ["CM", "TD", "TP"]
TYPES_SALLE = ["Amphithéâtre", "Salle TD", "Salle TP"]