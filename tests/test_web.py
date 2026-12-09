"""Tests for the web pages: logins, roles, 404s and the attic journey end to end.

Skipped if Flask isn't installed. Run from the top folder:
    Windows:  python -m unittest -v
"""
import io
import os
import tempfile
import unittest

import db
from tests.support import GOOD_ATTIC, DatabaseTestCase

try:
    import flask  # noqa: F401
    from werkzeug.security import generate_password_hash  # comes with Flask
    HAVE_FLASK = True
except ImportError:
    HAVE_FLASK = False

PASSWORD = "test-only-password"  # nosec B105 - throwaway password for a temporary test database
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64  # enough to look like a PNG file


@unittest.skipUnless(HAVE_FLASK, "Flask is not installed, so the web tests are skipped")
class WebTestCase(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        hashed = generate_password_hash(PASSWORD)
        with db.get_connection(self.db_path) as conn:
            conn.execute("UPDATE app_user SET password_hash = ?", (hashed,))
        conn.close()
        self.old_path = db.DB_PATH
        db.DB_PATH = self.db_path
        import app as web
        self.web = web
        self.photos = tempfile.TemporaryDirectory()
        web.app.config.update(TESTING=True, PHOTO_FOLDER=self.photos.name)
        self.client = web.app.test_client()

    def tearDown(self):
        db.DB_PATH = self.old_path
        self.photos.cleanup()
        super().tearDown()

    def login(self, email):
        return self.client.post("/login", data={"email": email, "password": PASSWORD})

    def as_surveyor(self):
        self.login("surveyor1@example.ie")

    def as_pm(self):
        self.client.post("/logout")
        self.login("pm1@example.ie")


class TestLogin(WebTestCase):
    def test_pages_need_login(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_wrong_password_refused(self):
        response = self.client.post("/login", data={"email": "pm1@example.ie", "password": "nope"})
        self.assertIn(b"don&#39;t match", response.data)

    def test_login_works(self):
        self.assertEqual(self.login("pm1@example.ie").status_code, 302)
        self.assertIn(b"HC-0001", self.client.get("/").data)

    def test_login_never_redirects_to_another_site(self):
        response = self.client.post("/login?next=//evil.example", data={
            "email": "pm1@example.ie", "password": PASSWORD})
        self.assertEqual(response.headers["Location"], "/")

    def test_passwords_are_stored_hashed(self):
        self.assertNotEqual(db.get_user(self.pm, db_path=self.db_path)["password_hash"], PASSWORD)


class TestRoles(WebTestCase):
    def test_surveyor_cannot_add_property(self):
        self.as_surveyor()
        self.assertEqual(self.client.get("/properties/new").status_code, 403)

    def test_surveyor_cannot_move_stage(self):
        self.as_surveyor()
        response = self.client.post("/properties/HC-0001/stage", data={"stage": "Works Completed"})
        self.assertEqual(response.status_code, 403)

    def test_pm_cannot_start_checklist(self):
        self.as_pm()
        self.assertEqual(self.client.post("/properties/HC-0001/checklists").status_code, 403)

    def test_pm_adds_property_and_bad_eircode_stays_on_form(self):
        self.as_pm()
        bad = self.client.post("/properties/new", data={
            "property_reference": "HC-0009", "homeowner_name": "A Person",
            "address": "1 Road", "eircode": "12345"})
        self.assertEqual(bad.status_code, 400, "a rejected form is 400 (Week 3 review, finding 11)")
        self.assertIn(b"Eircode", bad.data)
        good = self.client.post("/properties/new", data={
            "property_reference": "hc-0009", "homeowner_name": "A Person",
            "address": "1 Road", "eircode": "d02 xy45"})
        self.assertEqual(good.status_code, 302)
        self.assertEqual(db.get_property("HC-0009")["eircode"], "D02XY45")


class TestNotFound(WebTestCase):
    def test_missing_records_are_404(self):
        self.as_surveyor()
        for path in ("/checklists/999", "/attic/999/edit", "/photos/999"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)


class TestAtticJourney(WebTestCase):
    def test_start_fill_submit_return_resubmit_approve(self):
        self.as_surveyor()
        response = self.client.post("/properties/HC-0001/checklists")
        checklist = int(response.headers["Location"].rsplit("/", 1)[1])
        measures = {m["measure"]: m["checklist_measure_id"] for m in db.list_measures(checklist)}
        attic = measures["Attic Insulation"]
        for name, mid in measures.items():
            value = "Applicable" if name == "Attic Insulation" else "Not Applicable"
            self.client.post(f"/measures/{mid}/applicability", data={"applicability": value})

        # Bad measurement stays on the form with a message, not a crash.
        bad = self.client.post(f"/measures/{attic}/attic/new", data={
            "area_name": "Main attic", "attic_insulation_m2": "-5", "existing_attic_depth_mm": "100",
            "roof_vents_required": "1", "soffit_vents_required": "0",
            "tiles_to_be_lifted": "0", "attic_hatch_to_be_cut": "1"})
        self.assertEqual(bad.status_code, 400, "a rejected form is 400 (Week 3 review, finding 11)")
        self.assertEqual(db.list_attic_areas(attic), [])

        self.client.post(f"/measures/{attic}/attic/new", data={
            "area_name": "Main attic", "attic_insulation_m2": "48.5", "existing_attic_depth_mm": "100",
            "roof_vents_required": "1", "soffit_vents_required": "0",
            "tiles_to_be_lifted": "0", "attic_hatch_to_be_cut": "1"})
        self.assertEqual(len(db.list_attic_areas(attic)), 1)

        # Submit is refused without a photo.
        self.client.post(f"/checklists/{checklist}/submit")
        self.assertEqual(db.get_checklist(checklist)["status"], "Draft")

        self.client.post(f"/measures/{attic}/photos", data={
            "photo": (io.BytesIO(PNG), "attic.png"), "photo_caption": "Existing insulation"},
            content_type="multipart/form-data")
        photos = db.list_photographs(attic)
        self.assertEqual(len(photos), 1)
        self.assertTrue(os.path.exists(os.path.join(self.photos.name, photos[0]["file_location"])))
        with self.client.get(f"/photos/{photos[0]['photograph_id']}") as shown:
            self.assertEqual(shown.status_code, 200)

        self.client.post(f"/checklists/{checklist}/submit")
        self.assertEqual(db.get_checklist(checklist)["status"], "Submitted")

        self.as_pm()
        self.assertIn(b"Waiting for your review", self.client.get("/").data)
        self.client.post(f"/checklists/{checklist}/review", data={"decision": "return", "review_comments": ""})
        self.assertEqual(db.get_checklist(checklist)["status"], "Submitted", "return needs a comment")
        self.client.post(f"/checklists/{checklist}/review",
                         data={"decision": "return", "review_comments": "Add a photo of the hatch"})
        self.assertEqual(db.get_checklist(checklist)["status"], "Returned")

        self.client.post("/logout")
        self.as_surveyor()
        self.client.post(f"/checklists/{checklist}/submit")
        self.as_pm()
        self.client.post(f"/checklists/{checklist}/review", data={"decision": "approve"})
        self.assertEqual(db.get_checklist(checklist)["status"], "Approved")

    def test_non_photo_upload_refused(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        self.client.post(f"/measures/{attic}/photos", data={"photo": (io.BytesIO(b"x"), "notes.exe")},
                         content_type="multipart/form-data")
        self.assertEqual(db.list_photographs(attic), [])

    def test_delete_photo_removes_record_and_file(self):
        # Week 6 review: a wrong photo couldn't be removed.
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        self.client.post(f"/measures/{attic}/photos", data={"photo": (io.BytesIO(PNG), "wrong.png")},
                         content_type="multipart/form-data")
        photo = db.list_photographs(attic)[0]
        path = os.path.join(self.photos.name, photo["file_location"])
        self.assertTrue(os.path.exists(path))
        self.assertIn(b"Delete photo", self.client.get(f"/checklists/{checklist}").data)

        response = self.client.post(f"/photos/{photo['photograph_id']}/delete")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(db.list_photographs(attic), [])
        self.assertFalse(os.path.exists(path), "the image file is removed too")
        self.assertEqual(self.client.post("/photos/999/delete").status_code, 404)

    def test_project_manager_cannot_delete_photo(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        self.client.post(f"/measures/{attic}/photos", data={"photo": (io.BytesIO(PNG), "a.png")},
                         content_type="multipart/form-data")
        photo = db.list_photographs(attic)[0]
        self.as_pm()
        self.assertEqual(self.client.post(f"/photos/{photo['photograph_id']}/delete").status_code, 403)
        self.assertEqual(len(db.list_photographs(attic)), 1)


    def test_rejected_edit_is_400_and_keeps_old_values(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        area = db.add_attic_area(self.surveyor, attic, **GOOD_ATTIC)
        response = self.client.post(f"/attic/{area}/edit", data={
            "area_name": "Main attic", "attic_insulation_m2": "abc", "existing_attic_depth_mm": "100",
            "roof_vents_required": "1", "soffit_vents_required": "0",
            "tiles_to_be_lifted": "0", "attic_hatch_to_be_cut": "1"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(db.get_attic_area(area)["attic_insulation_m2"], 48.5)

if __name__ == "__main__":
    unittest.main()
