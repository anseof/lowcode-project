"""Tests for the web pages: logins, roles, 404s and the attic journey end to end.

Skipped if Flask isn't installed. Run from the top folder:
    Windows:  python -m unittest -v
"""
import io
import os
import re
import tempfile
import unittest
from html.parser import HTMLParser

import db
from tests.support import GOOD_ATTIC, GOOD_CAVITY, GOOD_EWI, GOOD_INTERNAL, DatabaseTestCase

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
            "area_name": "Main attic", "attic_insulation_m2": "48", "existing_attic_depth_mm": "100",
            "roof_vents_required": "1", "soffit_vents_required": "0",
            "tiles_to_be_lifted": "0", "attic_hatch_to_be_cut": "1"})
        self.assertEqual(len(db.list_attic_areas(attic)), 1)

        # Submit is refused without a photo.
        self.client.post(f"/checklists/{checklist}/submit")
        self.assertEqual(db.get_checklist(checklist)["status"], "Draft")

        self.client.post(f"/measures/{attic}/photos", data={
            "photo": (io.BytesIO(PNG), "attic.png"), "area_label": "Main attic",
            "photo_caption": "Existing insulation"},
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
        self.client.post(f"/measures/{attic}/photos", data={"photo": (io.BytesIO(PNG), "wrong.png"), "photo_caption": "Test photo"},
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
        self.client.post(f"/measures/{attic}/photos", data={"photo": (io.BytesIO(PNG), "a.png"), "photo_caption": "Test photo"},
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
        self.assertEqual(db.get_attic_area(area)["attic_insulation_m2"], 48)


class FieldsAndLabels(HTMLParser):
    """Collects form fields, the label each one has, and the page landmarks."""

    def __init__(self):
        super().__init__()
        self.fields, self.label_targets, self.tags, self.inside_label = [], set(), set(), 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.add(tag)
        if tag == "label":
            self.inside_label += 1
            if attrs.get("for"):
                self.label_targets.add(attrs["for"])
        if tag in ("input", "select", "textarea") and attrs.get("type") not in ("hidden", "submit"):
            self.fields.append((attrs.get("name"), attrs.get("id"), self.inside_label > 0))

    def handle_endtag(self, tag):
        if tag == "label":
            self.inside_label -= 1


class TestWeek6Redesign(WebTestCase):
    """The lines of the Week 6 UI specification that a test can check."""

    def mark(self, measure_id, value):
        return self.client.post(f"/measures/{measure_id}/applicability", data={"applicability": value})

    def test_marking_attic_applicable_opens_the_area_form(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.measure_id(checklist)
        response = self.mark(attic, "Applicable")
        self.assertTrue(response.headers["Location"].endswith(f"/measures/{attic}/attic/new"))
        form = self.client.get(response.headers["Location"]).data
        self.assertIn(b"Next: fill in the attic section", form)
        self.assertIn(b"HC-0001", form, "the form names the property")

        # With an area already added, it goes back to the checklist instead.
        db.add_attic_area(self.surveyor, attic, **GOOD_ATTIC)
        again = self.mark(attic, "Applicable")
        self.assertTrue(again.headers["Location"].endswith(
            f"/checklists/{checklist}?open={attic}#measure-{attic}"))

    def test_other_measures_say_the_next_step(self):
        # Every measure has an area form now (internal wall, 11 Dec), so the photo hint shows
        # when a measure that already has an area is marked Applicable again.
        self.as_surveyor()
        checklist = self.start()
        internal = self.measure_id(checklist, "Internal Wall Insulation")
        self.mark(internal, "Not Applicable")
        self.assertIn(b"Internal Wall Insulation marked Not Applicable",
                      self.client.get(f"/checklists/{checklist}").data)
        self.mark(internal, "Applicable")
        db.add_internal_area(self.surveyor, internal, **GOOD_INTERNAL)
        response = self.mark(internal, "Applicable")
        self.assertTrue(response.headers["Location"].endswith(
            f"/checklists/{checklist}?open={internal}#measure-{internal}"))
        self.assertIn(b"Next: add at least one photo", self.client.get(response.headers["Location"]).data)

    def test_photo_without_area_or_caption_refused_and_file_not_kept(self):
        self.as_surveyor()
        attic = self.make_attic_applicable(self.start())
        self.client.post(f"/measures/{attic}/photos", data={"photo": (io.BytesIO(PNG), "a.png")},
                         content_type="multipart/form-data")
        self.assertEqual(db.list_photographs(attic), [])
        left = [name for _, _, names in os.walk(self.photos.name) for name in names]
        self.assertEqual(left, [], "the refused photo's file isn't kept")

    def test_messages_do_not_rely_on_colour(self):
        self.as_surveyor()
        checklist = self.start()
        self.mark(self.measure_id(checklist, "Cavity Wall Insulation"), "Not Applicable")
        self.assertIn(b"Done:", self.client.get(f"/checklists/{checklist}").data)
        self.client.post(f"/checklists/{checklist}/submit")
        self.assertIn(b"Problem:", self.client.get(f"/checklists/{checklist}").data)

    def test_only_area_is_already_picked_for_photos(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        db.add_attic_area(self.surveyor, attic, **GOOD_ATTIC)
        self.assertIn(b"<option selected>Main attic</option>", self.client.get(f"/checklists/{checklist}").data)
        db.add_attic_area(self.surveyor, attic, **{**GOOD_ATTIC, "area_name": "Extension"})
        self.assertNotIn(b"<option selected>", self.client.get(f"/checklists/{checklist}").data,
                         "with two areas the surveyor chooses")

    def test_photo_form_folds_away_once_there_is_a_photo(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        page = self.client.get(f"/checklists/{checklist}").data
        self.assertIn(b'<details class="mt-4" open>', page)
        self.assertIn(b"Add a photo", page)
        db.add_photograph(self.surveyor, attic, "photos/a.jpg", photo_caption="Hatch")
        page = self.client.get(f"/checklists/{checklist}").data
        self.assertNotIn(b'<details class="mt-4" open>', page)
        self.assertIn(b"Add another photo", page)

    def test_submit_asks_first(self):
        self.as_surveyor()
        checklist = self.ready_to_submit()  # Phase 5: the confirm box only shows once nothing is left
        page = self.client.get(f"/checklists/{checklist}").data
        self.assertIn(b"Submit HC-0001 for review?", page)
        self.assertIn(b"Yes, submit", page)
        self.assertIn(f'action="/checklists/{checklist}/submit"'.encode(), page)

    def test_attic_numbers_must_be_whole(self):
        # Week 6 re-score: whole m² (attic area 10 or more) and whole mm.
        self.as_surveyor()
        attic = self.make_attic_applicable(self.start())
        form = {"area_name": "Main attic", "attic_insulation_m2": "48", "existing_attic_depth_mm": "100",
                "roof_vents_required": "1", "soffit_vents_required": "0",
                "tiles_to_be_lifted": "0", "attic_hatch_to_be_cut": "1"}
        for field, value, message in [
                ("attic_insulation_m2", "48.5", b"whole numbers"),
                ("attic_insulation_m2", "9", b"10 or more"),
                ("flat_roof_insulation_m2", "2.5", b"whole numbers")]:
            with self.subTest(field=field, value=value):
                response = self.client.post(f"/measures/{attic}/attic/new", data={**form, field: value})
                self.assertEqual(response.status_code, 400)
                self.assertIn(message, response.data)
        self.assertEqual(db.list_attic_areas(attic), [])
        page = self.client.get(f"/measures/{attic}/attic/new").data
        self.assertIn(b"Area of this section", page)
        self.assertIn(b"Only the attic named above", page)
        self.assertIn(b'placeholder="e.g. Main attic"', page)
        self.assertIn(b"Record each attic as its own section", page, "help line at the top")

    def test_status_is_shown_as_text(self):
        self.as_surveyor()
        checklist = self.start()
        self.assertIn(b">Draft<", self.client.get(f"/checklists/{checklist}").data)

    def pages(self):
        """Every page, filled enough that all its forms appear."""
        pages = {"login": self.client.get("/login").data}
        self.as_pm()
        pages["properties (PM)"] = self.client.get("/").data
        pages["add property"] = self.client.get("/properties/new").data
        self.client.post("/logout")
        self.as_surveyor()
        pages["properties (surveyor)"] = self.client.get("/").data
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        db.set_applicability(self.surveyor, self.measure_id(checklist, "Cavity Wall Insulation"),
                             "Applicable")
        area = db.add_attic_area(self.surveyor, attic, **GOOD_ATTIC)
        pages["checklist"] = self.client.get(f"/checklists/{checklist}").data
        pages["add attic area"] = self.client.get(f"/measures/{attic}/attic/new").data
        pages["edit attic area"] = self.client.get(f"/attic/{area}/edit").data
        cavity = self.measure_id(checklist, "Cavity Wall Insulation")
        wall = db.add_cwi_area(self.surveyor, cavity, **GOOD_CAVITY)
        pages["checklist with cavity area"] = self.client.get(f"/checklists/{checklist}").data
        pages["add cavity wall area"] = self.client.get(f"/measures/{cavity}/cavity/new").data
        pages["edit cavity wall area"] = self.client.get(f"/cavity/{wall}/edit").data
        ewi = self.measure_id(checklist, "External Wall Insulation")
        db.set_applicability(self.surveyor, ewi, "Applicable")
        external = db.add_ewi_area(self.surveyor, ewi, **GOOD_EWI)
        pages["checklist with external wall area"] = self.client.get(f"/checklists/{checklist}").data
        pages["add external wall area"] = self.client.get(f"/measures/{ewi}/ewi/new").data
        pages["edit external wall area"] = self.client.get(f"/ewi/{external}/edit").data
        return pages

    def test_every_field_has_a_label(self):
        for page, html in self.pages().items():
            found = FieldsAndLabels()
            found.feed(html.decode())
            for name, field_id, wrapped in found.fields:
                with self.subTest(page=page, field=name):
                    self.assertTrue(wrapped or field_id in found.label_targets,
                                    f"{name} on {page} has no label")

    def test_every_page_has_landmarks(self):
        for page, html in self.pages().items():
            found = FieldsAndLabels()
            found.feed(html.decode())
            for landmark in ("header", "main", "footer"):
                with self.subTest(page=page, landmark=landmark):
                    self.assertIn(landmark, found.tags)


class TestCavityJourney(WebTestCase):
    """Phase 2: the cavity wall section, through the web pages."""

    FORM = {"area_name": "Front elevation", "cavity_insulation_m2": "35", "cavity_depth_mm": "0",
            "cavity_core_vents_required": "1", "cavity_vent_covers_required": "0",
            "cavity_mechanical_fans_required": "0"}

    def test_marking_cavity_applicable_opens_the_cavity_form(self):
        self.as_surveyor()
        checklist = self.start()
        cavity = self.measure_id(checklist, "Cavity Wall Insulation")
        response = self.client.post(f"/measures/{cavity}/applicability",
                                    data={"applicability": "Applicable"})
        self.assertTrue(response.headers["Location"].endswith(f"/measures/{cavity}/cavity/new"))
        page = self.client.get(response.headers["Location"]).data
        self.assertIn(b"Next: fill in the cavity wall section", page)
        self.assertIn("Area of this section (m²)".encode(), page)
        self.assertIn(b"Only the wall named above", page)
        self.assertIn(b'placeholder="e.g. Front elevation"', page)
        self.assertIn(b"Mechanical fans required?", page)
        self.assertIn(b"Record each wall type as its own section", page, "help line at the top")

    def test_add_edit_and_remove_a_cavity_area(self):
        self.as_surveyor()
        checklist = self.start()
        cavity = self.make_cavity_applicable(checklist)
        response = self.client.post(f"/measures/{cavity}/cavity/new", data=self.FORM)
        self.assertEqual(response.status_code, 302)
        [area] = db.list_cwi_areas(cavity)
        self.assertEqual((area["cavity_insulation_m2"], area["cavity_depth_mm"],
                          area["cavity_core_vents_required"]), (35, 0, 1))
        page = self.client.get(f"/checklists/{checklist}").data
        self.assertIn(b"Front elevation", page)
        self.assertIn("35 m²".encode(), page)

        edit = self.client.get(f"/cavity/{area['cwi_area_id']}/edit").data
        self.assertIn(b'value="1" checked', edit, "the saved answer is ticked again")
        self.client.post(f"/cavity/{area['cwi_area_id']}/edit",
                         data={**self.FORM, "area_name": "Gable wall"})
        self.assertEqual(db.get_cwi_area(area["cwi_area_id"])["area_name"], "Gable wall")

        self.client.post(f"/cavity/{area['cwi_area_id']}/delete")
        self.assertEqual(db.list_cwi_areas(cavity), [])

    def test_cavity_numbers_must_be_whole_and_area_more_than_0(self):
        self.as_surveyor()
        cavity = self.make_cavity_applicable(self.start())
        for field, value, message in [
                ("cavity_insulation_m2", "35.5", b"whole numbers"),
                ("cavity_insulation_m2", "0", b"more than 0"),
                ("cavity_depth_mm", "-1", b"0 or more"),
                ("cavity_core_vents_required", "", b"fill in every required field")]:
            with self.subTest(field=field, value=value):
                response = self.client.post(f"/measures/{cavity}/cavity/new",
                                            data={**self.FORM, field: value})
                self.assertEqual(response.status_code, 400)
                self.assertIn(message, response.data)
        self.assertEqual(db.list_cwi_areas(cavity), [])

    def test_photo_area_list_offers_the_cavity_areas(self):
        self.as_surveyor()
        checklist = self.start()
        cavity = self.make_cavity_applicable(checklist)
        db.add_cwi_area(self.surveyor, cavity, **GOOD_CAVITY)
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        self.assertIn("<option selected>Front elevation</option>", page)

    def test_missing_cavity_area_is_404(self):
        self.as_surveyor()
        self.assertEqual(self.client.get("/cavity/999/edit").status_code, 404)
        self.assertEqual(self.client.post("/cavity/999/delete").status_code, 404)


class TestExternalWallJourney(WebTestCase):
    """Phase 3: the external wall section, through the web pages."""

    FORM = {"area_name": "Front elevation", "external_insulation_m2": "60",
            "existing_external_wall_finish": "Pebbledash", "other_external_wall_finish": "",
            "external_core_vents_required": "1"}

    def test_marking_ewi_applicable_opens_the_ewi_form(self):
        self.as_surveyor()
        checklist = self.start()
        ewi = self.measure_id(checklist, "External Wall Insulation")
        response = self.client.post(f"/measures/{ewi}/applicability",
                                    data={"applicability": "Applicable"})
        self.assertTrue(response.headers["Location"].endswith(f"/measures/{ewi}/ewi/new"))
        page = self.client.get(response.headers["Location"]).data
        self.assertIn(b"Next: fill in the external wall section", page)
        self.assertIn("Area of this section (m²)".encode(), page)
        self.assertIn(b"Only the wall named above", page)
        self.assertIn(b'placeholder="e.g. Front elevation"', page)
        self.assertIn(b"Pebbledash", page)
        self.assertIn(b"If Other, describe the finish", page)
        self.assertIn(b"Core vents required?", page)
        self.assertIn(b"Record each wall type as its own section", page, "help line at the top")

    def test_add_edit_and_remove_an_ewi_area(self):
        self.as_surveyor()
        checklist = self.start()
        ewi = self.make_ewi_applicable(checklist)
        response = self.client.post(f"/measures/{ewi}/ewi/new", data=self.FORM)
        self.assertEqual(response.status_code, 302)
        [area] = db.list_ewi_areas(ewi)
        self.assertEqual((area["external_insulation_m2"], area["existing_external_wall_finish"],
                          area["external_core_vents_required"]), (60, "Pebbledash", 1))
        page = self.client.get(f"/checklists/{checklist}").data
        self.assertIn(b"Front elevation", page)
        self.assertIn("60 m²".encode(), page)

        edit = self.client.get(f"/ewi/{area['ewi_area_id']}/edit").data
        self.assertIn(b'value="Pebbledash" checked', edit, "the saved finish is ticked again")
        self.client.post(f"/ewi/{area['ewi_area_id']}/edit",
                         data={**self.FORM, "existing_external_wall_finish": "Other",
                               "other_external_wall_finish": "Timber cladding"})
        self.assertIn(b"Other: Timber cladding", self.client.get(f"/checklists/{checklist}").data)

        self.client.post(f"/ewi/{area['ewi_area_id']}/delete")
        self.assertEqual(db.list_ewi_areas(ewi), [])

    def test_ewi_form_refuses_bad_answers(self):
        self.as_surveyor()
        ewi = self.make_ewi_applicable(self.start())
        for changes, message in [
                ({"external_insulation_m2": "60.5"}, b"whole numbers"),
                ({"external_insulation_m2": "0"}, b"more than 0"),
                ({"existing_external_wall_finish": "Other"}, b"Describe the wall finish"),
                ({"existing_external_wall_finish": ""}, b"fill in every required field"),
                ({"external_core_vents_required": ""}, b"fill in every required field")]:
            with self.subTest(changes=changes):
                response = self.client.post(f"/measures/{ewi}/ewi/new",
                                            data={**self.FORM, **changes})
                self.assertEqual(response.status_code, 400)
                self.assertIn(message, response.data)
        self.assertEqual(db.list_ewi_areas(ewi), [])

    def test_photo_area_list_offers_the_ewi_areas(self):
        self.as_surveyor()
        checklist = self.start()
        ewi = self.make_ewi_applicable(checklist)
        db.add_ewi_area(self.surveyor, ewi, **GOOD_EWI)
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        self.assertIn("<option selected>Front elevation</option>", page)

    def test_missing_ewi_area_is_404(self):
        self.as_surveyor()
        self.assertEqual(self.client.get("/ewi/999/edit").status_code, 404)
        self.assertEqual(self.client.post("/ewi/999/delete").status_code, 404)


class TestInternalWallJourney(WebTestCase):
    """Phase 3: the internal wall section, through the web pages."""

    FORM = {"area_name": "Back bedroom", "internal_insulation_m2": "20",
            "internal_core_vents_required": "1", "internal_vent_covers_required": "0",
            "internal_mechanical_fans_required": "1"}

    def test_marking_internal_applicable_opens_the_internal_form(self):
        self.as_surveyor()
        checklist = self.start()
        internal = self.measure_id(checklist, "Internal Wall Insulation")
        response = self.client.post(f"/measures/{internal}/applicability",
                                    data={"applicability": "Applicable"})
        self.assertTrue(response.headers["Location"].endswith(f"/measures/{internal}/internal/new"))
        page = self.client.get(response.headers["Location"]).data
        self.assertIn(b"Next: fill in the internal wall section", page)
        self.assertIn("Area of this section (m²)".encode(), page)
        self.assertIn(b"Only the wall named above", page)
        self.assertIn(b'placeholder="e.g. Back bedroom"', page)
        for question in (b"Core vents required?", b"Vent covers required?",
                         b"Mechanical fans required?"):
            self.assertIn(question, page)
        self.assertIn(b"Record each wall type as its own section", page, "help line at the top")
        self.assertIn(b"HC-0001", page, "the form names the property")

    def test_add_edit_and_remove_an_internal_area(self):
        self.as_surveyor()
        checklist = self.start()
        internal = self.make_internal_applicable(checklist)
        response = self.client.post(f"/measures/{internal}/internal/new", data=self.FORM)
        self.assertEqual(response.status_code, 302)
        [area] = db.list_internal_areas(internal)
        self.assertEqual((area["internal_insulation_m2"], area["internal_core_vents_required"],
                          area["internal_vent_covers_required"],
                          area["internal_mechanical_fans_required"]), (20, 1, 0, 1))
        page = self.client.get(f"/checklists/{checklist}").data
        self.assertIn(b"Internal wall sections", page)
        self.assertIn(b"Back bedroom", page)
        self.assertIn("20 m²".encode(), page)

        edit = self.client.get(f"/internal/{area['internal_area_id']}/edit").data
        self.assertIn(b'value="20"', edit, "the saved area is filled in again")
        self.client.post(f"/internal/{area['internal_area_id']}/edit",
                         data={**self.FORM, "internal_insulation_m2": "24",
                               "internal_insulation_notes": "Damp patch by window"})
        page = self.client.get(f"/checklists/{checklist}").data
        self.assertIn("24 m²".encode(), page)
        self.assertIn(b"Damp patch by window", page)

        self.client.post(f"/internal/{area['internal_area_id']}/delete")
        self.assertEqual(db.list_internal_areas(internal), [])

    def test_internal_form_refuses_bad_answers(self):
        self.as_surveyor()
        internal = self.make_internal_applicable(self.start())
        for changes, message in [
                ({"internal_insulation_m2": "20.5"}, b"whole numbers"),
                ({"internal_insulation_m2": "0"}, b"more than 0"),
                ({"area_name": ""}, b"fill in every required field"),
                ({"internal_vent_covers_required": ""}, b"fill in every required field")]:
            with self.subTest(changes=changes):
                response = self.client.post(f"/measures/{internal}/internal/new",
                                            data={**self.FORM, **changes})
                self.assertEqual(response.status_code, 400)
                self.assertIn(message, response.data)
        self.assertEqual(db.list_internal_areas(internal), [])

    def test_photo_area_list_offers_the_internal_areas(self):
        self.as_surveyor()
        checklist = self.start()
        internal = self.make_internal_applicable(checklist)
        db.add_internal_area(self.surveyor, internal, **GOOD_INTERNAL)
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        self.assertIn("<option selected>Back bedroom</option>", page)

    def test_missing_internal_area_is_404(self):
        self.as_surveyor()
        self.assertEqual(self.client.get("/internal/999/edit").status_code, 404)
        self.assertEqual(self.client.post("/internal/999/delete").status_code, 404)


class TestWeek8Phase4(WebTestCase):
    """Week 8, Phase 4: each measure is a box that opens and closes, and saving something
    in a measure goes back to that measure, opened, with its message inside it."""

    def back(self, checklist, measure):
        return f"/checklists/{checklist}?open={measure}#measure-{measure}"

    def is_open(self, page, measure):
        return re.search(rf'<details id="measure-{measure}"[^>]*\bopen\b', page) is not None

    def test_closed_box_shows_the_measure_and_its_answer(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.measure_id(checklist)
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        self.assertTrue(self.is_open(page, attic), "not marked yet, so it starts open")
        self.client.post(f"/measures/{attic}/applicability", data={"applicability": "Not Applicable"})
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        self.assertFalse(self.is_open(page, attic), "marked, so it starts closed")
        summary = page.split(f'<details id="measure-{attic}"')[1].split("</summary>")[0]
        self.assertIn("Attic Insulation", summary)
        self.assertIn("Not Applicable", summary)

    def test_saving_goes_back_to_the_same_measure_opened(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        back = self.back(checklist, attic)
        steps = [
            lambda: self.client.post(f"/measures/{attic}/attic/new", data=GOOD_ATTIC),
            lambda: self.client.post(f"/attic/{db.list_attic_areas(attic)[0]['attic_area_id']}/edit",
                                     data=GOOD_ATTIC),
            lambda: self.client.post(f"/measures/{attic}/photos", content_type="multipart/form-data",
                                     data={"photo": (io.BytesIO(PNG), "a.png"), "photo_caption": "Hatch"}),
            lambda: self.client.post(f"/photos/{db.list_photographs(attic)[0]['photograph_id']}/delete"),
            lambda: self.client.post(f"/attic/{db.list_attic_areas(attic)[0]['attic_area_id']}/delete"),
            lambda: self.client.post(f"/measures/{attic}/applicability",
                                     data={"applicability": "Not Applicable"}),
        ]
        for number, step in enumerate(steps, 1):
            with self.subTest(step=number):
                response = step()
                self.assertTrue(response.headers["Location"].endswith(back))
                page = self.client.get(back).data.decode()
                self.assertTrue(self.is_open(page, attic))
                # The Done message is inside the attic box, not at the top out of sight.
                self.assertGreater(page.index("<strong>Done:</strong>"),
                                   page.index(f'<details id="measure-{attic}"'))

    def test_section_form_links_go_back_to_the_measure(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        page = self.client.get(f"/measures/{attic}/attic/new").data.decode()
        self.assertEqual(page.count(f"?open={attic}#measure-{attic}"), 2, "Back and Cancel")

    def test_project_manager_sees_applicable_measures_open(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        cavity = self.measure_id(checklist, "Cavity Wall Insulation")
        db.set_applicability(self.surveyor, cavity, "Not Applicable")
        self.as_pm()
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        self.assertTrue(self.is_open(page, attic))
        self.assertFalse(self.is_open(page, cavity))


class TestAtticEditKeepsWholeNumbers(WebTestCase):
    """Week 8 bug: the attic edit form showed 48.0, so saving it unchanged was refused."""

    def test_attic_edit_saves_unchanged(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        db.add_attic_area(self.surveyor, attic, **GOOD_ATTIC)
        area = db.list_attic_areas(attic)[0]["attic_area_id"]
        page = self.client.get(f"/attic/{area}/edit").data.decode()
        self.assertIn('value="48"', page)
        self.assertNotIn('value="48.0"', page)
        form = {**GOOD_ATTIC, "attic_insulation_m2": "48"}  # what the browser now sends back
        response = self.client.post(f"/attic/{area}/edit", data=form)
        self.assertEqual(response.status_code, 302, "saving without changes works")


if __name__ == "__main__":
    unittest.main()


class TestWeek8Phase5(WebTestCase):
    """Week 8, Phase 5: a "What's left to do" list above Submit, the confirm box only once
    nothing is left, and a status on each measure."""

    def summary(self, page, measure):
        return page.split(f'<details id="measure-{measure}"')[1].split("</summary>")[0]

    def submit_box(self, page):
        return page[page.index('aria-labelledby="submit-heading"'):]

    def test_list_names_what_is_left_and_links_to_the_measure(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        box = self.submit_box(page)
        self.assertIn("What's left to do", box)
        self.assertIn("Mark Cavity Wall Insulation as Applicable or Not Applicable.", box)
        self.assertIn("Add at least one attic section to Attic Insulation.", box)
        self.assertIn(f'href="/checklists/{checklist}?open={attic}#measure-{attic}"', box)
        self.assertNotIn("Yes, submit", page, "no confirm box while something is left")

    def test_list_names_the_section_missing_a_photo(self):
        self.as_surveyor()
        checklist = self.ready_to_submit()
        attic = self.measure_id(checklist)
        db.add_attic_area(self.surveyor, attic, **{**GOOD_ATTIC, "area_name": "Extension"})
        box = self.submit_box(self.client.get(f"/checklists/{checklist}").data.decode())
        self.assertIn("Add a photo of the attic section Extension.", box)
        self.assertNotIn("Main attic", box, "Main attic has its photo")

    def test_ready_shows_the_confirm_box(self):
        self.as_surveyor()
        checklist = self.ready_to_submit()
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        self.assertNotIn("What's left to do", page)
        self.assertIn("Ready to submit", page)
        self.assertIn("Yes, submit", page)

    def test_each_measure_shows_its_status(self):
        self.as_surveyor()
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        cavity = self.measure_id(checklist, "Cavity Wall Insulation")
        db.set_applicability(self.surveyor, cavity, "Not Applicable")
        ewi = self.measure_id(checklist, "External Wall Insulation")
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        self.assertIn("Something missing", self.summary(page, attic))
        self.assertIn("Ready", self.summary(page, cavity))
        self.assertIn("Not marked yet", self.summary(page, ewi))
        self.assertNotIn("Not Assessed", self.summary(page, ewi), "Not marked yet replaces it")

    def test_project_manager_sees_no_list_or_status(self):
        checklist = self.start()
        self.make_attic_applicable(checklist)
        self.as_pm()
        page = self.client.get(f"/checklists/{checklist}").data.decode()
        self.assertNotIn("What's left to do", page)
        self.assertNotIn("Something missing", page)
