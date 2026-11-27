import json
import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)
NOTIF_FILE = os.getenv("NOTIF_DATA_FILE", "/data/notifications.json")

def load_notifications():
    os.makedirs(os.path.dirname(NOTIF_FILE), exist_ok=True)
    if not os.path.exists(NOTIF_FILE):
        with open(NOTIF_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)
    with open(NOTIF_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_notifications(items):
    os.makedirs(os.path.dirname(NOTIF_FILE), exist_ok=True)
    with open(NOTIF_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "notifications"}), 200

@app.get("/notifications")
def list_notifications():
    items = load_notifications()
    return jsonify({"count": len(items), "notifications": items}), 200

@app.post("/notify")
def send_notification():
    data = request.get_json(silent=True) or {}
    recipient = data.get("recipient")
    message = data.get("message")
    if not recipient or not message:
        return jsonify({"error": "recipient and message are required"}), 400
    items = load_notifications()
    notif = {
        "id": len(items) + 1,
        "recipient": recipient,
        "channel": data.get("channel", "email"),
        "message": message,
        "sent_at": datetime.now(timezone.utc).isoformat(),
    }
    items.append(notif)
    save_notifications(items)
    return jsonify({"status": "sent", "notification": notif}), 201

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)
