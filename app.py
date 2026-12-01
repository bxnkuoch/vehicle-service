import json
import os
import sqlite3
from decimal import Decimal, InvalidOperation

from flask import Flask, g, jsonify, redirect, request
from werkzeug.exceptions import BadRequest, HTTPException

import db
from validation import validate_vehicle


def create_app(database_path=None):
    #Build the Flask app. Tests call this with a temporary database file
    app = Flask(__name__)
    app.config["DATABASE"] = database_path or os.environ.get("DATABASE", "vehicles.db")

    conn = db.connect(app.config["DATABASE"])
    db.create_table(conn)
    conn.close()

    # Database connection: one per request

    def get_db():
        if "db" not in g:
            g.db = db.connect(app.config["DATABASE"])
        return g.db

    @app.teardown_appcontext
    def close_db(exception):
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()

    # Docs: a way to explore and try the API

    @app.get("/")
    def home():
        return redirect("/docs")

    @app.get("/docs")
    def docs():
        # UI page that reads static/openapi.yaml
        return app.send_static_file("docs.html")

    # Endpoints

    @app.get("/vehicle")
    def list_vehicles():
        return jsonify(db.list_vehicles(get_db())), 200

    @app.post("/vehicle")
    def create_vehicle():
        data = read_json_body()  # could stop here with a 400
        vehicle, errors = validate_vehicle(data)
        if errors:
            return validation_error(errors)
        try:
            created = db.insert_vehicle(get_db(), vehicle)
        except sqlite3.IntegrityError:
            return error_response(409, f"A vehicle with VIN {vehicle['vin']} already exists")
        return jsonify(created), 201

    @app.get("/vehicle/<vin>")
    def get_vehicle(vin):
        vehicle = db.get_vehicle(get_db(), vin)
        if vehicle is None:
            return not_found(vin)
        return jsonify(vehicle), 200

    @app.put("/vehicle/<vin>")
    def update_vehicle(vin):
        if db.get_vehicle(get_db(), vin) is None:
            return not_found(vin)
        data = read_json_body()
        # The VIN comes from the URL, so the body may leave it out.
        vehicle, errors = validate_vehicle(data, require_vin=False)
        if "vin" in vehicle and vehicle["vin"] != vin.upper():
            # Changing a vehicle's identifier is not allowed.
            errors.append({"field": "vin", "message": "must match the VIN in the URL"})
        if errors:
            return validation_error(errors)
        updated = db.update_vehicle(get_db(), vin, vehicle)
        return jsonify(updated), 200

    @app.delete("/vehicle/<vin>")
    def delete_vehicle(vin):
        if db.get_vehicle(get_db(), vin) is None:
            return not_found(vin)
        db.delete_vehicle(get_db(), vin)
        return "", 204

    # Errors: always answer with JSON

    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        """
        # sends errors as JSON
        #   400 - the request body can't be read (raised by read_json_body)
        #   404 - the URL doesn't exist, like /cars
        #   405 - the URL exists but not for that method, like PATCH /vehicle
        """
        return error_response(e.code, e.description)

    @app.errorhandler(Exception)
    def handle_unexpected_error(e):
        app.logger.exception("Unhandled error")
        return error_response(500, "Internal server error")

    return app


# Helpers


def read_json_body():
    #Parse request body as JSON object, or stop with 400 Bad Request
    raw = request.get_data(as_text=True)
    if not raw.strip():
        raise BadRequest("Request body is required")
    try:
        data = json.loads(raw, parse_float=Decimal)
    except (ValueError, InvalidOperation, RecursionError):
        # Broken JSON, a number too extreme for Decimal
        raise BadRequest("Request body could not be parsed as JSON") from None
    if not isinstance(data, dict):
        raise BadRequest("Request body must be a JSON object representing a vehicle")
    return data


def error_response(status, message, details=None):
    body = {"error": message}
    if details:
        body["details"] = details
    return jsonify(body), status


def validation_error(errors):
    return error_response(422, "Vehicle is invalid", errors)


def not_found(vin):
    return error_response(404, f"No vehicle with VIN {vin}")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    create_app().run(host="127.0.0.1", port=port, debug=False)
