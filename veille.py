import json
import os
from datetime import datetime
import feedparser
import gspread
from google.oauth2.service_account import Credentials

# Configuration depuis les GitHub Secrets
SHEET_ID = os.environ["GOOGLE_SHEET_ID"]
CREDS_JSON = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])

# Flux RSS à surveiller (tu pourras en ajouter d'autres facilement)
SOURCES = [
    ("Quant / Finance", "https://news.google.com/rss/search?q=quantitative+finance+internship+OR+stage+quant+when:7d&hl=en-US&gl=US&ceid=US:en"),
    ("Compétitions", "https://news.google.com/rss/search?q=kaggle+competition+finance+OR+quant+when:7d&hl=en-US&gl=US&ceid=US:en"),
    ("Aides Étudiantes", "https://news.google.com/rss/search?q=distribution+alimentaire+étudiants+paris+OR+crous+when:7d&hl=fr&gl=FR&ceid=FR:fr"),
]

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

def get_worksheet():
    creds = Credentials.from_service_account_info(CREDS_JSON, scopes=SCOPES)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(SHEET_ID)
    return sheet.worksheet("Veille_Entrante")

def main():
    ws = get_worksheet()
    existing_values = ws.get_all_values()
    
    # Si l'onglet est vide, on ajoute les en-têtes
    if not existing_values:
        ws.append_row(["Date_Détection", "Catégorie", "Titre", "Lien", "Statut"])
        existing_links = set()
    else:
        # Colonne D (index 3) = Lien, pour éviter les doublons
        existing_links = {row[3] for row in existing_values[1:] if len(row) > 3}

    today = datetime.now().strftime("%Y-%m-%d")
    new_rows = []

    for categorie, url in SOURCES:
        feed = feedparser.parse(url)
        for entry in feed.entries[:5]:  # Max 5 nouveautés par source et par jour
            link = entry.get("link", "").strip()
            title = entry.get("title", "").strip()
            if link and link not in existing_links:
                new_rows.append([today, categorie, title, link, "À trier"])
                existing_links.add(link)

    if new_rows:
        ws.append_rows(new_rows)
        print(f"{len(new_rows)} nouvel(le)s opportunité(s) ajoutée(s) dans Veille_Entrante.")
    else:
        print("Aucune nouvelle opportunité aujourd'hui.")

if __name__ == "__main__":
    main()
