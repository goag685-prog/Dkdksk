import requests
from config import LOG_WEBHOOK_URL

def send_log(title, description, color=0x5865F2, fields=None):
    if not LOG_WEBHOOK_URL:
        print("LOG_WEBHOOK_URL not configured; webhook log skipped.")
        return
    payload = {
        "embeds": [{
            "title": title,
            "description": description,
            "color": color,
            "fields": fields or [],
            "footer": {"text": "DC Security • Verification audit"},
        }]
    }
    try:
        response = requests.post(LOG_WEBHOOK_URL, json=payload, timeout=10)
        response.raise_for_status()
    except requests.RequestException as exc:
        print(f"Webhook delivery failed: {exc}")
