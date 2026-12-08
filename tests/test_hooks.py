"""Tests for the EWI finish approval webhook (CA1 automation #1).

Bad input must get a 400 with a reason, never a 500. Skipped if Flask isn't installed.
"""
import os
import unittest
from datetime import date

import db
from tests.support import DatabaseTestCase

try:
    import flask  # noqa: F401
    HAVE_FLASK = True
except ImportError:
    HAVE_FLASK = False

TOKEN = "test-hook-token"  # nosec B105 - throwaway value for tests
GOOD = {
    "submission_id": "row-2",
    "property_reference": "whs-015",
    "proposed_finish": "Dash Finish",
    "homeowner_approved": "Yes",
    "contractor_approved": "Yes",
}


@unittest.skipUnless(HAVE_FLASK, "Flask is not installed, so the web tests are skipped")
class HookTestCase(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.old_path, db.DB_PATH = db.DB_PATH, self.db_path
        self.old_token = os.environ.get("HOOK_TOKEN")
        os.environ["HOOK_TOKEN"] = TOKEN
        import app as web
        web.app.config.update(TESTING=True)
        self.client = web.app.test_client()

    def tearDown(self):
        db.DB_PATH = self.old_path
        if self.old_token is None:
            os.environ.pop("HOOK_TOKEN", None)
        else:
            os.environ["HOOK_TOKEN"] = self.old_token
        super().tearDown()

    def post(self, body, token=TOKEN, **kwargs):
        return self.client.post("/hooks/ewi-approval", json=body,
                                headers={"X-Hook-Token": token}, **kwargs)


class TestGoodInput(HookTestCase):
    def test_returns_reference(self):
        response = self.post(GOOD)
        self.assertEqual(response.status_code, 200)
        today = date.today().strftime("%Y%m%d")
        self.assertEqual(response.get_json(), {"reference": f"EWI-{today}-0001", "duplicate": False})

    def test_references_count_up(self):
        self.post(GOOD)
        second = self.post({**GOOD, "submission_id": "row-3"}).get_json()["reference"]
        self.assertTrue(second.endswith("-0002"))

    def test_same_submission_twice_gives_same_reference(self):
        first = self.post(GOOD).get_json()
        again = self.post(GOOD).get_json()
        self.assertEqual(again, {"reference": first["reference"], "duplicate": True})
        with db.get_connection(self.db_path) as conn:
            count = conn.execute("SELECT COUNT(*) FROM ewi_approval").fetchone()[0]
        conn.close()
        self.assertEqual(count, 1, "fired twice, stored once")


class TestBadInput(HookTestCase):
    def assert_400(self, body, words):
        response = self.post(body)
        self.assertEqual(response.status_code, 400)
        self.assertIn(words, response.get_json()["error"])

    def test_missing_field(self):
        body = {k: v for k, v in GOOD.items() if k != "property_reference"}
        self.assert_400(body, "property_reference is required")

    def test_empty_body(self):
        response = self.client.post("/hooks/ewi-approval", data="",
                                    headers={"X-Hook-Token": TOKEN, "Content-Type": "application/json"})
        self.assertEqual(response.status_code, 400)

    def test_not_json(self):
        response = self.client.post("/hooks/ewi-approval", data="hello",
                                    headers={"X-Hook-Token": TOKEN})
        self.assertEqual(response.status_code, 400)

    def test_json_list_instead_of_object(self):
        self.assert_400([GOOD], "JSON object")

    def test_bad_property_reference(self):
        self.assert_400({**GOOD, "property_reference": "not a ref"}, "should look like")

    def test_very_long_value(self):
        self.assert_400({**GOOD, "proposed_finish": "x" * 5000}, "100 characters or fewer")

    def test_not_approved(self):
        self.assert_400({**GOOD, "contractor_approved": "No"}, "must approve")

    def test_approval_not_yes_or_no(self):
        self.assert_400({**GOOD, "homeowner_approved": "maybe"}, "Yes or No")

    def test_bad_input_stores_nothing(self):
        self.post({**GOOD, "proposed_finish": ""})
        with db.get_connection(self.db_path) as conn:
            count = conn.execute("SELECT COUNT(*) FROM ewi_approval").fetchone()[0]
        conn.close()
        self.assertEqual(count, 0)


class TestToken(HookTestCase):
    def test_wrong_token_refused(self):
        self.assertEqual(self.post(GOOD, token="wrong").status_code, 401)

    def test_switched_off_without_token_setting(self):
        os.environ.pop("HOOK_TOKEN")
        self.assertEqual(self.post(GOOD).status_code, 503)


if __name__ == "__main__":
    unittest.main()
