"""Rafraîchit chaque jour le message de #status tant que l'extension marche.

Lancé toutes les heures par promo.yml ; ne fait quelque chose qu'une fois par jour (UTC) et seulement si
status.json dit « online ». Il réécrit le message de #status (posté par le webhook de #status) avec
« Still working as of: <date du jour> ». En maintenance ou en panne, il ne touche à rien : le message
posé par `npm run status` reste tel quel.

Le texte doit rester identique au message `status` de src/messages/content.mjs (dépôt RapidTools).
Secret : DISCORD_STATUS_WEBHOOK_URL. État : status_daily_state.json.
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).parent
STATE = ROOT / "status_daily_state.json"
DRY = "--dry" in sys.argv


def main() -> int:
    status = json.loads((ROOT / "status.json").read_text())
    if status.get("state") != "online":
        print(f"statut {status.get('state')} : message laissé tel quel")
        return 0
    msg_id = status.get("message_id")
    if not msg_id:
        print("! message_id absent de status.json")
        return 1

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if state.get("last") == today and not DRY:
        print(f"déjà rafraîchi aujourd'hui ({today})")
        return 0

    lines = ["🟢 Operational", f"Current version: **{status.get('version') or 'V6'}**"]
    if status.get("released"):
        released = int(datetime.fromisoformat(status["released"] + "T12:00:00+00:00").timestamp())
        lines.append(f"Released: <t:{released}:D>")
    lines.append(f"Still working as of: <t:{int(time.time())}:D>")
    if status.get("note"):
        lines += ["", status["note"]]
    lines += ["", "When TikTok changes something, we update the extension fast and email every customer when it works again."]

    payload = {
        "embeds": [{
            "title": "📡 Rapid Quality status",
            "color": 0x22C55E,
            "description": "\n".join(lines),
            "footer": {"text": "Last updated"},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }],
        "allowed_mentions": {"parse": []},
    }
    if DRY:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    url = os.environ["DISCORD_STATUS_WEBHOOK_URL"].split("?")[0].rstrip("/")
    r = requests.patch(f"{url}/messages/{msg_id}", json=payload, timeout=20)
    if r.status_code >= 300:
        print(f"! Discord {r.status_code}")
        return 1
    STATE.write_text(json.dumps({"last": today}) + "\n")
    print(f"#status rafraîchi : toujours fonctionnel au {today}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
