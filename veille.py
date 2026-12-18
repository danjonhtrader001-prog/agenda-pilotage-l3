def get_worksheet():
  creds = Credentials.from_service_account_info(CREDS_JSON, scopes=SCOPES)
  print("Email utilisé :", creds.service_account_email)
  print("Longueur de SHEET_ID :", len(SHEET_ID))
  print("SHEET_ID exact (entre crochets) :", f"[{SHEET_ID}]")
  client = gspread.authorize(creds)
  sheet = client.open_by_key(SHEET_ID.strip())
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
