import json
import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request
import requests

app = Flask(__name__)
ORDERS_FILE = os.getenv("ORDERS_DATA_FILE", "/data/orders.json")
CATALOGUE_URL = os.getenv("CATALOGUE_URL", "http://catalogue:5001")
NOTIFICATIONS_URL = os.getenv("NOTIFICATIONS_URL", "http://notifications:5003")

def load_orders():
    os.makedirs(os.path.dirname(ORDERS_FILE), exist_ok=True)
    if not os.path.exists(ORDERS_FILE):
        with open(ORDERS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)
    with open(ORDERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_orders(items):
    os.makedirs(os.path.dirname(ORDERS_FILE), exist_ok=True)
    with open(ORDERS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "commandes"}), 200

@app.get("/orders")
def list_orders():
    items = load_orders()
    return jsonify({"count": len(items), "orders": items}), 200

@app.post("/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    quantity = int(data.get("quantity", 1))
    customer_email = data.get("customer_email", "client@exemple.tn")
    if not product_id or quantity <= 0:
        return jsonify({"error": "product_id and quantity (> 0) are required"}), 400
    try:
        resp = requests.get(f"{CATALOGUE_URL}/products/{product_id}", timeout=5)
    except requests.RequestException as exc:
        return jsonify({"error": "Catalogue service unavailable", "details": str(exc)}), 503
    if resp.status_code != 200:
        return jsonify({"error": "Product not found in catalogue"}), 404
    product = resp.json()
    total_tnd = round(float(product["price_tnd"]) * quantity, 2)
    orders = load_orders()
    order = {
        "id": len(orders) + 1,
        "product_id": product_id,
        "product_name": product["name"],
        "quantity": quantity,
        "total_tnd": total_tnd,
        "customer_email": customer_email,
        "status": "confirmed",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    orders.append(order)
    save_orders(orders)
    notif_payload = {
        "recipient": customer_email,
        "channel": "email",
        "message": f"Order #{order['id']} confirmed: {quantity}x {product['name']} ({total_tnd} TND).",
    }
    try:
        requests.post(f"{NOTIFICATIONS_URL}/notify", json=notif_payload, timeout=5)
    except requests.RequestException:
        pass
    return jsonify(order), 201

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
