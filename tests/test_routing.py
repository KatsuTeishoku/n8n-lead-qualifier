import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app")))
import adapters
import routing
from store import Store


class RoutingTests(unittest.TestCase):
    def test_lifecycle_and_name_split(self):
        lead = {"name": "Maria Santos", "email": "Maria.Santos@Northwind.io", "company": "Northwind", "role": "VP Operations"}
        props = routing.hubspot_properties(lead, {"tier": "hot"})
        self.assertEqual(props["firstname"], "Maria")
        self.assertEqual(props["lastname"], "Santos")
        self.assertEqual(props["email"], "maria.santos@northwind.io")
        self.assertEqual(props["lifecyclestage"], "opportunity")
        self.assertEqual(props["hs_lead_status"], "OPEN")
        self.assertEqual(props["jobtitle"], "VP Operations")
        warm = routing.hubspot_properties(lead, {"tier": "warm"})
        cold = routing.hubspot_properties(lead, {"tier": "cold"})
        self.assertEqual(warm["lifecyclestage"], "lead")
        self.assertEqual(warm["hs_lead_status"], "NEW")
        self.assertEqual(cold["lifecyclestage"], "subscriber")
        self.assertEqual(cold["hs_lead_status"], "UNQUALIFIED")

    def test_single_name_and_empty_company_are_omitted(self):
        props = routing.hubspot_properties({"name": "Prince", "email": "p@ex.com", "company": "  ", "role": ""}, {"tier": "warm"})
        self.assertEqual(props["firstname"], "Prince")
        self.assertEqual(props["lastname"], "")
        self.assertNotIn("company", props)
        self.assertNotIn("jobtitle", props)

    def test_slack_only_for_hot_and_warm(self):
        self.assertTrue(routing.should_notify("hot"))
        self.assertTrue(routing.should_notify("warm"))
        self.assertFalse(routing.should_notify("cold"))
        text = routing.slack_text(
            {"name": "Maria Santos", "email": "maria@northwind.io", "company": "Northwind", "role": "VP", "budget_usd": 40000, "timeline": "this month", "need": "n8n"},
            {"tier": "hot", "score": 100, "source": "rubric", "review_required": False},
            "mock-1",
        )
        self.assertIn("[HOT] 100/100", text)
        self.assertIn("mock-1", text)
        self.assertNotIn("review required", text)

    def test_mock_upsert_updates_the_same_contact(self):
        os.environ.pop("HUBSPOT_TOKEN", None)
        db = Store(os.path.join(tempfile.mkdtemp(), "leads.db"))
        lead = {"name": "Maria Santos", "email": "maria.santos@northwind.io", "company": "Northwind", "role": "VP Operations"}
        accepted = {"tier": "hot", "score": 100, "source": "rubric", "review_required": False}
        first = adapters.upsert_contact(db, lead, accepted, ["Authority is decision."])
        second = adapters.upsert_contact(db, lead, accepted, ["Authority is decision."])
        self.assertEqual(first["action"], "created")
        self.assertEqual(second["action"], "updated")
        self.assertEqual(first["contact_id"], second["contact_id"])
        self.assertEqual(first["destination"], "mock")
        self.assertTrue(first["contact_id"].startswith("mock-"))

    def test_slack_url_must_be_the_official_hook_host(self):
        db = Store(os.path.join(tempfile.mkdtemp(), "leads.db"))
        lead = {"name": "Maria Santos", "email": "maria.santos@northwind.io"}
        accepted = {"tier": "hot", "score": 90, "source": "rubric", "review_required": False}
        for url in ("http://hooks.slack.com/services/T/B/x", "https://example.com/services/T/B/x", "https://127.0.0.1/latest/meta-data"):
            os.environ["SLACK_WEBHOOK_URL"] = url
            result = adapters.notify(db, lead, accepted, "mock-1")
            self.assertFalse(result["ok"], url)
            self.assertIn("hooks.slack.com", result["error"])
        os.environ.pop("SLACK_WEBHOOK_URL", None)

    def test_cold_is_stored_and_not_posted(self):
        os.environ.pop("SLACK_WEBHOOK_URL", None)
        db = Store(os.path.join(tempfile.mkdtemp(), "leads.db"))
        result = adapters.notify(db, {"name": "Alex Student", "email": "alex@gmail.com"}, {"tier": "cold", "score": 0, "source": "rubric"}, "mock-2")
        self.assertTrue(result["ok"])
        self.assertFalse(result["posted"])
        self.assertEqual(result["destination"], "skipped")
        self.assertEqual(db.stats()["slack_skipped"], 1)
        self.assertEqual(db.stats()["slack_posted"], 0)

    def test_hubspot_base_host_is_allowlisted(self):
        os.environ["HUBSPOT_TOKEN"] = "pat-unit-test-not-real"
        os.environ["HUBSPOT_BASE_URL"] = "https://evil.example/crm"
        db = Store(os.path.join(tempfile.mkdtemp(), "leads.db"))
        result = adapters.upsert_contact(
            db,
            {"name": "Maria Santos", "email": "maria.santos@northwind.io"},
            {"tier": "hot", "score": 90, "source": "rubric"},
            [],
        )
        self.assertFalse(result["ok"])
        self.assertIn("not allowed", result["error"])
        os.environ.pop("HUBSPOT_TOKEN", None)
        os.environ.pop("HUBSPOT_BASE_URL", None)


if __name__ == "__main__":
    unittest.main()
