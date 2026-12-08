"""Fill an empty database with INVENTED demo data: two users and four properties.

Run once, after the database is built:
    Windows:  python tools/migrate.py app.db
              python seed.py
    Mac:      use python3

The demo password is not stored in this file. Set SEED_PASSWORD first, or the
script asks for one. Both demo accounts get that password.

All names, addresses and Eircodes below are made up. The app is modelled on a
real retrofit inspection process but holds no real client data.
"""
import getpass
import os
import sqlite3

from werkzeug.security import generate_password_hash

import db

PROPERTIES = [
    # reference, invented homeowner, invented address, invented Eircode, stage
    ("HC-0001", "Mary Testperson", "12 Sample Street, Athlone", "N37 TS01", "Pre Works"),
    ("HC-0002", "Liam Example", "4 Demo Terrace, Mullingar", "N91 EX02", "Pre Works"),
    ("HC-0003", "Niamh Placeholder", "27 Fictional Road, Tullamore", "R35 FK03", "Works in Progress"),
    ("HC-0004", "Sean Madeup", "8 Invented Avenue, Longford", "N39 MU04", "Works Completed"),
]


def main():
    password = os.environ.get("SEED_PASSWORD") or getpass.getpass("Password for the demo accounts: ")
    if len(password) < 8:
        raise SystemExit("Use a password of at least 8 characters.")
    hashed = generate_password_hash(password)
    try:
        surveyor = db.add_user("Aoife Test", "surveyor1@example.ie", hashed, db.SURVEYOR, "ST-204")
        pm = db.add_user("Ciaran Example", "pm1@example.ie", hashed, db.PROJECT_MANAGER, "PM-101")
    except sqlite3.IntegrityError:
        raise SystemExit("The demo accounts already exist. This database has been seeded before.")
    for ref, name, address, eircode, stage in PROPERTIES:
        db.add_property(pm, ref, name, address, eircode, "Ciaran Example")
        if stage != "Pre Works":
            db.set_property_stage(pm, ref, stage)
    print(f"Seeded {db.DB_PATH}: surveyor1@example.ie (Surveyor, id {surveyor}), "
          f"pm1@example.ie (Project Manager, id {pm}), {len(PROPERTIES)} properties.")


if __name__ == "__main__":
    main()
