"""Prove-it tests for the DATABASE rules in schema/001_initial.sql.

Each test tries to put BAD data in and checks the database REJECTS it.
Rows are inserted directly with SQL so the test hits the database rule,
not a check in db.py.

Run from the top folder of the project:
    Windows:  python -m unittest -v
    Mac:      python3 -m unittest -v
"""
import sqlite3
import unittest

import db
from tests.support import GOOD_ATTIC, GOOD_CAVITY, GOOD_EWI, GOOD_INTERNAL, DatabaseTestCase


class TestUniqueRules(DatabaseTestCase):
    def test_duplicate_email_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError) as caught:
            db.add_user("Someone Else", "surveyor1@example.ie", "h", db.SURVEYOR, db_path=self.db_path)
        self.assertIn("UNIQUE", str(caught.exception))

    def test_duplicate_staff_id_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.add_user("Other", "other@example.ie", "h", db.SURVEYOR, staff_id="ST-204",
                        db_path=self.db_path)

    def test_missing_staff_id_allowed_more_than_once(self):
        db.add_user("Pat One", "p1@example.ie", "h", db.SURVEYOR, db_path=self.db_path)
        db.add_user("Pat Two", "p2@example.ie", "h", db.SURVEYOR, db_path=self.db_path)

    def test_duplicate_property_reference_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO scheme_property (property_reference, homeowner_name, address, eircode) "
                         "VALUES ('HC-0001', 'Another Person', '1 Test Road', 'D02XY45')")

    def test_second_pre_works_checklist_rejected(self):
        self.start()
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute("INSERT INTO house_checklist (property_reference, surveyor_id, inspection_type) "
                         "VALUES (?, ?, 'Pre Works')", (self.ref, self.surveyor))
        self.assertIn("UNIQUE", str(caught.exception))

    def test_same_measure_twice_on_one_checklist_rejected(self):
        checklist = self.start()
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO checklist_measure (checklist_id, measure) "
                         "VALUES (?, 'Attic Insulation')", (checklist,))

    def test_same_photo_file_twice_rejected(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        db.add_photograph(self.surveyor, attic, "photos/a.jpg", photo_caption="Test photo", db_path=self.db_path)
        with self.assertRaises(sqlite3.IntegrityError):
            db.add_photograph(self.surveyor, attic, "photos/a.jpg", photo_caption="Test photo", db_path=self.db_path)


class TestCheckRules(DatabaseTestCase):
    def assert_check_fails(self, sql, params=()):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute(sql, params)
        self.assertIn("CHECK", str(caught.exception))

    def test_unknown_role_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.add_user("X", "x@example.ie", "h", "Admin", db_path=self.db_path)

    def test_bad_eircode_layout_rejected(self):
        for bad in ("N37 AB12", "n37ab12", "37NAB12", "N37AB1", "N37AB123"):
            with self.subTest(eircode=bad):
                self.assert_check_fails(
                    "INSERT INTO scheme_property (property_reference, homeowner_name, address, eircode) "
                    "VALUES ('HC-0099', 'A Person', '1 Road', ?)", (bad,))

    def test_d6w_eircode_accepted(self):
        with closing_conn(self) as conn:
            conn.execute("INSERT INTO scheme_property (property_reference, homeowner_name, address, eircode) "
                         "VALUES ('HC-0002', 'A Person', '1 Road', 'D6WXY12')")

    def test_unknown_stage_rejected(self):
        self.assert_check_fails("UPDATE scheme_property SET current_stage = 'Finished'")

    def test_unknown_status_rejected(self):
        checklist = self.start()
        self.assert_check_fails("UPDATE house_checklist SET status = 'Done' WHERE checklist_id = ?",
                                (checklist,))

    def test_unknown_inspection_type_rejected(self):
        self.assert_check_fails(
            "INSERT INTO house_checklist (property_reference, surveyor_id, inspection_type) "
            "VALUES (?, ?, 'Mid Works')", (self.ref, self.surveyor))

    def test_survey_date_must_be_yyyy_mm_dd(self):
        self.assert_check_fails(
            "INSERT INTO house_checklist (property_reference, surveyor_id, inspection_type, survey_date) "
            "VALUES (?, ?, 'Pre Works', '11/11/2026')", (self.ref, self.surveyor))

    def test_returned_without_comment_rejected(self):
        checklist = self.start()
        self.assert_check_fails(
            "UPDATE house_checklist SET status = 'Returned', reviewer_id = ?, review_comments = '  ' "
            "WHERE checklist_id = ?", (self.pm, checklist))

    def test_approved_without_reviewer_rejected(self):
        checklist = self.start()
        self.assert_check_fails("UPDATE house_checklist SET status = 'Approved' WHERE checklist_id = ?",
                                (checklist,))

    def test_unknown_measure_rejected(self):
        checklist = self.start()
        self.assert_check_fails("INSERT INTO checklist_measure (checklist_id, measure) VALUES (?, 'Solar PV')",
                                (checklist,))

    def test_unknown_applicability_rejected(self):
        checklist = self.start()
        self.assert_check_fails("UPDATE checklist_measure SET applicability = 'Maybe' WHERE checklist_id = ?",
                                (checklist,))

    def test_attic_measurements_must_be_sensible(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        bad_values = {
            "existing_attic_depth_mm": -10,
            "roof_vents_required": 2,
            "sloping_ceiling_insulation_m2": -1,
            "flat_roof_insulation_m2": -1,
            "attic_hatch_to_be_cut": 3,
        }
        for field, value in bad_values.items():
            with self.subTest(field=field):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_attic_area(self.surveyor, attic, db_path=self.db_path,
                                      **{**GOOD_ATTIC, field: value})
                self.assertIn("CHECK", str(caught.exception))

    def test_attic_numbers_are_whole_and_area_at_least_10(self):
        # Migration 005 (Week 6 re-score): whole m² and mm; attic area 10 m² or more.
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        bad_values = [
            ("attic_insulation_m2", 0), ("attic_insulation_m2", 9), ("attic_insulation_m2", 48.5),
            ("existing_attic_depth_mm", 12.5),
            ("sloping_ceiling_insulation_m2", 2.5), ("flat_roof_insulation_m2", 0.5),
        ]
        for field, value in bad_values:
            with self.subTest(field=field, value=value):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_attic_area(self.surveyor, attic, db_path=self.db_path,
                                      **{**GOOD_ATTIC, field: value})
                self.assertIn("whole number", str(caught.exception))
        area = db.add_attic_area(self.surveyor, attic, db_path=self.db_path,
                                 **{**GOOD_ATTIC, "attic_insulation_m2": 10,
                                    "existing_attic_depth_mm": 0,
                                    "sloping_ceiling_insulation_m2": 0, "flat_roof_insulation_m2": 0})
        with self.assertRaises(sqlite3.IntegrityError):
            db.update_attic_area(self.surveyor, area, db_path=self.db_path,
                                 **{**GOOD_ATTIC, "attic_insulation_m2": 9.5})

    def test_cavity_numbers_are_whole_area_more_than_0_depth_can_be_0(self):
        # Migration 006 (Seona, 10 Dec): whole m² more than 0; whole mm, 0 allowed.
        cavity = self.make_cavity_applicable(self.start())
        bad_values = [
            ("cavity_insulation_m2", 0), ("cavity_insulation_m2", -5), ("cavity_insulation_m2", 35.5),
            ("cavity_depth_mm", -1), ("cavity_depth_mm", 50.5),
        ]
        for field, value in bad_values:
            with self.subTest(field=field, value=value):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path,
                                    **{**GOOD_CAVITY, field: value})
                self.assertIn("whole number", str(caught.exception))
        area = db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path,
                               **{**GOOD_CAVITY, "cavity_insulation_m2": 1, "cavity_depth_mm": 0})
        self.assertEqual(db.get_cwi_area(area, db_path=self.db_path)["cavity_depth_mm"], 0)
        with self.assertRaises(sqlite3.IntegrityError):
            db.update_cwi_area(self.surveyor, area, db_path=self.db_path,
                               **{**GOOD_CAVITY, "cavity_insulation_m2": 0})

    def test_cavity_answers_are_yes_or_no(self):
        cavity = self.make_cavity_applicable(self.start())
        for field in ("cavity_core_vents_required", "cavity_vent_covers_required",
                      "cavity_mechanical_fans_required"):
            for value in (2, -1, "Yes", "N/A"):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(sqlite3.IntegrityError) as caught:
                        db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path,
                                        **{**GOOD_CAVITY, field: value})
                    self.assertIn("CHECK", str(caught.exception))
        for value in (0, 1):
            db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path,
                            **{**GOOD_CAVITY, "cavity_core_vents_required": value})

    def test_ewi_area_is_whole_number_more_than_0(self):
        # Migration 007 (Seona, 10 Dec): whole m², more than 0, like the cavity wall.
        ewi = self.make_ewi_applicable(self.start())
        for value in (0, -5, 60.5):
            with self.subTest(value=value):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                                    **{**GOOD_EWI, "external_insulation_m2": value})
                self.assertIn("Area of external wall must be a whole number", str(caught.exception))
        area = db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                               **{**GOOD_EWI, "external_insulation_m2": 1})
        with self.assertRaises(sqlite3.IntegrityError):
            db.update_ewi_area(self.surveyor, area, db_path=self.db_path,
                               **{**GOOD_EWI, "external_insulation_m2": 0})

    def test_ewi_finish_must_be_one_of_the_list(self):
        ewi = self.make_ewi_applicable(self.start())
        for value in ("Pebble dash", "pebbledash", "Timber", ""):
            with self.subTest(value=value):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                                    **{**GOOD_EWI, "existing_external_wall_finish": value})
                self.assertIn("CHECK", str(caught.exception))
        for value in db.EWI_FINISHES:
            db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                            **{**GOOD_EWI, "existing_external_wall_finish": value,
                               "other_external_wall_finish": "Timber cladding"})

    def test_other_finish_without_description_refused_by_database(self):
        # The database refuses it too, not only db.py (migration 007).
        ewi = self.make_ewi_applicable(self.start())
        for blank in (None, "", "  "):
            with self.subTest(blank=blank):
                with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
                    conn.execute(
                        "INSERT INTO ewi_area (checklist_measure_id, area_name, external_insulation_m2, "
                        "existing_external_wall_finish, other_external_wall_finish, "
                        "external_core_vents_required) VALUES (?, 'Front elevation', 60, 'Other', ?, 1)",
                        (ewi, blank))
                self.assertIn("Describe the wall finish when you pick Other", str(caught.exception))

    def test_ewi_core_vents_is_yes_or_no(self):
        ewi = self.make_ewi_applicable(self.start())
        for value in (2, -1, "Yes", "N/A"):
            with self.subTest(value=value):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                                    **{**GOOD_EWI, "external_core_vents_required": value})
                self.assertIn("CHECK", str(caught.exception))
        for value in (0, 1):
            db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                            **{**GOOD_EWI, "external_core_vents_required": value})

    def test_internal_area_is_whole_number_more_than_0(self):
        # Migration 008 (Seona, 11 Dec): whole m², more than 0, like the cavity and external wall.
        internal = self.make_internal_applicable(self.start())
        for value in (0, -5, 20.5):
            with self.subTest(value=value):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_internal_area(self.surveyor, internal, db_path=self.db_path,
                                         **{**GOOD_INTERNAL, "internal_insulation_m2": value})
                self.assertIn("Area of internal wall must be a whole number", str(caught.exception))
        area = db.add_internal_area(self.surveyor, internal, db_path=self.db_path,
                                    **{**GOOD_INTERNAL, "internal_insulation_m2": 1})
        with self.assertRaises(sqlite3.IntegrityError):
            db.update_internal_area(self.surveyor, area, db_path=self.db_path,
                                    **{**GOOD_INTERNAL, "internal_insulation_m2": 0})

    def test_internal_yes_no_answers_are_1_or_0(self):
        internal = self.make_internal_applicable(self.start())
        for field in ("internal_core_vents_required", "internal_vent_covers_required",
                      "internal_mechanical_fans_required"):
            for value in (2, -1, "Yes", "N/A"):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(sqlite3.IntegrityError) as caught:
                        db.add_internal_area(self.surveyor, internal, db_path=self.db_path,
                                             **{**GOOD_INTERNAL, field: value})
                    self.assertIn("CHECK", str(caught.exception))
            for value in (0, 1):
                db.add_internal_area(self.surveyor, internal, db_path=self.db_path,
                                     **{**GOOD_INTERNAL, field: value})

    def test_archived_flag_only_zero_or_one(self):
        self.assert_check_fails("UPDATE scheme_property SET is_archived = 2")


