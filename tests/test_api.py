import pytest

from app import create_app

VEHICLE = {
    "vin": "1HGCM82633A004352",
    "manufacturer_name": "Honda",
    "description": "Silver sedan",
    "horse_power": 240,
    "model_name": "Accord",
    "model_year": 2003,
    "purchase_price": 12500.50,
    "fuel_type": "Gasoline",
}


@pytest.fixture
def client(tmp_path):
    app = create_app(str(tmp_path / "test.db"))
    return app.test_client()


def create(client, **overrides):
    return client.post("/vehicle", json=VEHICLE | overrides)


# GET /vehicle


def test_list_returns_all_vehicles(client):
    create(client, vin="AAA111")
    create(client, vin="BBB222")
    vins = [v["vin"] for v in client.get("/vehicle").get_json()]
    assert vins == ["AAA111", "BBB222"]


# POST /vehicle


def test_create_returns_201_and_the_new_vehicle(client):
    response = create(client)
    assert response.status_code == 201
    body = response.get_json()
    assert isinstance(body["id"], int)
    assert body["vin"] == VEHICLE["vin"]
    assert body["horse_power"] == 240
    assert body["purchase_price"] == "12500.50"


def test_duplicate_vin_is_case_insensitive(client):
    create(client, vin="abc123")
    response = create(client, vin="ABC123")
    assert response.status_code == 409


# 400 Bad Request: the body can't be read as a JSON object


@pytest.mark.parametrize(
    "body",
    [
        "",
        "{not json",
        "[]",
        '{"purchase_price": 1e99999999999999999999}',  # too extreme for Decimal
        "[" * 200_000,  # nested too deeply
    ],
)
def test_unparseable_body_returns_400(client, body):
    response = client.post("/vehicle", data=body, content_type="application/json")
    assert response.status_code == 400
    assert response.is_json
    assert "error" in response.get_json()


# 422 Unprocessable Entity: a JSON object with bad fields


def test_invalid_fields_return_422_with_every_error(client):
    response = create(client, horse_power=-1, model_year="2003", fuel_type=None)
    assert response.status_code == 422
    body = response.get_json()
    assert body["error"] == "Vehicle is invalid"
    assert sorted(d["field"] for d in body["details"]) == [
        "fuel_type",
        "horse_power",
        "model_year",
    ]


# GET /vehicle/<vin>


def test_get_is_case_insensitive(client):
    create(client)
    response = client.get(f"/vehicle/{VEHICLE['vin'].lower()}")
    assert response.status_code == 200
    assert response.get_json()["model_name"] == "Accord"


# PUT /vehicle/<vin>


def test_update_returns_200_and_the_updated_vehicle(client):
    created = create(client).get_json()
    changes = VEHICLE | {"horse_power": 300}
    del changes["vin"]
    response = client.put(f"/vehicle/{VEHICLE['vin'].lower()}", json=changes)
    assert response.status_code == 200
    assert response.get_json() == created | {"horse_power": 300}


def test_update_cannot_change_the_vin(client):
    create(client)
    response = client.put(f"/vehicle/{VEHICLE['vin']}", json=VEHICLE | {"vin": "OTHER1"})
    assert response.status_code == 422
    assert response.get_json()["details"][0]["field"] == "vin"


# DELETE /vehicle/<vin>


def test_delete_returns_204_with_no_body(client):
    create(client)
    response = client.delete(f"/vehicle/{VEHICLE['vin'].lower()}")
    assert response.status_code == 204
    assert response.data == b""
    assert client.get(f"/vehicle/{VEHICLE['vin']}").status_code == 404


# Not found


def test_unknown_vin_returns_404(client):
    assert client.get("/vehicle/NOPE").status_code == 404
    assert client.put("/vehicle/NOPE", json=VEHICLE).status_code == 404
    assert client.delete("/vehicle/NOPE").status_code == 404
