"""Tests for the business rules in docs/data-model.md (numbered as there).

These rules need more than one row to check, so db.py enforces them and
raises db.RuleError with a message the app can show to the user.

Run from the top folder of the project:
    Windows:  python -m unittest -v
    Mac:      python3 -m unittest -v
"""
import unittest

import db
from tests.support import GOOD_ATTIC, GOOD_CAVITY, GOOD_EWI, GOOD_INTERNAL, DatabaseTestCase


class TestEircodeTidying(unittest.TestCase):
    def test_tidied_to_capitals_without_space(self):
        self.assertEqual(db.normalise_eircode(" n37 ab12 "), "N37AB12")
        self.assertEqual(db.normalise_eircode("d6w xy12"), "D6WXY12")

    def test_wrong_layout_refused(self):
        for bad in ("", "N37", "37NAB12", "N37-AB12", "N37AB123"):
            with self.subTest(eircode=bad), self.assertRaises(db.RuleError):
                db.normalise_eircode(bad)



class TestRule1InspectionTypeFromStage(DatabaseTestCase):
    def test_pre_works_stage_gives_pre_works_checklist(self):
        checklist = self.start()
        self.assertEqual(db.get_checklist(checklist, db_path=self.db_path)["inspection_type"], "Pre Works")

    def test_works_completed_stage_gives_post_works_checklist(self):
        self.start()
        db.set_property_stage(self.pm, self.ref, "Works Completed", db_path=self.db_path)
        post = self.start()
        self.assertEqual(db.get_checklist(post, db_path=self.db_path)["inspection_type"], "Post Works")

    def test_middle_stages_refused(self):
        for stage in ("Ready for Works", "Works in Progress"):
            with self.subTest(stage=stage):
                db.set_property_stage(self.pm, self.ref, stage, db_path=self.db_path)
                with self.assertRaises(db.RuleError):
                    self.start()

    def test_second_checklist_of_same_type_refused(self):
        self.start()
        with self.assertRaises(db.RuleError) as caught:
            self.start()
        self.assertIn("already has a Pre Works checklist", str(caught.exception))

    def test_archived_property_refused(self):
        db.archive_property(self.pm, self.ref, db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            self.start()

    def test_four_measures_created_not_assessed(self):
        checklist = self.start()
        measures = db.list_measures(checklist, db_path=self.db_path)
        self.assertEqual([m["measure"] for m in measures], list(db.MEASURES))
        self.assertTrue(all(m["applicability"] == "Not Assessed" for m in measures))

    def test_new_checklist_is_draft_dated_today(self):
        checklist = db.get_checklist(self.start(), db_path=self.db_path)
        self.assertEqual(checklist["status"], "Draft")
        self.assertRegex(checklist["survey_date"], r"^\d{4}-\d{2}-\d{2}$")


class TestRule2OnlyProjectManagerManagesProperties(DatabaseTestCase):
    def test_eircode_stored_tidied(self):
        self.assertEqual(db.get_property(self.ref, db_path=self.db_path)["eircode"], "N37AB12")

    def test_new_property_starts_at_pre_works(self):
        self.assertEqual(db.get_property(self.ref, db_path=self.db_path)["current_stage"], "Pre Works")

    def test_surveyor_cannot_add_property(self):
        with self.assertRaises(db.RuleError):
            db.add_property(self.surveyor, "HC-0002", "A Person", "1 Road", "D02XY45", db_path=self.db_path)

    def test_surveyor_cannot_move_stage(self):
        with self.assertRaises(db.RuleError):
            db.set_property_stage(self.surveyor, self.ref, "Works Completed", db_path=self.db_path)
        self.assertEqual(db.get_property(self.ref, db_path=self.db_path)["current_stage"], "Pre Works")

    def test_bad_eircode_refused_with_friendly_message(self):
        with self.assertRaises(db.RuleError):
            db.add_property(self.pm, "HC-0002", "A Person", "1 Road", "12345", db_path=self.db_path)

    def test_same_eircode_twice_refused_with_friendly_message(self):
        # The first property (self.ref) already has N37AB12; typed differently it is still the same code
        with self.assertRaises(db.RuleError) as caught:
            db.add_property(self.pm, "HC-0002", "A Person", "1 Road", "n37 ab12", db_path=self.db_path)
        self.assertIn("N37AB12", str(caught.exception))
        self.assertIsNone(db.get_property("HC-0002", db_path=self.db_path))


class TestRule3OnlySurveyorEdits(DatabaseTestCase):
    def test_project_manager_cannot_start_checklist(self):
        with self.assertRaises(db.RuleError):
            db.start_checklist(self.pm, self.ref, db_path=self.db_path)

    def test_another_surveyor_cannot_edit(self):
        other = db.add_user("Other Surveyor", "s2@example.ie", "h", db.SURVEYOR, db_path=self.db_path)
        checklist = self.start()
        with self.assertRaises(db.RuleError):
            db.set_applicability(other, self.measure_id(checklist), "Applicable", db_path=self.db_path)

    def test_submitted_checklist_cannot_be_edited(self):
        checklist = self.ready_to_submit()
        db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            db.add_attic_area(self.surveyor, self.measure_id(checklist), db_path=self.db_path, **GOOD_ATTIC)


class TestRule4DraftCanBeIncomplete(DatabaseTestCase):
    def test_draft_saved_with_measures_unmarked(self):
        checklist = self.start()
        db.set_applicability(self.surveyor, self.measure_id(checklist), "Applicable", db_path=self.db_path)
        self.assertEqual(db.get_checklist(checklist, db_path=self.db_path)["status"], "Draft")


class TestRule5SubmitRule(DatabaseTestCase):
    def test_refused_while_a_measure_is_not_assessed(self):
        checklist = self.start()
        self.make_attic_applicable(checklist)
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Cavity Wall Insulation", str(caught.exception))

    def test_refused_when_applicable_measure_has_no_photo(self):
        checklist = self.start()
        for measure in db.list_measures(checklist, db_path=self.db_path):
            db.set_applicability(self.surveyor, measure["checklist_measure_id"], "Applicable",
                                 db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("photo", str(caught.exception))

    def test_submitted_when_complete(self):
        checklist = self.ready_to_submit()
        self.assertTrue(db.submit_checklist(self.surveyor, checklist, db_path=self.db_path))
        self.assertEqual(db.get_checklist(checklist, db_path=self.db_path)["status"], "Submitted")

    def test_refused_when_applicable_attic_has_no_area(self):
        # Found in the Week 6 review: a photo but no attic area used to be accepted.
        checklist = self.start()
        for measure in db.list_measures(checklist, db_path=self.db_path):
            value = "Applicable" if measure["measure"] == "Attic Insulation" else "Not Applicable"
            db.set_applicability(self.surveyor, measure["checklist_measure_id"], value,
                                 db_path=self.db_path)
        attic = self.measure_id(checklist)
        db.add_photograph(self.surveyor, attic, "photos/HC-0001/1/attic-1.jpg", photo_caption="Test photo", db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("attic section", str(caught.exception))
        self.assertEqual(db.get_checklist(checklist, db_path=self.db_path)["status"], "Draft")

    def test_all_not_applicable_needs_no_photos(self):
        checklist = self.start()
        for measure in db.list_measures(checklist, db_path=self.db_path):
            db.set_applicability(self.surveyor, measure["checklist_measure_id"], "Not Applicable",
                                 db_path=self.db_path)
        self.assertTrue(db.submit_checklist(self.surveyor, checklist, db_path=self.db_path))

    def test_every_attic_area_needs_its_own_photo(self):
        # Week 6 testing: an extension is really another attic.
        checklist = self.ready_to_submit()  # Main attic has a photo
        attic = self.measure_id(checklist)
        db.add_attic_area(self.surveyor, attic, db_path=self.db_path,
                          **{**GOOD_ATTIC, "area_name": "Extension"})
        db.add_photograph(self.surveyor, attic, "photos/ext-wrong.jpg", photo_caption="Hatch",
                          db_path=self.db_path)  # a photo, but not labelled Extension
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Missing a photo: Extension.", str(caught.exception))
        db.add_photograph(self.surveyor, attic, "photos/ext.jpg", area_label="Extension",
                          db_path=self.db_path)
        self.assertTrue(db.submit_checklist(self.surveyor, checklist, db_path=self.db_path))

    def test_with_no_photos_every_area_is_named_at_once(self):
        # Week 6 testing: the first message only said "Attic Insulation", then named the
        # extension after the main attic's photo was added.
        checklist = self.start()
        for measure in db.list_measures(checklist, db_path=self.db_path):
            value = "Applicable" if measure["measure"] == "Attic Insulation" else "Not Applicable"
            db.set_applicability(self.surveyor, measure["checklist_measure_id"], value,
                                 db_path=self.db_path)
        attic = self.measure_id(checklist)
        for name in ("Main attic", "Extension"):
            db.add_attic_area(self.surveyor, attic, db_path=self.db_path,
                              **{**GOOD_ATTIC, "area_name": name})
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Missing a photo: Main attic, Extension.", str(caught.exception))


class TestRule6AreasOnlyUnderMatchingApplicableMeasure(DatabaseTestCase):
    def test_attic_area_refused_when_not_applicable(self):
        checklist = self.start()
        attic = self.measure_id(checklist)
        db.set_applicability(self.surveyor, attic, "Not Applicable", db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **GOOD_ATTIC)

    def test_attic_area_refused_under_another_measure(self):
        checklist = self.start()
        cavity = self.measure_id(checklist, "Cavity Wall Insulation")
        db.set_applicability(self.surveyor, cavity, "Applicable", db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            db.add_attic_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_ATTIC)

    def test_several_attic_areas_allowed(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **GOOD_ATTIC)
        db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **{**GOOD_ATTIC, "area_name": "Rear return"})
        self.assertEqual(len(db.list_attic_areas(attic, db_path=self.db_path)), 2)

    def test_photo_refused_on_not_applicable_measure(self):
        checklist = self.start()
        attic = self.measure_id(checklist)
        with self.assertRaises(db.RuleError):
            db.add_photograph(self.surveyor, attic, "photos/a.jpg", photo_caption="Test photo", db_path=self.db_path)

    def test_cannot_mark_not_applicable_while_areas_exist(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **GOOD_ATTIC)
        with self.assertRaises(db.RuleError):
            db.set_applicability(self.surveyor, attic, "Not Applicable", db_path=self.db_path)

    def test_attic_area_can_be_updated_and_deleted(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        area = db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **GOOD_ATTIC)
        db.update_attic_area(self.surveyor, area, db_path=self.db_path,
                             **{**GOOD_ATTIC, "attic_insulation_m2": 52})
        self.assertEqual(db.get_attic_area(area, db_path=self.db_path)["attic_insulation_m2"], 52)
        self.assertTrue(db.delete_attic_area(self.surveyor, area, db_path=self.db_path))


class TestRule7Review(DatabaseTestCase):
    def submitted(self):
        checklist = self.ready_to_submit()
        db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        return checklist

    def test_project_manager_approves(self):
        checklist = self.submitted()
        self.assertTrue(db.approve_checklist(self.pm, checklist, db_path=self.db_path))
        row = db.get_checklist(checklist, db_path=self.db_path)
        self.assertEqual((row["status"], row["reviewer_id"]), ("Approved", self.pm))

    def test_surveyor_cannot_approve(self):
        checklist = self.submitted()
        with self.assertRaises(db.RuleError):
            db.approve_checklist(self.surveyor, checklist, db_path=self.db_path)

    def test_draft_cannot_be_approved(self):
        checklist = self.start()
        with self.assertRaises(db.RuleError):
            db.approve_checklist(self.pm, checklist, db_path=self.db_path)

    def test_return_needs_a_comment(self):
        checklist = self.submitted()
        with self.assertRaises(db.RuleError):
            db.return_checklist(self.pm, checklist, "   ", db_path=self.db_path)

    def test_returned_checklist_fixed_and_resubmitted(self):
        checklist = self.submitted()
        db.return_checklist(self.pm, checklist, "Photo of attic hatch missing", db_path=self.db_path)
        db.add_photograph(self.surveyor, self.measure_id(checklist), "photos/HC-0001/1/hatch.jpg",
                          photo_caption="Attic hatch", db_path=self.db_path)
        self.assertTrue(db.submit_checklist(self.surveyor, checklist, db_path=self.db_path))
        self.assertEqual(db.get_checklist(checklist, db_path=self.db_path)["status"], "Submitted")
        self.assertEqual(len(db.list_checklists(db_path=self.db_path)), 1, "same checklist, not a new one")

    def test_review_queue_lists_submitted_only(self):
        checklist = self.submitted()
        queue = db.list_checklists(status="Submitted", db_path=self.db_path)
        self.assertEqual([c["checklist_id"] for c in queue], [checklist])
        self.assertEqual(db.list_checklists(status="Approved", db_path=self.db_path), [])


class TestRule8ApprovedIsLocked(DatabaseTestCase):
    def test_approved_checklist_cannot_be_changed(self):
        checklist = self.ready_to_submit()
        db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        db.approve_checklist(self.pm, checklist, db_path=self.db_path)
        attic = self.measure_id(checklist)
        area = db.list_attic_areas(attic, db_path=self.db_path)[0]["attic_area_id"]
        attempts = {
            "add area": lambda: db.add_attic_area(self.surveyor, attic, db_path=self.db_path, **GOOD_ATTIC),
            "edit area": lambda: db.update_attic_area(self.surveyor, area, db_path=self.db_path, **GOOD_ATTIC),
            "delete area": lambda: db.delete_attic_area(self.surveyor, area, db_path=self.db_path),
            "add photo": lambda: db.add_photograph(self.surveyor, attic, "photos/late.jpg", photo_caption="Test photo", db_path=self.db_path),
            "change measure": lambda: db.set_applicability(self.surveyor, attic, "Applicable", db_path=self.db_path),
            "resubmit": lambda: db.submit_checklist(self.surveyor, checklist, db_path=self.db_path),
        }
        for name, attempt in attempts.items():
            with self.subTest(attempt=name), self.assertRaises(db.RuleError):
                attempt()


class TestLengthLimits(DatabaseTestCase):
    """Week 3 review, finding 10: text fields have a maximum length."""

    def test_long_address_refused(self):
        with self.assertRaises(db.RuleError) as caught:
            db.add_property(self.pm, "HC-0002", "A Person", "x" * 201, "D02XY45", db_path=self.db_path)
        self.assertIn("200 characters", str(caught.exception))

    def test_long_attic_notes_refused(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        with self.assertRaises(db.RuleError):
            db.add_attic_area(self.surveyor, attic, db_path=self.db_path,
                              **{**GOOD_ATTIC, "attic_notes": "x" * 1001})

    def test_long_caption_refused(self):
        checklist = self.start()
        attic = self.make_attic_applicable(checklist)
        with self.assertRaises(db.RuleError):
            db.add_photograph(self.surveyor, attic, "photos/a.jpg", photo_caption="x" * 201,
                              db_path=self.db_path)

    def test_long_review_comment_refused(self):
        checklist = self.ready_to_submit()
        db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            db.return_checklist(self.pm, checklist, "x" * 1001, db_path=self.db_path)

    def test_text_at_the_limit_is_fine(self):
        db.add_property(self.pm, "HC-0002", "A Person", "x" * 200, "D02XY45", db_path=self.db_path)



class TestRule9PhotoNeedsAreaOrCaption(DatabaseTestCase):
    """Week 6 spec: a photo with nothing under it doesn't say what it shows."""

    def setUp(self):
        super().setUp()
        self.attic = self.make_attic_applicable(self.start())

    def add(self, location, area_label=None, photo_caption=None):
        return db.add_photograph(self.surveyor, self.attic, location, area_label=area_label,
                                 photo_caption=photo_caption, db_path=self.db_path)

    def test_photo_with_neither_refused(self):
        for area_label, caption in [(None, None), ("", ""), ("   ", "  ")]:
            with self.subTest(area_label=area_label, caption=caption):
                with self.assertRaises(db.RuleError) as caught:
                    self.add("photos/blank.jpg", area_label, caption)
                self.assertIn("Section or a Caption", str(caught.exception))
        self.assertEqual(db.list_photographs(self.attic, db_path=self.db_path), [])

    def test_area_alone_or_caption_alone_is_enough(self):
        self.add("photos/area-only.jpg", area_label="Main attic")
        self.add("photos/caption-only.jpg", photo_caption="Attic hatch")
        self.assertEqual(len(db.list_photographs(self.attic, db_path=self.db_path)), 2)


class TestRule10AreaPhotosStayLinked(DatabaseTestCase):
    """Week 6 testing: removing an extension left its photo labelled with a missing area."""

    def setUp(self):
        super().setUp()
        self.attic = self.make_attic_applicable(self.start())
        self.area = db.add_attic_area(self.surveyor, self.attic, db_path=self.db_path,
                                      **{**GOOD_ATTIC, "area_name": "Extension"})
        self.photo = db.add_photograph(self.surveyor, self.attic, "photos/ext.jpg",
                                       area_label="Extension", db_path=self.db_path)

    def test_area_with_photos_cannot_be_removed(self):
        with self.assertRaises(db.RuleError) as caught:
            db.delete_attic_area(self.surveyor, self.area, db_path=self.db_path)
        self.assertIn("Delete the photos of Extension first", str(caught.exception))
        self.assertIsNotNone(db.get_attic_area(self.area, db_path=self.db_path))

    def test_area_can_be_removed_once_its_photos_are_deleted(self):
        db.delete_photograph(self.surveyor, self.photo, db_path=self.db_path)
        self.assertTrue(db.delete_attic_area(self.surveyor, self.area, db_path=self.db_path))

    def test_photos_of_other_areas_do_not_block(self):
        db.add_photograph(self.surveyor, self.attic, "photos/main.jpg", area_label="Main attic",
                          db_path=self.db_path)
        main = db.add_attic_area(self.surveyor, self.attic, db_path=self.db_path,
                                 **{**GOOD_ATTIC, "area_name": "Back bedroom attic"})
        self.assertTrue(db.delete_attic_area(self.surveyor, main, db_path=self.db_path))

    def test_renaming_an_area_renames_its_photos(self):
        db.update_attic_area(self.surveyor, self.area, db_path=self.db_path,
                             **{**GOOD_ATTIC, "area_name": "Rear extension"})
        photo = db.get_photograph(self.photo, db_path=self.db_path)
        self.assertEqual(photo["area_label"], "Rear extension")


class TestCavityWallAreas(DatabaseTestCase):
    """Phase 2 (Seona, 10 Dec): the cavity wall follows the attic's rules 5, 6 and 10."""

    def cavity_ready(self):
        """Cavity Applicable with one area and its photo; every other measure Not Applicable."""
        checklist = self.start()
        for measure in db.list_measures(checklist, db_path=self.db_path):
            value = ("Applicable" if measure["measure"] == "Cavity Wall Insulation"
                     else "Not Applicable")
            db.set_applicability(self.surveyor, measure["checklist_measure_id"], value,
                                 db_path=self.db_path)
        cavity = self.measure_id(checklist, "Cavity Wall Insulation")
        return checklist, cavity

    # Rule 6
    def test_cavity_area_refused_when_not_applicable(self):
        cavity = self.measure_id(self.start(), "Cavity Wall Insulation")
        with self.assertRaises(db.RuleError) as caught:
            db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_CAVITY)
        self.assertIn("Mark Cavity Wall Insulation as Applicable", str(caught.exception))

    def test_cavity_area_refused_under_another_measure(self):
        attic = self.make_attic_applicable(self.start())
        with self.assertRaises(db.RuleError) as caught:
            db.add_cwi_area(self.surveyor, attic, db_path=self.db_path, **GOOD_CAVITY)
        self.assertIn("only be added under Cavity Wall Insulation", str(caught.exception))

    def test_several_cavity_areas_added_updated_and_deleted(self):
        cavity = self.make_cavity_applicable(self.start())
        front = db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_CAVITY)
        db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path,
                        **{**GOOD_CAVITY, "area_name": "Rear elevation"})
        self.assertEqual(len(db.list_cwi_areas(cavity, db_path=self.db_path)), 2)
        db.update_cwi_area(self.surveyor, front, db_path=self.db_path,
                           **{**GOOD_CAVITY, "cavity_depth_mm": 0, "cavity_core_vents_required": 0})
        saved = db.get_cwi_area(front, db_path=self.db_path)
        self.assertEqual((saved["cavity_depth_mm"], saved["cavity_core_vents_required"]), (0, 0))
        self.assertTrue(db.delete_cwi_area(self.surveyor, front, db_path=self.db_path))
        self.assertEqual(len(db.list_cwi_areas(cavity, db_path=self.db_path)), 1)

    def test_cannot_mark_not_applicable_while_cavity_areas_exist(self):
        cavity = self.make_cavity_applicable(self.start())
        db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_CAVITY)
        with self.assertRaises(db.RuleError):
            db.set_applicability(self.surveyor, cavity, "Not Applicable", db_path=self.db_path)

    def test_long_cavity_notes_refused(self):
        cavity = self.make_cavity_applicable(self.start())
        with self.assertRaises(db.RuleError) as caught:
            db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path,
                            **{**GOOD_CAVITY, "cavity_notes": "x" * 1001})
        self.assertIn("Notes must be 1000 characters or fewer", str(caught.exception))

    def test_submitted_cavity_area_cannot_be_changed(self):
        checklist, cavity = self.cavity_ready()
        area = db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_CAVITY)
        db.add_photograph(self.surveyor, cavity, "photos/front.jpg", area_label="Front elevation",
                          db_path=self.db_path)
        db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            db.update_cwi_area(self.surveyor, area, db_path=self.db_path, **GOOD_CAVITY)

    # Rule 5
    def test_submit_refused_when_applicable_cavity_has_no_area(self):
        checklist, cavity = self.cavity_ready()
        db.add_photograph(self.surveyor, cavity, "photos/wall.jpg", photo_caption="Front wall",
                          db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Add at least one cavity wall section", str(caught.exception))
        self.assertEqual(db.get_checklist(checklist, db_path=self.db_path)["status"], "Draft")

    def test_every_cavity_area_needs_its_own_photo(self):
        checklist, cavity = self.cavity_ready()
        for name in ("Front elevation", "Rear elevation"):
            db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path,
                            **{**GOOD_CAVITY, "area_name": name})
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Missing a photo: Front elevation, Rear elevation.", str(caught.exception))
        db.add_photograph(self.surveyor, cavity, "photos/front.jpg", area_label="Front elevation",
                          db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Missing a photo: Rear elevation.", str(caught.exception))
        db.add_photograph(self.surveyor, cavity, "photos/rear.jpg", area_label="Rear elevation",
                          db_path=self.db_path)
        self.assertTrue(db.submit_checklist(self.surveyor, checklist, db_path=self.db_path))

    # Rule 10
    def test_cavity_area_with_photos_cannot_be_removed(self):
        cavity = self.make_cavity_applicable(self.start())
        area = db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_CAVITY)
        photo = db.add_photograph(self.surveyor, cavity, "photos/front.jpg",
                                  area_label="Front elevation", db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.delete_cwi_area(self.surveyor, area, db_path=self.db_path)
        self.assertIn("Delete the photos of Front elevation first", str(caught.exception))
        db.delete_photograph(self.surveyor, photo, db_path=self.db_path)
        self.assertTrue(db.delete_cwi_area(self.surveyor, area, db_path=self.db_path))

    def test_renaming_a_cavity_area_renames_its_photos(self):
        cavity = self.make_cavity_applicable(self.start())
        area = db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_CAVITY)
        photo = db.add_photograph(self.surveyor, cavity, "photos/front.jpg",
                                  area_label="Front elevation", db_path=self.db_path)
        db.update_cwi_area(self.surveyor, area, db_path=self.db_path,
                           **{**GOOD_CAVITY, "area_name": "Gable wall"})
        self.assertEqual(db.get_photograph(photo, db_path=self.db_path)["area_label"], "Gable wall")


