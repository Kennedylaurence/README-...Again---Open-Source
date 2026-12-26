
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from readme_doctor import analyze_readme, main


COMPLETE_README = """\
# Example Project

## Project description

A simple example project.

## Installation

Install the project.

## Usage

Run the project.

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

    def write_readme(self, content, filename="README.md"):
        path = self.root / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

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

    def test_missing_project_description_fails(self):
        content = COMPLETE_README.replace(
            "## Project description\n\nA simple example project.\n\n",
            "",
        )
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_missing_installation_fails(self):
        content = COMPLETE_README.replace(
            "## Installation\n\nInstall the project.\n\n",
            "",
        )
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_missing_usage_fails(self):
        content = COMPLETE_README.replace(
            "## Usage\n\nRun the project.\n\n",
            "",
        )
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_missing_license_fails(self):
        content = COMPLETE_README.replace(
            "## License\n\nMIT License.\n\n",
            "",
        )
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_missing_contributing_fails(self):
        content = COMPLETE_README.replace(
            "## Contributing\n\nContributions are welcome.\n",
            "",
        )
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_missing_main_title_fails(self):
        content = COMPLETE_README.replace("# Example Project\n\n", "")
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_multiple_main_titles_fail(self):
        content = COMPLETE_README + "\n# Another title\n"
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_duplicate_headings_are_detected(self):
        content = COMPLETE_README + "\n## Installation\n"
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_heading_hierarchy_jump_is_detected(self):
        content = COMPLETE_README + "\n#### Deep heading\n"
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_valid_heading_hierarchy_passes(self):
        content = COMPLETE_README + "\n### Details\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_local_link_to_existing_file_passes(self):
        self.write_readme("Supporting file.", filename="docs/guide.md")
        content = COMPLETE_README + "\n[Guide](docs/guide.md)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_local_link_to_missing_file_fails(self):
        content = COMPLETE_README + "\n[Missing](docs/missing.md)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_local_image_to_existing_file_passes(self):
        self.write_readme("image", filename="images/example.png")
        content = COMPLETE_README + "\n![Example](images/example.png)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_local_image_to_missing_file_fails(self):
        content = COMPLETE_README + "\n![Missing](images/missing.png)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_external_links_are_not_checked_as_local_files(self):
        content = COMPLETE_README + "\n[Website](https://example.com)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_email_links_are_not_checked_as_local_files(self):
        content = COMPLETE_README + "\n[Email](mailto:test@example.com)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_anchor_links_are_not_checked_as_local_files(self):
        content = COMPLETE_README + "\n[Usage](#usage)\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_code_blocks_are_ignored(self):
        content = COMPLETE_README + """
```markdown
# Fake title
[Missing](does-not-exist.md)
```
"""
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_json_report_is_valid(self):
        path = self.write_readme(COMPLETE_README)
        result = subprocess.run(
            [sys.executable, "readme_doctor.py", str(path), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        data = json.loads(result.stdout)
        self.assertIn("summary", data)

    def test_strict_mode_returns_zero_for_valid_readme(self):
        path = self.write_readme(COMPLETE_README)
        result = subprocess.run(
            [sys.executable, "readme_doctor.py", str(path), "--strict"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)

    def test_strict_mode_returns_nonzero_for_invalid_readme(self):
        path = self.write_readme("# Incomplete\n")
        result = subprocess.run(
            [sys.executable, "readme_doctor.py", str(path), "--strict"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)

    def test_version_option(self):
        result = subprocess.run(
            [sys.executable, "readme_doctor.py", "--version"],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("2.2.0", result.stdout)

    def test_utf8_content_is_supported(self):
        content = COMPLETE_README + "\nÜber dieses Projekt: Dokumentation.\n"
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_empty_readme_fails(self):
        report = analyze_readme(self.write_readme(""))
        self.assertGreater(report["summary"]["failed"], 0)

    def test_readme_with_windows_line_endings_passes(self):
        content = COMPLETE_README.replace("\n", "\r\n")
        report = analyze_readme(self.write_readme(content))
        self.assertEqual(report["summary"]["failed"], 0)

    def test_report_contains_score(self):
        report = analyze_readme(self.write_readme(COMPLETE_README))
        self.assertIn("score", report["summary"])
        self.assertEqual(report["summary"]["score"], 100)

    def test_main_function_returns_success_for_valid_readme(self):
        path = self.write_readme(COMPLETE_README)
        result = main([str(path), "--strict"])
        self.assertEqual(result, 0)


if __name__ == "__main__":
    unittest.main()