class TestNotNullRules(DatabaseTestCase):
    def test_missing_user_name_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError) as caught:
            db.add_user(None, "noname@example.ie", "h", db.SURVEYOR, db_path=self.db_path)
        self.assertIn("NOT NULL", str(caught.exception))

    def test_missing_password_hash_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.add_user("No Hash", "nohash@example.ie", None, db.SURVEYOR, db_path=self.db_path)

    def test_missing_homeowner_name_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError) as caught:
            db.add_property(self.pm, "HC-0003", None, "1 Road", "N37AB12", db_path=self.db_path)
        self.assertIn("NOT NULL", str(caught.exception))

    def test_missing_property_reference_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO scheme_property (property_reference, homeowner_name, address, eircode) "
                         "VALUES (NULL, 'A Person', '1 Road', 'N37AB12')")

    def test_missing_attic_required_field_rejected(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        for field in ("area_name", "attic_insulation_m2", "existing_attic_depth_mm",
                      "roof_vents_required", "soffit_vents_required", "tiles_to_be_lifted",
                      "attic_hatch_to_be_cut"):
            with self.subTest(field=field):
                values = {k: v for k, v in GOOD_ATTIC.items() if k != field}
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **values)
                self.assertIn("NOT NULL", str(caught.exception))

    def test_missing_cavity_required_field_rejected(self):
        cavity = self.make_cavity_applicable(self.start())
        for field in ("area_name", "cavity_insulation_m2", "cavity_depth_mm",
                      "cavity_core_vents_required", "cavity_vent_covers_required",
                      "cavity_mechanical_fans_required"):
            with self.subTest(field=field):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path,
                                    **{**GOOD_CAVITY, field: None})
                self.assertIn("NOT NULL", str(caught.exception))
        # Notes are optional.
        db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_CAVITY)

    def test_missing_ewi_required_field_rejected(self):
        ewi = self.make_ewi_applicable(self.start())
        for field in ("area_name", "external_insulation_m2", "existing_external_wall_finish",
                      "external_core_vents_required"):
            with self.subTest(field=field):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                                    **{**GOOD_EWI, field: None})
                self.assertIn("NOT NULL", str(caught.exception))
        # Notes and the Other description (when the finish isn't Other) are optional.
        db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path, **GOOD_EWI)

    def test_missing_internal_required_field_rejected(self):
        internal = self.make_internal_applicable(self.start())
        for field in ("area_name", "internal_insulation_m2", "internal_core_vents_required",
                      "internal_vent_covers_required", "internal_mechanical_fans_required"):
            with self.subTest(field=field):
                with self.assertRaises(sqlite3.IntegrityError) as caught:
                    db.add_internal_area(self.surveyor, internal, db_path=self.db_path,
                                         **{**GOOD_INTERNAL, field: None})
                self.assertIn("NOT NULL", str(caught.exception))
        # Notes are optional.
        db.add_internal_area(self.surveyor, internal, db_path=self.db_path, **GOOD_INTERNAL)

    def test_optional_attic_fields_can_be_left_empty(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        area = db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **GOOD_ATTIC)
        row = db.get_attic_area(area, db_path=self.db_path)
        self.assertIsNone(row["sloping_ceiling_insulation_m2"])
        self.assertIsNone(row["flat_roof_insulation_m2"])


