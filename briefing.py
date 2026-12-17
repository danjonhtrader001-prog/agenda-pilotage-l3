import os
import pandas as pd
import requests
from datetime import datetime, timedelta

SHEET_CSV_URL = os.environ["SHEET_CSV_URL"]
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    resp = requests.post(url, json=payload, timeout=15)
    resp.raise_for_status()

def main():
    df = pd.read_csv(SHEET_CSV_URL)
    df = df.dropna(subset=["Titre"])
    df = df[~df["Statut"].isin(["Terminé", "Annulé"])]

    today = datetime.now().date()
    in_7_days = today + timedelta(days=7)

    df["Date_Cible"] = pd.to_datetime(df["Date_Cible"], errors="coerce").dt.date
    df["Date_Début_Prépa"] = pd.to_datetime(df["Date_Début_Prépa"], errors="coerce").dt.date

    deadlines = df[(df["Date_Cible"] >= today) & (df["Date_Cible"] <= in_7_days)]
    prepa_start = df[(df["Date_Début_Prépa"] >= today) & (df["Date_Début_Prépa"] <= in_7_days)]
    conflits = df[df["Conflit_Zone_Rouge"] == "CONFLIT PARTIELS"]

    lines = [f"<b>📅 Briefing Agenda — {today.strftime('%d/%m/%Y')}</b>\n"]

    if not conflits.empty:
        lines.append("🚨 <b>CONFLITS PARTIELS À RÉGLER :</b>")
        for _, r in conflits.iterrows():
            lines.append(f"• {r['Titre']} ({r['Priorité']}) — cible {r['Date_Cible']}")
        lines.append("")

    if not deadlines.empty:
        lines.append("⏰ <b>DEADLINES (7 prochains jours) :</b>")
        for _, r in deadlines.iterrows():
            lines.append(f"• <b>{r['Titre']}</b> ({r['Date_Cible']}) → {r['Action_Suggérée']}")
        lines.append("")

    if not prepa_start.empty:
        lines.append("🚀 <b>À DÉMARRER CETTE SEMAINE :</b>")
        for _, r in prepa_start.iterrows():
            lines.append(f"• {r['Titre']} (début prépa {r['Date_Début_Prépa']}) → {r['Action_Suggérée']}")
        lines.append("")

    if deadlines.empty and prepa_start.empty and conflits.empty:
        lines.append("✅ Aucune urgence dans les 7 prochains jours. Concentre-toi sur tes UE clés.")

    send_telegram("\n".join(lines))

if __name__ == "__main__":
    main()
