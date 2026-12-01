import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vehicle (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    vin               TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    manufacturer_name TEXT    NOT NULL,
    description       TEXT    NOT NULL,
    horse_power       INTEGER NOT NULL,
    model_name        TEXT    NOT NULL,
    model_year        INTEGER NOT NULL,
    purchase_price    TEXT    NOT NULL,
    fuel_type         TEXT    NOT NULL
)
"""

# Names like :vin are placeholders. SQLite fills in :vin with vehicle["vin"]
INSERT = """
INSERT INTO vehicle (
    vin, manufacturer_name, description, horse_power,
    model_name, model_year, purchase_price, fuel_type
) VALUES (
    :vin, :manufacturer_name, :description, :horse_power,
    :model_name, :model_year, :purchase_price, :fuel_type
)
"""

UPDATE = """
UPDATE vehicle SET
    manufacturer_name = :manufacturer_name,
    description       = :description,
    horse_power       = :horse_power,
    model_name        = :model_name,
    model_year        = :model_year,
    purchase_price    = :purchase_price,
    fuel_type         = :fuel_type
WHERE vin = :vin
"""


def connect(path):
    """Open a connection whose rows can be read like dictionaries."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def create_table(conn):
    conn.execute(SCHEMA)
    conn.commit()


def list_vehicles(conn):
    rows = conn.execute("SELECT * FROM vehicle ORDER BY id").fetchall()
    return [dict(row) for row in rows]


def get_vehicle(conn, vin):
    """Return the vehicle with this VIN as a dict, or None if there isn't one."""
    row = conn.execute("SELECT * FROM vehicle WHERE vin = ?", (vin,)).fetchone()
    return dict(row) if row else None


def insert_vehicle(conn, vehicle):
    """Insert a new row and return it, including its new id.

    Raises sqlite3.IntegrityError if the VIN already exists.
    """
    conn.execute(INSERT, vehicle)
    conn.commit()
    return get_vehicle(conn, vehicle["vin"])


def update_vehicle(conn, vin, vehicle):
    """Overwrite every field of an existing vehicle except its VIN and id."""
    conn.execute(UPDATE, vehicle | {"vin": vin})
    conn.commit()
    return get_vehicle(conn, vin)


def delete_vehicle(conn, vin):
    conn.execute("DELETE FROM vehicle WHERE vin = ?", (vin,))
    conn.commit()
