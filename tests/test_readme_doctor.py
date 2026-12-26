
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from readme_doctor import VERSION, analyze_readme, main


COMPLETE_README = """\
# Example Project

## Project description

A sample project.

## Installation

Install the project.

## Usage

Run the application.

## License

MIT License.

## Contributing

Contributions are welcome.
"""


class ReadmeDoctorTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)

    def write_readme(self, content):
        path = self.root / "README.md"
        path.write_text(content, encoding="utf-8")
        return path

    def finding(self, report, name):
        return next(
            item for item in report["findings"]
            if item["check"] == name
        )

    def test_complete_readme_passes(self):
        report = analyze_readme(self.write_readme(COMPLETE_README))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_repository_readme_passes(self):
        repository_root = Path(__file__).resolve().parents[1]
        repository_readme = repository_root / "README.md"

        report = analyze_readme(repository_readme)

        self.assertEqual(
            report["summary"]["failed"],
            0,
            msg=str(report["findings"]),
        )

    def test_missing_required_section_fails(self):
        content = COMPLETE_README.replace(
            "## Contributing\n\nContributions are welcome.\n",
            "",
        )
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Contribution guidance")["status"],
            "FAIL",
        )

    def test_missing_project_description_fails(self):
        content = COMPLETE_README.replace(
            "## Project description",
            "## Summary",
        )
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Project description")["status"],
            "FAIL",
        )

    def test_missing_main_title_fails(self):
        content = COMPLETE_README.replace("# Example Project\n", "")
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Main project title")["status"],
            "FAIL",
        )

    def test_multiple_main_titles_fail(self):
        report = analyze_readme(
            self.write_readme(COMPLETE_README + "\n# Another title\n")
        )
        self.assertEqual(
            self.finding(report, "Main project title")["status"],
            "FAIL",
        )

    def test_heading_level_jump_fails(self):
        report = analyze_readme(
            self.write_readme("# Project\n\n### Description\n")
        )
        self.assertEqual(
            self.finding(report, "Markdown heading hierarchy")["status"],
            "FAIL",
        )

    def test_correct_heading_hierarchy_passes(self):
        report = analyze_readme(
            self.write_readme(
                "# Project\n\n## Description\n\n### Details\n"
            )
        )
        self.assertEqual(
            self.finding(report, "Markdown heading hierarchy")["status"],
            "PASS",
        )

    def test_duplicate_heading_fails(self):
        report = analyze_readme(
            self.write_readme(COMPLETE_README + "\n## Installation\n")
        )
        self.assertEqual(
            self.finding(report, "Duplicate headings")["status"],
            "FAIL",
        )

    def test_duplicate_headings_are_case_insensitive(self):
        report = analyze_readme(
            self.write_readme(COMPLETE_README + "\n## installation\n")
        )
        self.assertEqual(
            self.finding(report, "Duplicate headings")["status"],
            "FAIL",
        )

    def test_headings_inside_code_fences_are_ignored(self):
        content = (
            COMPLETE_README
            + "\n```markdown\n"
            + "# Fake title\n"
            + "## Fake section\n"
            + "```\n"
        )
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Main project title")["status"],
            "PASS",
        )

    def test_fenced_code_links_are_ignored(self):
        content = (
            COMPLETE_README
            + "\n```markdown\n"
            + "[Missing](does-not-exist.md)\n"
            + "```\n"
        )
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Local links and image files")["status"],
            "PASS",
        )

    def test_setext_headings_are_detected(self):
        content = """\
Example Project
===============
Project description
-------------------

Installation
------------

Usage
-----

License
-------

Contributing
------------
"""
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_existing_local_file_passes(self):
        (self.root / "guide.md").write_text(
            "# Guide",
            encoding="utf-8",
        )
        content = COMPLETE_README + "\n[Guide](guide.md)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Local links and image files")["status"],
            "PASS",
        )

    def test_missing_local_file_fails(self):
        content = COMPLETE_README + "\n[Guide](missing.md)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Local links and image files")["status"],
            "FAIL",
        )

    def test_local_image_file_passes(self):
        (self.root / "image.png").write_bytes(b"test image")
        content = COMPLETE_README + "\n![Example](image.png)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Local links and image files")["status"],
            "PASS",
        )

    def test_missing_local_image_fails(self):
        content = COMPLETE_README + "\n![Example](missing.png)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Local links and image files")["status"],
            "FAIL",
        )

    def test_external_link_is_not_checked(self):
        content = COMPLETE_README + "\n[Website](https://example.com)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Local links and image files")["status"],
            "PASS",
        )

    def test_in_page_anchor_is_not_checked(self):
        content = COMPLETE_README + "\n[Top](#example-project)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Local links and image files")["status"],
            "PASS",
        )

    def test_missing_reference_definition_fails(self):
        content = COMPLETE_README + "\n[Documentation][missing-docs]\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Local links and image files")["status"],
            "FAIL",
        )

    def test_valid_reference_definition_passes(self):
        content = (
            COMPLETE_README
            + "\n[Documentation][docs]\n"
            + "\n[docs]: https://example.com/docs\n"
        )
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(
            self.finding(report, "Local links and image files")["status"],
            "PASS",
        )

    def test_empty_file_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze_readme(self.write_readme("   \n"))

    def test_missing_file_is_rejected(self):
        with self.assertRaises(FileNotFoundError):
            analyze_readme(self.root / "missing.md")

    def test_directory_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze_readme(self.root)

    def test_report_contains_version_and_summary(self):
        report = analyze_readme(self.write_readme(COMPLETE_README))
        self.assertEqual(report["tool"], "README...Again")
        self.assertEqual(report["version"], VERSION)
        self.assertIn("summary", report)
        self.assertIn("findings", report)

    def test_json_output_is_serializable(self):
        report = analyze_readme(self.write_readme(COMPLETE_README))
        decoded = json.loads(json.dumps(report))
        self.assertEqual(decoded["summary"]["failed"], 0)

    def test_strict_mode_returns_one_on_failed_check(self):
        path = self.write_readme("# Incomplete\n")
        with patch("sys.argv", ["readme-doctor", str(path), "--strict"]):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(), 1)

    def test_non_strict_mode_returns_zero_on_failed_check(self):
        path = self.write_readme("# Incomplete\n")
        with patch("sys.argv", ["readme-doctor", str(path)]):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(), 0)

    def test_json_cli_outputs_valid_json(self):
        path = self.write_readme(COMPLETE_README)
        output = io.StringIO()

        with patch("sys.argv", ["readme-doctor", str(path), "--json"]):
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(), 0)

        self.assertEqual(
            json.loads(output.getvalue())["version"],
            VERSION,
        )


if __name__ == "__main__":
    unittest.main()
