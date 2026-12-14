import json
import pathlib
import tempfile
import unittest

from quality.dashboard.generate_dashboard import (
    load_codeql_sarif,
    load_safety_report,
    render_dashboard,
)
from quality.dashboard.sanitize_trivy_report import sanitize_report


class DashboardInputTest(unittest.TestCase):
    def test_sarif_security_severity_and_locations_are_loaded(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            report = pathlib.Path(temp_dir) / "security.sarif"
            report.write_text(json.dumps({
                "runs": [{
                    "tool": {"driver": {"rules": [{
                        "id": "example.rule",
                        "properties": {"security-severity": "8.2"},
                        "shortDescription": {"text": "Example rule"},
                    }]}},
                    "results": [{
                        "ruleId": "example.rule",
                        "message": {"text": "Unsafe operation"},
                        "locations": [{"physicalLocation": {
                            "artifactLocation": {"uri": "src/example.cc"},
                            "region": {"startLine": 12},
                        }}],
                    }],
                }],
            }), encoding="utf-8")

            findings, available = load_codeql_sarif(pathlib.Path(temp_dir))

        self.assertTrue(available)
        self.assertEqual(findings[0]["severity"], "high")
        self.assertEqual(findings[0]["path"], "src/example.cc")
        self.assertEqual(findings[0]["start_line"], "12")

    def test_safety_report_is_sanitized_before_dashboard_parsing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source = pathlib.Path(temp_dir) / "trivy.json"
            safe_report = pathlib.Path(temp_dir) / "dashboard.json"
            source.write_text(json.dumps({"Results": [{
                "Target": "requirements.txt",
                "Secrets": [{
                    "RuleID": "generic-api-key",
                    "Severity": "HIGH",
                    "Title": "Generic API Key",
                    "Match": "must-not-be-published",
                }],
            }]}), encoding="utf-8")
            sanitize_report(source, safe_report)
            sanitized = safe_report.read_text(encoding="utf-8")
            findings, available = load_safety_report(safe_report)

        self.assertTrue(available)
        self.assertNotIn("must-not-be-published", sanitized)
        self.assertEqual(findings[0]["category"], "Secret")
        self.assertEqual(findings[0]["severity"], "high")

    def test_dashboard_renders_nightly_job_status_and_safety_data(self):
        html = render_dashboard(
            [],
            False,
            [],
            False,
            {},
            [],
            [{
                "category": "Vulnerability",
                "severity": "high",
                "id": "CVE-2026-1234",
                "title": "Example vulnerability",
                "target": "requirements.txt",
                "package": "example",
                "version": "1.0",
                "fixed_version": "1.1",
                "url": "",
            }],
            True,
            {"Safety Sentinel": "failure", "Test Suite": "success"},
            [],
            "2026-12-14 00:00 UTC",
        )

        self.assertIn("Safety Sentinel", html)
        self.assertIn("CVE-2026-1234", html)
        self.assertIn("failure", html)
        self.assertIn("Test Suite", html)


if __name__ == "__main__":
    unittest.main()
