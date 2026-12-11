"""Shared set-up for the tests: a brand-new temporary database for every test.

The database is built from the files in schema/, in number order, so the tests
never touch the real app.db. All people and places here are invented.
"""
import glob
import os
import re
import sqlite3
import tempfile
import unittest

import db

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_DIR = os.path.join(HERE, "..", "schema")


def schema_files():
    return sorted(glob.glob(os.path.join(SCHEMA_DIR, "*.sql")),
                  key=lambda p: int(re.match(r"(\d+)", os.path.basename(p)).group(1)))


def apply_schema(db_path):
    conn = sqlite3.connect(db_path)
    for path in schema_files():
        with open(path, encoding="utf-8") as handle:
            conn.executescript(handle.read())
    conn.close()


GOOD_ATTIC = {
    "area_name": "Main attic",
    "attic_insulation_m2": 48,
    "existing_attic_depth_mm": 100,
    "roof_vents_required": 1,
    "soffit_vents_required": 0,
    "tiles_to_be_lifted": 0,
    "attic_hatch_to_be_cut": 1,
}

# Phase 2: one cavity wall area. Yes/No answers are 1/0, like the attic.
GOOD_CAVITY = {
    "area_name": "Front elevation",
    "cavity_insulation_m2": 35,
    "cavity_depth_mm": 50,
    "cavity_core_vents_required": 1,
    "cavity_vent_covers_required": 0,
    "cavity_mechanical_fans_required": 0,
}

# Phase 3: one external wall area. Core vents is 1/0 like the attic and cavity.
GOOD_EWI = {
    "area_name": "Front elevation",
    "external_insulation_m2": 60,
    "existing_external_wall_finish": "Pebbledash",
    "external_core_vents_required": 1,
}

# Phase 3: one internal wall area. Yes/No answers are 1/0, like the cavity.
GOOD_INTERNAL = {
    "area_name": "Back bedroom",
    "internal_insulation_m2": 20,
    "internal_core_vents_required": 1,
    "internal_vent_covers_required": 0,
    "internal_mechanical_fans_required": 1,
}


class DatabaseTestCase(unittest.TestCase):
    """Gives every test one surveyor, one project manager and one property at Pre Works."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "test.db")
        apply_schema(self.db_path)
        self.surveyor = db.add_user("Aoife Test", "surveyor1@example.ie", "hash-1",
                                    db.SURVEYOR, staff_id="ST-204", db_path=self.db_path)
        self.pm = db.add_user("Ciaran Example", "pm1@example.ie", "hash-2",
                              db.PROJECT_MANAGER, db_path=self.db_path)
        self.ref = db.add_property(self.pm, "HC-0001", "Mary Testperson",
                                   "12 Sample Street, Athlone", "n37 ab12", db_path=self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def raw(self):
        """A connection with foreign keys ON, for inserting rows directly."""
        return db.get_connection(self.db_path)

    def start(self):
        return db.start_checklist(self.surveyor, self.ref, db_path=self.db_path)

    def measure_id(self, checklist_id, measure="Attic Insulation"):
        return db.get_measure(checklist_id, measure, db_path=self.db_path)["checklist_measure_id"]

    def make_attic_applicable(self, checklist_id):
        attic = self.measure_id(checklist_id)
        db.set_applicability(self.surveyor, attic, "Applicable", db_path=self.db_path)
        return attic

    def make_cavity_applicable(self, checklist_id):
        cavity = self.measure_id(checklist_id, "Cavity Wall Insulation")
        db.set_applicability(self.surveyor, cavity, "Applicable", db_path=self.db_path)
        return cavity

    def make_ewi_applicable(self, checklist_id):
        ewi = self.measure_id(checklist_id, "External Wall Insulation")
        db.set_applicability(self.surveyor, ewi, "Applicable", db_path=self.db_path)
        return ewi

    def make_internal_applicable(self, checklist_id):
        internal = self.measure_id(checklist_id, "Internal Wall Insulation")
        db.set_applicability(self.surveyor, internal, "Applicable", db_path=self.db_path)
        return internal

    def ready_to_submit(self):
        """A checklist with attic Applicable (one area, one photo) and the rest Not Applicable."""
        checklist = self.start()
        for measure in db.list_measures(checklist, db_path=self.db_path):
            value = "Applicable" if measure["measure"] == "Attic Insulation" else "Not Applicable"
            db.set_applicability(self.surveyor, measure["checklist_measure_id"], value,
                                 db_path=self.db_path)
        attic = self.measure_id(checklist)
        db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **GOOD_ATTIC)
        db.add_photograph(self.surveyor, attic, "photos/HC-0001/1/attic-1.jpg",
                          area_label="Main attic", db_path=self.db_path)
        return checklist
