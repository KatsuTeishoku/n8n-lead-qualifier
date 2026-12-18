import json
import os
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WF = os.path.join(ROOT, "workflows", "lead-qualifier-n8n-workflow.json")


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(WF, encoding="utf-8") as handle:
            cls.wf = json.load(handle)

    def test_graph_is_closed_and_has_no_secrets(self):
        names = [node["name"] for node in self.wf["nodes"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(self.wf["id"], "leadqual0000001")
        webhook = next(node for node in self.wf["nodes"] if node["name"] == "Webhook: New Lead")
        self.assertEqual(webhook["parameters"]["path"], "lead-qualify")
        for source, spec in self.wf["connections"].items():
            self.assertIn(source, names)
            for output in spec["main"]:
                for link in output:
                    self.assertIn(link["node"], names)
        blob = json.dumps(self.wf)
        self.assertNotIn("hooks.slack.com/services/", blob)
        self.assertNotIn("pat-", blob)
        self.assertIn("http://lead-app:8096/api/qualify", blob)
        self.assertIn("HTTP: HubSpot archive (cold)", blob)
        self.assertNotIn("HTTP: Slack", self.wf["connections"]["HTTP: HubSpot archive (cold)"]["main"][0][0]["node"])


if __name__ == "__main__":
    unittest.main()