class TestForeignKeys(DatabaseTestCase):
    def test_checklist_for_missing_property_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute("INSERT INTO house_checklist (property_reference, surveyor_id, inspection_type) "
                         "VALUES ('HC-9999', ?, 'Pre Works')", (self.surveyor,))
        self.assertIn("FOREIGN KEY", str(caught.exception))

    def test_checklist_for_missing_surveyor_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO house_checklist (property_reference, surveyor_id, inspection_type) "
                         "VALUES (?, 999, 'Pre Works')", (self.ref,))

    def test_measure_for_missing_checklist_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO checklist_measure (checklist_id, measure) VALUES (999, 'Attic Insulation')")

    def test_attic_area_for_missing_measure_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO attic_insulation_area (checklist_measure_id, area_name, attic_insulation_m2, "
                         "existing_attic_depth_mm, roof_vents_required, soffit_vents_required, "
                         "tiles_to_be_lifted, attic_hatch_to_be_cut) VALUES (999, 'X', 10, 0, 0, 0, 0, 0)")

    def test_cavity_area_for_missing_measure_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute(
                "INSERT INTO cwi_area (checklist_measure_id, area_name, cavity_insulation_m2, "
                "cavity_depth_mm, cavity_core_vents_required, cavity_vent_covers_required, "
                "cavity_mechanical_fans_required) VALUES (999, 'Front elevation', 35, 50, 1, 0, 0)")
        self.assertIn("FOREIGN KEY", str(caught.exception))

    def test_ewi_area_for_missing_measure_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute(
                "INSERT INTO ewi_area (checklist_measure_id, area_name, external_insulation_m2, "
                "existing_external_wall_finish, external_core_vents_required) "
                "VALUES (999, 'Front elevation', 60, 'Render', 1)")
        self.assertIn("FOREIGN KEY", str(caught.exception))

    def test_internal_area_for_missing_measure_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute(
                "INSERT INTO internal_area (checklist_measure_id, area_name, internal_insulation_m2, "
                "internal_core_vents_required, internal_vent_covers_required, "
                "internal_mechanical_fans_required) VALUES (999, 'Back bedroom', 20, 1, 0, 1)")
        self.assertIn("FOREIGN KEY", str(caught.exception))

    def test_photo_for_missing_measure_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO photograph (checklist_measure_id, file_location) VALUES (999, 'x.jpg')")

    def test_orphan_gets_in_when_pragma_is_missing(self):
        """Documents the trap: a plain connection does NOT enforce foreign keys."""
        conn = sqlite3.connect(self.db_path)  # no PRAGMA foreign_keys = ON
        conn.execute("INSERT INTO photograph (checklist_measure_id, file_location) VALUES (999, 'x.jpg')")
        conn.commit()
        orphans = conn.execute("PRAGMA foreign_key_check").fetchall()
        conn.close()
        self.assertEqual(len(orphans), 1)


