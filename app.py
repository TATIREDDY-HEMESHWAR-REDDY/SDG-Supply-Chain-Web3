"""Flask API + dashboard for the SDG supply chain tracker.

On start it compiles and deploys SupplyChain.sol (in-process test chain by default,
or the node at RPC_URL), trains/loads the fraud model, and serves the dashboard at /.
"""

from __future__ import annotations

import json

from flask import Flask, jsonify, request, send_from_directory

from sdg import carbon, fraud
from sdg.chain import ChainError, SupplyChain


def create_app(chain: SupplyChain | None = None) -> Flask:
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config["chain"] = chain or SupplyChain.deploy()
    fraud.load_model()

    def body() -> dict:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Send a JSON object")
        return data

    def need(data: dict, *keys: str) -> list:
        missing = [k for k in keys if data.get(k) in (None, "")]
        if missing:
            raise ValueError(f"Missing: {', '.join(missing)}")
        return [data[k] for k in keys]

    @app.errorhandler(ValueError)
    def bad_input(err):
        return jsonify(error=str(err)), 400

    @app.errorhandler(ChainError)
    def reverted(err):
        text = str(err).lower()
        status = 403 if ("role" in text or "admin" in text) else 404 if "not found" in text else 400
        return jsonify(error=str(err)), status

    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/info")
    def info():
        c = app.config["chain"]
        return jsonify(contract=c.address, chain_id=c.w3.eth.chain_id, accounts=c.accounts)

    @app.get("/api/shipments")
    def list_shipments():
        return jsonify(app.config["chain"].list_products())

    @app.post("/api/shipments")
    def add_shipment():
        data = body()
        name, origin, destination, mode = (str(v).strip() for v in need(data, "name", "origin", "destination", "mode"))
        distance, weight = float(data.get("distance_km", 0)), float(data.get("weight_tonnes", 0))
        kg = carbon.footprint_kg(distance, weight, mode)
        product = app.config["chain"].add_product(data.get("actor", "manufacturer"), name[:80], origin[:80], destination[:80], round(kg * 1000))
        return jsonify(product), 201

    @app.get("/api/shipments/<int:pid>")
    def get_shipment(pid: int):
        c = app.config["chain"]
        return jsonify({**c.get_product(pid), "history": c.history(pid)})

    @app.post("/api/shipments/<int:pid>/advance")
    def advance(pid: int):
        (actor,) = need(body(), "actor")
        c = app.config["chain"]
        return jsonify({**c.advance(str(actor), pid), "history": c.history(pid)})

    @app.post("/api/carbon")
    def carbon_estimate():
        data = body()
        distance, weight = float(data.get("distance_km", 0)), float(data.get("weight_tonnes", 0))
        return jsonify(carbon.compare_modes(distance, weight))

    @app.post("/api/fraud/score")
    def fraud_score():
        data = body()
        need(data, "mode", "distance_km", "weight_tonnes", "declared_hours", "price_inr")
        return jsonify(fraud.score(data))

    @app.get("/api/fraud/model")
    def model_metrics():
        return jsonify(json.loads(fraud.METRICS_PATH.read_text()))

    return app


if __name__ == "__main__":
    create_app().run(port=5050, debug=False)
