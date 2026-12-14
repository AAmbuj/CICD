#!/usr/bin/env python3
"""Reduce a Trivy JSON report to dashboard fields without secret matches or snippets."""

import json
import pathlib
import sys


def sanitize_finding(category: str, finding: dict) -> dict:
    common = {
        "Severity": finding.get("Severity", "UNKNOWN"),
        "Title": finding.get("Title", ""),
        "PrimaryURL": finding.get("PrimaryURL", ""),
    }
    if category == "Vulnerabilities":
        common.update({
            "VulnerabilityID": finding.get("VulnerabilityID", ""),
            "PkgName": finding.get("PkgName", ""),
            "InstalledVersion": finding.get("InstalledVersion", ""),
            "FixedVersion": finding.get("FixedVersion", ""),
        })
    elif category == "Secrets":
        common.update({
            "RuleID": finding.get("RuleID", ""),
            "Category": finding.get("Category", ""),
        })
    else:
        common.update({
            "ID": finding.get("ID", ""),
            "Type": finding.get("Type", ""),
        })
    return common


def sanitize_report(source: pathlib.Path, output: pathlib.Path) -> None:
    report = {"reportAvailable": source.is_file(), "Results": []}
    if source.is_file():
        raw = json.loads(source.read_text(encoding="utf-8"))
        for result in raw.get("Results") or []:
            clean_result = {"Target": result.get("Target", "")}
            for category in ("Vulnerabilities", "Misconfigurations", "Secrets"):
                findings = result.get(category)
                if findings:
                    clean_result[category] = [
                        sanitize_finding(category, finding) for finding in findings
                    ]
            report["Results"].append(clean_result)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: sanitize_trivy_report.py INPUT_JSON OUTPUT_JSON")
    sanitize_report(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