class TestDeleteRuleRestrict(DatabaseTestCase):
    def test_property_with_checklist_cannot_be_deleted(self):
        checklist = self.start()
        with self.assertRaises(db.InUseError):
            db.delete_property(self.pm, self.ref, db_path=self.db_path)
        self.assertIsNotNone(db.get_property(self.ref, db_path=self.db_path))
        self.assertIsNotNone(db.get_checklist(checklist, db_path=self.db_path))

    def test_property_without_checklists_can_be_deleted(self):
        db.add_property(self.pm, "HC-0002", "A Person", "1 Road", "D02XY45", db_path=self.db_path)
        self.assertTrue(db.delete_property(self.pm, "HC-0002", db_path=self.db_path))

    def test_surveyor_with_checklist_cannot_be_deleted(self):
        self.start()
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM app_user WHERE user_id = ?", (self.surveyor,))

    def test_checklist_with_measures_cannot_be_deleted(self):
        checklist = self.start()
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM house_checklist WHERE checklist_id = ?", (checklist,))

    def test_measure_with_photo_cannot_be_deleted(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        db.add_photograph(self.surveyor, attic, "photos/a.jpg", photo_caption="Test photo", db_path=self.db_path)
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM checklist_measure WHERE checklist_measure_id = ?", (attic,))

    def test_archiving_keeps_history(self):
        checklist = self.start()
        self.assertTrue(db.archive_property(self.pm, self.ref, db_path=self.db_path))
        self.assertEqual(db.list_properties(db_path=self.db_path), [])
        self.assertIsNotNone(db.get_checklist(checklist, db_path=self.db_path))


class TestNotFound(DatabaseTestCase):
    def test_missing_rows_return_none(self):
        self.assertIsNone(db.get_user(999, db_path=self.db_path))
        self.assertIsNone(db.get_property("HC-9999", db_path=self.db_path))
        self.assertIsNone(db.get_checklist(999, db_path=self.db_path))
        self.assertIsNone(db.get_attic_area(999, db_path=self.db_path))

    def test_changing_missing_rows_reports_false(self):
        self.assertFalse(db.set_property_stage(self.pm, "HC-9999", "Works Completed", db_path=self.db_path))
        self.assertFalse(db.submit_checklist(self.surveyor, 999, db_path=self.db_path))
        self.assertFalse(db.approve_checklist(self.pm, 999, db_path=self.db_path))
        self.assertFalse(db.delete_attic_area(self.surveyor, 999, db_path=self.db_path))
        self.assertIsNone(db.get_cwi_area(999, db_path=self.db_path))
        self.assertFalse(db.update_cwi_area(self.surveyor, 999, db_path=self.db_path, **GOOD_CAVITY))
        self.assertFalse(db.delete_cwi_area(self.surveyor, 999, db_path=self.db_path))
        self.assertIsNone(db.get_ewi_area(999, db_path=self.db_path))
        self.assertFalse(db.update_ewi_area(self.surveyor, 999, db_path=self.db_path, **GOOD_EWI))
        self.assertFalse(db.delete_ewi_area(self.surveyor, 999, db_path=self.db_path))
        self.assertIsNone(db.get_internal_area(999, db_path=self.db_path))
        self.assertFalse(db.update_internal_area(self.surveyor, 999, db_path=self.db_path,
                                                 **GOOD_INTERNAL))
        self.assertFalse(db.delete_internal_area(self.surveyor, 999, db_path=self.db_path))


# One fixed UPDATE per limited column (schema/004_length_limits.sql).
# Written out in full so no SQL is glued together in code.
UPDATE_SQL = {
    "property_reference": "UPDATE scheme_property SET property_reference = ?",
    "homeowner_name": "UPDATE scheme_property SET homeowner_name = ?",
    "address": "UPDATE scheme_property SET address = ?",
    "project_manager": "UPDATE scheme_property SET project_manager = ?",
    "review_comments": "UPDATE house_checklist SET review_comments = ?",
    "area_name": "UPDATE attic_insulation_area SET area_name = ?",
    "attic_notes": "UPDATE attic_insulation_area SET attic_notes = ?",
    "cavity_notes": "UPDATE cwi_area SET cavity_notes = ?",
    "other_external_wall_finish": "UPDATE ewi_area SET other_external_wall_finish = ?",
    "external_insulation_notes": "UPDATE ewi_area SET external_insulation_notes = ?",
    "internal_insulation_notes": "UPDATE internal_area SET internal_insulation_notes = ?",
    "area_label": "UPDATE photograph SET area_label = ?",
    "photo_caption": "UPDATE photograph SET photo_caption = ?",
}


class TestLengthLimitsInDatabase(DatabaseTestCase):
    """schema/004_length_limits.sql: the database refuses text that is too long,
    even when the value goes in directly with SQL and never passes through db.py."""

    def setUp(self):
        super().setUp()
        # One row in every table that has a limit, so UPDATE has something to change
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **GOOD_ATTIC)
        db.add_photograph(self.surveyor, attic, "photos/HC-0001/1/attic-1.jpg", photo_caption="Test photo", db_path=self.db_path)
        cavity = self.make_cavity_applicable(checklist)
        db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_CAVITY)
        ewi = self.make_ewi_applicable(checklist)
        db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                        **{**GOOD_EWI, "existing_external_wall_finish": "Other",
                           "other_external_wall_finish": "Timber cladding"})
        internal = self.make_internal_applicable(checklist)
        db.add_internal_area(self.surveyor, internal, db_path=self.db_path, **GOOD_INTERNAL)

    def test_internal_area_name_limit_in_database(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute("UPDATE internal_area SET area_name = ?", ("x" * 101,))
        self.assertIn("Area name must be 100 characters or fewer", str(caught.exception))

    def test_ewi_area_name_limit_in_database(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute("UPDATE ewi_area SET area_name = ?", ("x" * 101,))
        self.assertIn("Area name must be 100 characters or fewer", str(caught.exception))

    def test_cavity_area_name_limit_in_database(self):
        # area_name is in UPDATE_SQL once (attic), so the cavity table gets its own check.
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute("UPDATE cwi_area SET area_name = ?", ("x" * 101,))
        self.assertIn("Area name must be 100 characters or fewer", str(caught.exception))

    def test_every_limit_in_db_py_is_also_in_the_database(self):
        self.assertEqual(set(UPDATE_SQL), set(db.MAX_LENGTH))

    def test_too_long_update_rejected(self):
        for column, limit in db.MAX_LENGTH.items():
            with self.subTest(column=column):
                with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
                    conn.execute(UPDATE_SQL[column], ("x" * (limit + 1),))
                self.assertIn(f"must be {limit} characters or fewer", str(caught.exception))

    def test_exactly_at_the_limit_accepted(self):
        for column, limit in db.MAX_LENGTH.items():
            if column == "property_reference":
                continue  # changing the key of a property with a checklist is blocked by RESTRICT
            with self.subTest(column=column), closing_conn(self) as conn:
                conn.execute(UPDATE_SQL[column], ("x" * limit,))

    def test_too_long_insert_rejected(self):
        with closing_conn(self) as conn, self.assertRaises(sqlite3.IntegrityError) as caught:
            conn.execute("INSERT INTO scheme_property (property_reference, homeowner_name, address, eircode) "
                         "VALUES ('HC-0002', 'A Person', ?, 'D02XY45')", ("x" * 201,))
        self.assertIn("Address must be 200 characters or fewer", str(caught.exception))
        self.assertIsNone(db.get_property("HC-0002", db_path=self.db_path))


class TestPersistence(DatabaseTestCase):
    def test_data_survives_reopening_the_file(self):
        checklist = self.start()
        # Every db function opens and closes its own connection, so this read
        # comes from the file on disk, exactly like after an app restart.
        fresh = sqlite3.connect(self.db_path)
        row = fresh.execute("SELECT property_reference, inspection_type, status FROM house_checklist "
                            "WHERE checklist_id = ?", (checklist,)).fetchone()
        fresh.close()
        self.assertEqual(row, ("HC-0001", "Pre Works", "Draft"))


class closing_conn:
    """with closing_conn(test) as conn: ... gives a foreign-keys-ON connection that
    commits on success and is always closed."""

    def __init__(self, test):
        self.conn = test.raw()

    def __enter__(self):
        return self.conn

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.conn.commit()
        self.conn.close()
        return False


if __name__ == "__main__":
    unittest.main()