class TestExternalWallAreas(DatabaseTestCase):
    """Phase 3 (Seona, 10 Dec): the external wall follows the attic and cavity rules 5, 6 and 10."""

    def ewi_ready(self):
        """EWI Applicable; every other measure Not Applicable."""
        checklist = self.start()
        for measure in db.list_measures(checklist, db_path=self.db_path):
            value = ("Applicable" if measure["measure"] == "External Wall Insulation"
                     else "Not Applicable")
            db.set_applicability(self.surveyor, measure["checklist_measure_id"], value,
                                 db_path=self.db_path)
        return checklist, self.measure_id(checklist, "External Wall Insulation")

    # Rule 6
    def test_ewi_area_refused_when_not_applicable(self):
        ewi = self.measure_id(self.start(), "External Wall Insulation")
        with self.assertRaises(db.RuleError) as caught:
            db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path, **GOOD_EWI)
        self.assertIn("Mark External Wall Insulation as Applicable", str(caught.exception))

    def test_ewi_area_refused_under_another_measure(self):
        cavity = self.make_cavity_applicable(self.start())
        with self.assertRaises(db.RuleError) as caught:
            db.add_ewi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_EWI)
        self.assertIn("only be added under External Wall Insulation", str(caught.exception))

    def test_several_ewi_areas_added_updated_and_deleted(self):
        ewi = self.make_ewi_applicable(self.start())
        front = db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path, **GOOD_EWI)
        db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                        **{**GOOD_EWI, "area_name": "Rear extension",
                           "existing_external_wall_finish": "Render"})
        self.assertEqual(len(db.list_ewi_areas(ewi, db_path=self.db_path)), 2)
        db.update_ewi_area(self.surveyor, front, db_path=self.db_path,
                           **{**GOOD_EWI, "external_insulation_m2": 72,
                              "external_core_vents_required": 0})
        saved = db.get_ewi_area(front, db_path=self.db_path)
        self.assertEqual((saved["external_insulation_m2"], saved["external_core_vents_required"]),
                         (72, 0))
        self.assertTrue(db.delete_ewi_area(self.surveyor, front, db_path=self.db_path))
        self.assertEqual(len(db.list_ewi_areas(ewi, db_path=self.db_path)), 1)

    def test_other_finish_needs_a_description(self):
        ewi = self.make_ewi_applicable(self.start())
        for blank in (None, "", "   "):
            with self.subTest(blank=blank):
                with self.assertRaises(db.RuleError) as caught:
                    db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                                    **{**GOOD_EWI, "existing_external_wall_finish": "Other",
                                       "other_external_wall_finish": blank})
                self.assertIn("Describe the wall finish", str(caught.exception))
        area = db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                               **{**GOOD_EWI, "existing_external_wall_finish": "Other",
                                  "other_external_wall_finish": "Timber cladding"})
        self.assertEqual(db.get_ewi_area(area, db_path=self.db_path)["other_external_wall_finish"],
                         "Timber cladding")

    def test_description_dropped_when_finish_is_not_other(self):
        ewi = self.make_ewi_applicable(self.start())
        area = db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                               **{**GOOD_EWI, "existing_external_wall_finish": "Other",
                                  "other_external_wall_finish": "Timber cladding"})
        db.update_ewi_area(self.surveyor, area, db_path=self.db_path,
                           **{**GOOD_EWI, "other_external_wall_finish": "Timber cladding"})
        saved = db.get_ewi_area(area, db_path=self.db_path)
        self.assertEqual((saved["existing_external_wall_finish"],
                          saved["other_external_wall_finish"]), ("Pebbledash", None))

    def test_cannot_mark_not_applicable_while_ewi_areas_exist(self):
        ewi = self.make_ewi_applicable(self.start())
        db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path, **GOOD_EWI)
        with self.assertRaises(db.RuleError):
            db.set_applicability(self.surveyor, ewi, "Not Applicable", db_path=self.db_path)

    def test_long_ewi_text_refused(self):
        ewi = self.make_ewi_applicable(self.start())
        with self.assertRaises(db.RuleError) as caught:
            db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                            **{**GOOD_EWI, "external_insulation_notes": "x" * 1001})
        self.assertIn("Notes must be 1000 characters or fewer", str(caught.exception))
        with self.assertRaises(db.RuleError) as caught:
            db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                            **{**GOOD_EWI, "existing_external_wall_finish": "Other",
                               "other_external_wall_finish": "x" * 101})
        self.assertIn("Other wall finish must be 100 characters or fewer", str(caught.exception))

    def test_submitted_ewi_area_cannot_be_changed(self):
        checklist, ewi = self.ewi_ready()
        area = db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path, **GOOD_EWI)
        db.add_photograph(self.surveyor, ewi, "photos/front.jpg", area_label="Front elevation",
                          db_path=self.db_path)
        db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            db.update_ewi_area(self.surveyor, area, db_path=self.db_path, **GOOD_EWI)

    # Rule 5
    def test_submit_refused_when_applicable_ewi_has_no_area(self):
        checklist, ewi = self.ewi_ready()
        db.add_photograph(self.surveyor, ewi, "photos/wall.jpg", photo_caption="Front wall",
                          db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Add at least one external wall section", str(caught.exception))
        self.assertEqual(db.get_checklist(checklist, db_path=self.db_path)["status"], "Draft")

    def test_every_ewi_area_needs_its_own_photo(self):
        checklist, ewi = self.ewi_ready()
        for name in ("Front elevation", "Rear extension"):
            db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path,
                            **{**GOOD_EWI, "area_name": name})
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Each external wall section", str(caught.exception))
        self.assertIn("Missing a photo: Front elevation, Rear extension.", str(caught.exception))
        db.add_photograph(self.surveyor, ewi, "photos/front.jpg", area_label="Front elevation",
                          db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Missing a photo: Rear extension.", str(caught.exception))
        db.add_photograph(self.surveyor, ewi, "photos/rear.jpg", area_label="Rear extension",
                          db_path=self.db_path)
        self.assertTrue(db.submit_checklist(self.surveyor, checklist, db_path=self.db_path))

    # Rule 10
    def test_ewi_area_with_photos_cannot_be_removed(self):
        ewi = self.make_ewi_applicable(self.start())
        area = db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path, **GOOD_EWI)
        photo = db.add_photograph(self.surveyor, ewi, "photos/front.jpg",
                                  area_label="Front elevation", db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.delete_ewi_area(self.surveyor, area, db_path=self.db_path)
        self.assertIn("Delete the photos of Front elevation first", str(caught.exception))
        db.delete_photograph(self.surveyor, photo, db_path=self.db_path)
        self.assertTrue(db.delete_ewi_area(self.surveyor, area, db_path=self.db_path))

    def test_renaming_an_ewi_area_renames_its_photos(self):
        ewi = self.make_ewi_applicable(self.start())
        area = db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path, **GOOD_EWI)
        photo = db.add_photograph(self.surveyor, ewi, "photos/front.jpg",
                                  area_label="Front elevation", db_path=self.db_path)
        db.update_ewi_area(self.surveyor, area, db_path=self.db_path,
                           **{**GOOD_EWI, "area_name": "Gable wall"})
        self.assertEqual(db.get_photograph(photo, db_path=self.db_path)["area_label"], "Gable wall")


