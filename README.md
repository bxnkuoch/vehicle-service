# Vehicle Service

Built with **Python, Flask and SQLite**.

## How to start it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python app.py          # open http://127.0.0.1:8080
```

Then open **http://127.0.0.1:8080/docs** in a browser to see the web service.
Opening `http://127.0.0.1:8080` takes you there too.

To run the tests, use `pytest`.

The database is a single file, `vehicles.db`, created automatically on first
run. Set `DATABASE=/some/path.db` or `PORT=9000` to change either.

## API

| Method   | URL               | Success          | Body sent      | Body returned          |
|----------|-------------------|------------------|----------------|------------------------|
| `GET`    | `/vehicle`        | `200 OK`         | none           | list of all vehicles   |
| `POST`   | `/vehicle`        | `201 Created`    | a vehicle      | the new vehicle        |
| `GET`    | `/vehicle/{vin}`  | `200 OK`         | none           | that vehicle           |
| `PUT`    | `/vehicle/{vin}`  | `200 OK`         | a vehicle      | the updated vehicle    |
| `DELETE` | `/vehicle/{vin}`  | `204 No Content` | none           | none                   |

### A vehicle

```json
{
  "vin": "1HGCM82633A004352",
  "manufacturer_name": "Honda",
  "description": "Silver sedan",
  "horse_power": 240,
  "model_name": "Accord",
  "model_year": 2003,
  "purchase_price": 12500.50,
  "fuel_type": "Gasoline"
}
```

Responses also include `id`, a number the database assigns to each new vehicle.

| Field               | Rules                                                          |
|---------------------|----------------------------------------------------------------|
| `vin`               | 1 to 17 letters or digits, unique regardless of case           |
| `manufacturer_name` | non-blank string                                               |
| `description`       | non-blank string                                               |
| `horse_power`       | whole number, 1 or more                                        |
| `model_name`        | non-blank string                                               |
| `model_year`        | whole number, 1 up to next year                                |
| `purchase_price`    | number or numeric string, 0 or more, at most 2 decimal places  |
| `fuel_type`         | non-blank string                                               |

Every field is required, and `null` counts as missing.

### Errors

Every error comes back as JSON:

| Status                     | When                                                         |
|----------------------------|--------------------------------------------------------------|
| `400 Bad Request`          | The body is empty, isn't valid JSON, or isn't a JSON object  |
| `404 Not Found`            | No vehicle has that VIN                                      |
| `409 Conflict`             | `POST` with a VIN that already exists                        |
| `422 Unprocessable Entity` | The body is a JSON object, but one or more fields are invalid |

```json
{ "error": "Request body could not be parsed as JSON" }
```

A 422 lists **every** problem:

```json
{
  "error": "Vehicle is invalid",
  "details": [
    { "field": "horse_power", "message": "must be an integer" },
    { "field": "model_year", "message": "is required" }
  ]
}
```

### If you want to use curl

```bash
# Create
curl -i -X POST 127.0.0.1:8080/vehicle -H 'Content-Type: application/json' -d '{
  "vin": "1HGCM82633A004352", "manufacturer_name": "Honda",
  "description": "Silver sedan", "horse_power": 240, "model_name": "Accord",
  "model_year": 2003, "purchase_price": 12500.50, "fuel_type": "Gasoline"}'

# Read
curl -i 127.0.0.1:8080/vehicle
curl -i 127.0.0.1:8080/vehicle/1hgcm82633a004352

# Update (the VIN can be left out of the body; it comes from the URL)
curl -i -X PUT 127.0.0.1:8080/vehicle/1HGCM82633A004352 -H 'Content-Type: application/json' -d '{
  "manufacturer_name": "Honda", "description": "Repainted blue", "horse_power": 240,
  "model_name": "Accord", "model_year": 2003, "purchase_price": 11000, "fuel_type": "Gasoline"}'

# Delete
curl -i -X DELETE 127.0.0.1:8080/vehicle/1HGCM82633A004352
```

## What each file does

```
app.py            HTTP layer: one function per endpoint, JSON parsing, error responses
validation.py     Rules for what makes a vehicle valid
db.py             The table definition and every SQL query
static/
  openapi.yaml    The API description (endpoints, fields, errors) in OpenAPI format
  docs.html       Swagger UI page served at /docs, which renders openapi.yaml
tests/
  test_validation.py   Unit tests for the validation rules
  test_api.py          Component tests: real requests against a real SQLite file
```
