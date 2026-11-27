import json
import os
from flask import Flask, jsonify, request

app = Flask(__name__)
DATA_FILE = os.getenv("CATALOGUE_DATA_FILE", "/data/products.json")

DEFAULT_PRODUCTS = [
    {"id": 1, "name": "Huile d'argan bio", "category": "huiles essentielles", "price_tnd": 38.0, "stock": 30},
    {"id": 2, "name": "Savon lavande & karité", "category": "savons", "price_tnd": 11.0, "stock": 80},
    {"id": 3, "name": "Crème visage figue de barbarie", "category": "cosmétiques naturels", "price_tnd": 45.0, "stock": 20},
]


def load_products():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    if not os.path.exists(DATA_FILE):
        save_products(DEFAULT_PRODUCTS)
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_products(items):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "catalogue"}), 200


@app.get("/products")
def get_products():
    items = load_products()
    category = request.args.get("category")
    if category:
        items = [p for p in items if p["category"].lower() == category.lower()]
    return jsonify({"count": len(items), "products": items}), 200


@app.get("/products/<int:product_id>")
def get_product(product_id):
    items = load_products()
    product = next((p for p in items if p["id"] == product_id), None)
    if not product:
        return jsonify({"error": "Produit introuvable"}), 404
    return jsonify(product), 200


@app.post("/products")
def create_product():
    data = request.get_json(silent=True) or {}
    if not data.get("name") or data.get("price_tnd") is None:
        return jsonify({"error": "Champs 'name' et 'price_tnd' requis"}), 400

    items = load_products()
    next_id = max([p["id"] for p in items], default=0) + 1
    new_product = {
        "id": next_id,
        "name": data["name"],
        "category": data.get("category", "artisanal"),
        "price_tnd": float(data["price_tnd"]),
        "stock": int(data.get("stock", 10)),
    }
    items.append(new_product)
    save_products(items)
    return jsonify(new_product), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)