class TestInternalWallAreas(DatabaseTestCase):
    """Phase 3 (Seona, 11 Dec): the internal wall follows the attic, cavity and external wall
    rules 5, 6 and 10."""

    def internal_ready(self):
        """Internal Applicable; every other measure Not Applicable."""
        checklist = self.start()
        for measure in db.list_measures(checklist, db_path=self.db_path):
            value = ("Applicable" if measure["measure"] == "Internal Wall Insulation"
                     else "Not Applicable")
            db.set_applicability(self.surveyor, measure["checklist_measure_id"], value,
                                 db_path=self.db_path)
        return checklist, self.measure_id(checklist, "Internal Wall Insulation")

    # Rule 6
    def test_internal_area_refused_when_not_applicable(self):
        internal = self.measure_id(self.start(), "Internal Wall Insulation")
        with self.assertRaises(db.RuleError) as caught:
            db.add_internal_area(self.surveyor, internal, db_path=self.db_path, **GOOD_INTERNAL)
        self.assertIn("Mark Internal Wall Insulation as Applicable", str(caught.exception))

    def test_internal_area_refused_under_another_measure(self):
        ewi = self.make_ewi_applicable(self.start())
        with self.assertRaises(db.RuleError) as caught:
            db.add_internal_area(self.surveyor, ewi, db_path=self.db_path, **GOOD_INTERNAL)
        self.assertIn("only be added under Internal Wall Insulation", str(caught.exception))

    def test_several_internal_areas_added_updated_and_deleted(self):
        internal = self.make_internal_applicable(self.start())
        bedroom = db.add_internal_area(self.surveyor, internal, db_path=self.db_path,
                                       **GOOD_INTERNAL)
        db.add_internal_area(self.surveyor, internal, db_path=self.db_path,
                             **{**GOOD_INTERNAL, "area_name": "Kitchen"})
        self.assertEqual(len(db.list_internal_areas(internal, db_path=self.db_path)), 2)
        db.update_internal_area(self.surveyor, bedroom, db_path=self.db_path,
                                **{**GOOD_INTERNAL, "internal_insulation_m2": 24,
                                   "internal_vent_covers_required": 1})
        saved = db.get_internal_area(bedroom, db_path=self.db_path)
        self.assertEqual((saved["internal_insulation_m2"], saved["internal_vent_covers_required"]),
                         (24, 1))
        self.assertTrue(db.delete_internal_area(self.surveyor, bedroom, db_path=self.db_path))
        self.assertEqual(len(db.list_internal_areas(internal, db_path=self.db_path)), 1)

    def test_cannot_mark_not_applicable_while_internal_areas_exist(self):
        internal = self.make_internal_applicable(self.start())
        db.add_internal_area(self.surveyor, internal, db_path=self.db_path, **GOOD_INTERNAL)
        with self.assertRaises(db.RuleError):
            db.set_applicability(self.surveyor, internal, "Not Applicable", db_path=self.db_path)

    def test_long_internal_notes_refused(self):
        internal = self.make_internal_applicable(self.start())
        with self.assertRaises(db.RuleError) as caught:
            db.add_internal_area(self.surveyor, internal, db_path=self.db_path,
                                 **{**GOOD_INTERNAL, "internal_insulation_notes": "x" * 1001})
        self.assertIn("Notes must be 1000 characters or fewer", str(caught.exception))

    def test_submitted_internal_area_cannot_be_changed(self):
        checklist, internal = self.internal_ready()
        area = db.add_internal_area(self.surveyor, internal, db_path=self.db_path, **GOOD_INTERNAL)
        db.add_photograph(self.surveyor, internal, "photos/bedroom.jpg", area_label="Back bedroom",
                          db_path=self.db_path)
        db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            db.update_internal_area(self.surveyor, area, db_path=self.db_path, **GOOD_INTERNAL)

    # Rule 5
    def test_submit_refused_when_applicable_internal_has_no_area(self):
        checklist, internal = self.internal_ready()
        db.add_photograph(self.surveyor, internal, "photos/wall.jpg", photo_caption="Bedroom wall",
                          db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Add at least one internal wall section", str(caught.exception))
        self.assertEqual(db.get_checklist(checklist, db_path=self.db_path)["status"], "Draft")

    def test_every_internal_area_needs_its_own_photo(self):
        checklist, internal = self.internal_ready()
        for name in ("Back bedroom", "Kitchen"):
            db.add_internal_area(self.surveyor, internal, db_path=self.db_path,
                                 **{**GOOD_INTERNAL, "area_name": name})
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Each internal wall section", str(caught.exception))
        self.assertIn("Missing a photo: Back bedroom, Kitchen.", str(caught.exception))
        db.add_photograph(self.surveyor, internal, "photos/bedroom.jpg", area_label="Back bedroom",
                          db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
        self.assertIn("Missing a photo: Kitchen.", str(caught.exception))
        db.add_photograph(self.surveyor, internal, "photos/kitchen.jpg", area_label="Kitchen",
                          db_path=self.db_path)
        self.assertTrue(db.submit_checklist(self.surveyor, checklist, db_path=self.db_path))

    # Rule 10
    def test_internal_area_with_photos_cannot_be_removed(self):
        internal = self.make_internal_applicable(self.start())
        area = db.add_internal_area(self.surveyor, internal, db_path=self.db_path, **GOOD_INTERNAL)
        photo = db.add_photograph(self.surveyor, internal, "photos/bedroom.jpg",
                                  area_label="Back bedroom", db_path=self.db_path)
        with self.assertRaises(db.RuleError) as caught:
            db.delete_internal_area(self.surveyor, area, db_path=self.db_path)
        self.assertIn("Delete the photos of Back bedroom first", str(caught.exception))
        db.delete_photograph(self.surveyor, photo, db_path=self.db_path)
        self.assertTrue(db.delete_internal_area(self.surveyor, area, db_path=self.db_path))

    def test_renaming_an_internal_area_renames_its_photos(self):
        internal = self.make_internal_applicable(self.start())
        area = db.add_internal_area(self.surveyor, internal, db_path=self.db_path, **GOOD_INTERNAL)
        photo = db.add_photograph(self.surveyor, internal, "photos/bedroom.jpg",
                                  area_label="Back bedroom", db_path=self.db_path)
        db.update_internal_area(self.surveyor, area, db_path=self.db_path,
                                **{**GOOD_INTERNAL, "area_name": "Front bedroom"})
        self.assertEqual(db.get_photograph(photo, db_path=self.db_path)["area_label"],
                         "Front bedroom")


class TestDeletePhoto(DatabaseTestCase):
    """Week 6 review: a wrong photo can be removed while the checklist is Draft or Returned."""

    def setUp(self):
        super().setUp()
        self.checklist = self.start()
        self.attic = self.make_attic_applicable(self.checklist)
        self.photo = db.add_photograph(self.surveyor, self.attic, "photos/HC-0001/1/wrong.jpg",
                                       photo_caption="Test photo", db_path=self.db_path)

    def test_surveyor_deletes_photo_and_gets_file_location_back(self):
        location = db.delete_photograph(self.surveyor, self.photo, db_path=self.db_path)
        self.assertEqual(location, "photos/HC-0001/1/wrong.jpg")
        self.assertIsNone(db.get_photograph(self.photo, db_path=self.db_path))

    def test_measure_can_go_back_to_not_applicable_after_photo_deleted(self):
        db.delete_photograph(self.surveyor, self.photo, db_path=self.db_path)
        db.set_applicability(self.surveyor, self.attic, "Not Applicable", db_path=self.db_path)
        self.assertEqual(db.get_measure_by_id(self.attic, db_path=self.db_path)["applicability"],
                         "Not Applicable")

    def test_missing_photo_returns_none(self):
        self.assertIsNone(db.delete_photograph(self.surveyor, 999, db_path=self.db_path))

    def test_another_surveyor_cannot_delete(self):
        other = db.add_user("Other Surveyor", "other@example.ie", "h", db.SURVEYOR, db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            db.delete_photograph(other, self.photo, db_path=self.db_path)
        self.assertIsNotNone(db.get_photograph(self.photo, db_path=self.db_path))

    def test_cannot_delete_once_submitted(self):
        for measure in db.list_measures(self.checklist, db_path=self.db_path):
            if measure["measure"] != "Attic Insulation":
                db.set_applicability(self.surveyor, measure["checklist_measure_id"], "Not Applicable",
                                     db_path=self.db_path)
        db.add_attic_area(self.surveyor, self.attic, db_path=self.db_path, **GOOD_ATTIC)
        db.add_photograph(self.surveyor, self.attic, "photos/HC-0001/1/main.jpg",
                          area_label="Main attic", db_path=self.db_path)  # each area needs one
        db.submit_checklist(self.surveyor, self.checklist, db_path=self.db_path)
        with self.assertRaises(db.RuleError):
            db.delete_photograph(self.surveyor, self.photo, db_path=self.db_path)
        self.assertIsNotNone(db.get_photograph(self.photo, db_path=self.db_path))


if __name__ == "__main__":
    unittest.main()


class TestWhatsLeft(DatabaseTestCase):
    """Week 8, Phase 5: whats_left lists everything submit_checklist checks, so the
    checklist page and the Submit button always agree."""

    def left(self, checklist):
        return db.whats_left(checklist, db_path=self.db_path)

    def rules(self, checklist):
        return [(i["rule"], i["measure"], i["section"]) for i in self.left(checklist)]

    def mark_rest(self, checklist, value="Not Applicable"):
        for measure in db.list_measures(checklist, db_path=self.db_path):
            if measure["applicability"] == "Not Assessed":
                db.set_applicability(self.surveyor, measure["checklist_measure_id"], value,
                                     db_path=self.db_path)

    def test_nothing_left_when_ready(self):
        self.assertEqual(self.left(self.ready_to_submit()), [])

    def test_new_checklist_lists_every_measure_to_mark(self):
        checklist = self.start()
        self.assertEqual([r for r, _m, _s in self.rules(checklist)], ["unmarked"] * 4)

    def test_applicable_measure_with_nothing_needs_a_section_and_a_photo(self):
        checklist = self.start()
        self.make_cavity_applicable(checklist)
        self.mark_rest(checklist)
        self.assertEqual(self.rules(checklist), [
            ("section", "Cavity Wall Insulation", None),
            ("photo", "Cavity Wall Insulation", None)])

    def test_each_section_without_its_own_photo_is_named(self):
        checklist = self.start()
        ewi = self.make_ewi_applicable(checklist)
        self.mark_rest(checklist)
        db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path, **GOOD_EWI)
        second = {**GOOD_EWI, "area_name": "Extension"}
        db.add_ewi_area(self.surveyor, ewi, db_path=self.db_path, **second)
        db.add_photograph(self.surveyor, ewi, "photos/x.jpg", area_label=GOOD_EWI["area_name"],
                          db_path=self.db_path)
        self.assertEqual(self.rules(checklist), [
            ("section_photo", "External Wall Insulation", "Extension")])

    def test_list_and_submit_always_agree(self):
        """In every state, submit works exactly when the list is empty, and when it's
        refused the message names something on the list."""
        def unmarked():
            return self.start()

        def no_photo_no_section():
            checklist = self.start()
            self.make_internal_applicable(checklist)
            self.mark_rest(checklist)
            return checklist

        def photo_but_no_section():
            checklist = self.start()
            attic = self.make_attic_applicable(checklist)
            self.mark_rest(checklist)
            db.add_photograph(self.surveyor, attic, "photos/x.jpg", photo_caption="Hatch",
                              db_path=self.db_path)
            return checklist

        def section_but_no_photo():
            checklist = self.start()
            cavity = self.make_cavity_applicable(checklist)
            self.mark_rest(checklist)
            db.add_cwi_area(self.surveyor, cavity, db_path=self.db_path, **GOOD_CAVITY)
            return checklist

        def all_not_applicable():
            checklist = self.start()
            self.mark_rest(checklist)
            return checklist

        for build in [unmarked, no_photo_no_section, photo_but_no_section,
                      section_but_no_photo, all_not_applicable, self.ready_to_submit]:
            with self.subTest(state=build.__name__):
                checklist = build()
                left = self.left(checklist)
                if left:
                    with self.assertRaises(db.RuleError) as caught:
                        db.submit_checklist(self.surveyor, checklist, db_path=self.db_path)
                    named = {i["section"] or i["measure"] for i in left}
                    self.assertTrue(any(n in str(caught.exception) for n in named))
                else:
                    self.assertTrue(db.submit_checklist(self.surveyor, checklist,
                                                        db_path=self.db_path))
                self.tearDown()
                self.setUp()
