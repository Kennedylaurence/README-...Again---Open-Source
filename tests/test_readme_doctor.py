

import json
import tempfile
import unittest
from pathlib import Path

from readme_doctor import analyze_readme


COMPLETE_README = """# Example Project

## Description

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
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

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
        path = self.write_readme(COMPLETE_README)
        report = analyze_readme(path)

        self.assertEqual(report["summary"]["failed"], 0)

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

    def test_missing_main_title_fails(self):
        content = COMPLETE_README.replace("# Example Project\n", "")
        report = analyze_readme(self.write_readme(content))

        self.assertEqual(
            self.finding(report, "Main project title")["status"],
            "FAIL",
        )

    def test_multiple_main_titles_fail(self):
        content = COMPLETE_README + "\n# Another title\n"
        report = analyze_readme(self.write_readme(content))

        self.assertEqual(
            self.finding(report, "Main project title")["status"],
            "FAIL",
        )

    def test_heading_level_jump_fails(self):
        content = "# Project\n\n### Description\n"
        report = analyze_readme(self.write_readme(content))

        self.assertEqual(
            self.finding(report, "Markdown heading hierarchy")["status"],
            "FAIL",
        )

    def test_duplicate_heading_fails(self):
        content = COMPLETE_README + "\n## Installation\n"
        report = analyze_readme(self.write_readme(content))

        self.assertEqual(
            self.finding(report, "Duplicate headings")["status"],
            "FAIL",
        )

    def test_existing_local_file_passes(self):
        (self.root / "guide.md").write_text(
            "# Guide", encoding="utf-8"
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

    def test_external_link_is_not_checked(self):
        content = COMPLETE_README + "\n[Website](https://example.com)\n"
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

    def test_links_inside_code_fences_are_ignored(self):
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

    def test_empty_file_is_rejected(self):
        path = self.write_readme("   \n")

        with self.assertRaises(ValueError):
            analyze_readme(path)

    def test_missing_file_is_rejected(self):
        with self.assertRaises(FileNotFoundError):
            analyze_readme(self.root / "missing.md")

    def test_directory_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze_readme(self.root)

    def test_report_contains_version_and_summary(self):
        report = analyze_readme(self.write_readme(COMPLETE_README))

        self.assertEqual(report["tool"], "README...Again")
        self.assertIn("version", report)
        self.assertIn("summary", report)
        self.assertIn("findings", report)

    def test_json_output_is_valid(self):
        report = analyze_readme(self.write_readme(COMPLETE_README))
        encoded = json.dumps(report)
        decoded = json.loads(encoded)

        self.assertEqual(decoded["summary"]["failed"], 0)


if __name__ == "__main__":
    unittest.main()
