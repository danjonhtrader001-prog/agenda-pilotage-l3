import os
import pandas as pd
import requests
from datetime import datetime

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

    df["Date_Cible"] = pd.to_datetime(df["Date_Cible"], errors="coerce").dt.date
    df["Date_Début_Prépa"] = pd.to_datetime(df["Date_Début_Prépa"], errors="coerce").dt.date

    # Calcul du nombre de jours restants
    df["Jours_Avant_Cible"] = df["Date_Cible"].apply(
        lambda d: (d - today).days if pd.notna(d) else None
    )
    df["Jours_Avant_Prepa"] = df["Date_Début_Prépa"].apply(
        lambda d: (d - today).days if pd.notna(d) else None
    )

    lines = [f"<b>📅 Briefing Agenda — {today.strftime('%d/%m/%Y')}</b>\n"]

    # 1. Conflits partiels
    conflits = df[df["Conflit_Zone_Rouge"] == "CONFLIT PARTIELS"]
    if not conflits.empty:
        lines.append("🚨 <b>CONFLITS PARTIELS À RÉGLER :</b>")
        for _, r in conflits.iterrows():
            j = f"J-{int(r['Jours_Avant_Cible'])}" if pd.notna(r["Jours_Avant_Cible"]) else "?"
            lines.append(f"• {r['Titre']} ({r['Priorité']}) — <b>{j}</b> (cible {r['Date_Cible']})")
        lines.append("")

    # 2. Prochains événements (triés du plus proche au plus lointain)
    a_venir = df[df["Jours_Avant_Cible"].notna() & (df["Jours_Avant_Cible"] >= 0)].sort_values("Jours_Avant_Cible")
    if not a_venir.empty:
        lines.append("⏳ <b>PROCHAINS ÉVÉNEMENTS (Compte à rebours) :</b>")
        for _, r in a_venir.head(8).iterrows():
            j_cible = int(r["Jours_Avant_Cible"])
            j_prepa = int(r["Jours_Avant_Prepa"]) if pd.notna(r["Jours_Avant_Prepa"]) else None
            
            info_prepa = ""
            if j_prepa is not None:
                if j_prepa > 0:
                    info_prepa = f" | prépa dans {j_prepa}j"
                else:
                    info_prepa = " | <b>prépa EN COURS</b>"

            lines.append(f"• <b>J-{j_cible}</b> : {r['Titre']} ({r['Priorité']}){info_prepa}\n   → {r['Action_Suggérée']}")
        lines.append("")

    if conflits.empty and a_venir.empty:
        lines.append("✅ Aucun événement à venir enregistré.")

    send_telegram("\n".join(lines))

if __name__ == "__main__":
    main()

