
"""README...Again - Open Source

Deterministic checks for README documentation.

This tool uses only the Python standard library.
It checks document structure and local Markdown references.
It does not attempt to judge writing quality or verify external websites.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


VERSION = "2.1.1"

REQUIRED_SECTIONS = {
    "Project description": {
        "project description",
        "description",
        "about",
        "overview",
        "what this project does",
    },
    "Installation instructions": {
        "installation",
        "install",
        "getting started",
        "setup",
    },
    "Usage instructions": {
        "usage",
        "examples",
        "example",
        "how to use",
    },
    "License information": {
        "license",
        "licence",
        "licensing",
    },
    "Contribution guidance": {
        "contributing",
        "contribute",
        "contribution",
        "how to contribute",
    },
}

FENCE_PATTERN = re.compile(r"^ {0,3}(`{3,}|~{3,})")
ATX_HEADING_PATTERN = re.compile(
    r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*#*\s*$"
)
SETEXT_HEADING_PATTERN = re.compile(r"^ {0,3}(=+|-+)\s*$")

REFERENCE_DEFINITION_PATTERN = re.compile(
    r"^ {0,3}\[([^\]]+)\]:\s*(?:<([^>]+)>|(\S+))"
)

INLINE_LINK_PATTERN = re.compile(
    r"!?\[[^\]]*\]\(\s*(?:<([^>]+)>|((?:\\.|[^()\s])+))"
)

REFERENCE_LINK_PATTERN = re.compile(
    r"!?\[([^\]]+)\](?:\[([^\]]*)\])?"
)


def normalize_text(value: str) -> str:
    """Normalize text for heading comparisons."""
    value = value.strip().lower()
    value = re.sub(r"[`*_~]", "", value)
    value = re.sub(r"[^\w\s-]", "", value)
    value = re.sub(r"[-_]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def is_fence_line(line: str):
    """Return a Markdown code-fence match, if present."""
    return FENCE_PATTERN.match(line)


def extract_document(content: str):
    """Extract headings, link destinations and reference definitions.

    Fenced code blocks are ignored.
    """
    lines = content.splitlines()
    headings = []
    link_destinations = []
    reference_definitions = {}

    in_fence = False
    fence_character = None
    fence_length = 0
    previous_line = ""

    # First pass: collect reference definitions.
    for line_number, line in enumerate(lines, start=1):
        fence_match = is_fence_line(line)

        if fence_match:
            marker = fence_match.group(1)
            character = marker[0]
            length = len(marker)

            if not in_fence:
                in_fence = True
                fence_character = character
                fence_length = length
            elif character == fence_character and length >= fence_length:
                in_fence = False
                fence_character = None
                fence_length = 0

            continue

        if in_fence:
            continue

        definition = REFERENCE_DEFINITION_PATTERN.match(line)

        if definition:
            label = normalize_text(definition.group(1))
            destination = definition.group(2) or definition.group(3)
            reference_definitions[label] = (
                line_number,
                destination,
            )

    # Second pass: collect headings and links.
    in_fence = False
    fence_character = None
    fence_length = 0
    previous_line = ""

    for line_number, line in enumerate(lines, start=1):
        fence_match = is_fence_line(line)

        if fence_match:
            marker = fence_match.group(1)
            character = marker[0]
            length = len(marker)

            if not in_fence:
                in_fence = True
                fence_character = character
                fence_length = length
            elif character == fence_character and length >= fence_length:
                in_fence = False
                fence_character = None
                fence_length = 0

            previous_line = ""
            continue

        if in_fence:
            previous_line = ""
            continue

        if REFERENCE_DEFINITION_PATTERN.match(line):
            previous_line = ""
            continue

        heading_match = ATX_HEADING_PATTERN.match(line)

        if heading_match:
            headings.append({
                "level": len(heading_match.group(1)),
                "title": heading_match.group(2).strip(),
                "line": line_number,
            })
        else:
            setext_match = SETEXT_HEADING_PATTERN.match(line)

            if setext_match and previous_line.strip():
                headings.append({
                    "level": (
                        1 if setext_match.group(1).startswith("=") else 2
                    ),
                    "title": previous_line.strip(),
                    "line": line_number - 1,
                })

        cleaned_line = re.sub(r"`+.*?`+", "", line)

        for match in INLINE_LINK_PATTERN.finditer(cleaned_line):
            destination = match.group(1) or match.group(2)

            if destination:
                link_destinations.append(
                    (line_number, destination)
                )

        for match in REFERENCE_LINK_PATTERN.finditer(cleaned_line):
            label = match.group(2) or match.group(1)
            normalized_label = normalize_text(label)

            end = match.end()

            if (
                end < len(cleaned_line)
                and cleaned_line[end:end + 1] == "("
            ):
                continue

            if normalized_label in reference_definitions:
                continue

            link_destinations.append(
                (line_number, f"reference:{normalized_label}")
            )

        previous_line = line

    return headings, link_destinations, reference_definitions


def check_required_sections(headings: list) -> list:
    """Check that required sections exist as Markdown headings."""
    normalized_headings = {
        normalize_text(item["title"]) for item in headings
    }

    results = []

    for section, accepted_names in REQUIRED_SECTIONS.items():
        found = bool(normalized_headings.intersection(accepted_names))

        results.append({
            "check": section,
            "status": "PASS" if found else "FAIL",
            "message": (
                "A matching heading was found."
                if found
                else "No matching Markdown heading was found."
            ),
        })

    return results


def check_title(headings: list) -> dict:
    """Check whether the document contains exactly one H1 heading."""
    top_level = [
        item for item in headings if item["level"] == 1
    ]

    if len(top_level) == 1 and top_level[0]["title"].strip():
        return {
            "check": "Main project title",
            "status": "PASS",
            "message": "Exactly one H1 project title was found.",
        }

    if not top_level:
        message = "No H1 project title was found."
    else:
        message = (
            f"Found {len(top_level)} H1 headings; "
            "expected exactly one."
        )

    return {
        "check": "Main project title",
        "status": "FAIL",
        "message": message,
    }


def check_heading_hierarchy(headings: list) -> dict:
    """Detect heading-level jumps such as H1 directly to H3."""
    problems = []
    previous_level = 0

    for heading in headings:
        level = heading["level"]

        if previous_level and level > previous_level + 1:
            problems.append(
                f"Line {heading['line']}: heading jumps from "
                f"H{previous_level} to H{level}."
            )

        previous_level = level

    return {
        "check": "Markdown heading hierarchy",
        "status": "FAIL" if problems else "PASS",
        "message": (
            " ".join(problems)
            if problems
            else "No heading-level jumps were found."
        ),
    }


def check_duplicate_headings(headings: list) -> dict:
    """Report duplicate headings."""
    seen = {}
    duplicates = []

    for heading in headings:
        normalized = normalize_text(heading["title"])

        if normalized in seen:
            duplicates.append(
                f"Line {heading['line']}: duplicate heading "
                f"'{heading['title']}'."
            )
        else:
            seen[normalized] = heading["line"]

    return {
        "check": "Duplicate headings",
        "status": "FAIL" if duplicates else "PASS",
        "message": (
            " ".join(duplicates)
            if duplicates
            else "No duplicate headings were found."
        ),
    }


def check_local_links(
    readme_path: Path,
    destinations: list,
    reference_definitions: dict,
) -> dict:
    """Check whether local Markdown targets exist."""
    problems = []

    for line_number, original_destination in destinations:
        destination = original_destination

        if destination.startswith("reference:"):
            label = destination[len("reference:"):]
            definition = reference_definitions.get(label)

            if definition is None:
                problems.append(
                    f"Line {line_number}: undefined Markdown "
                    f"reference '{label}'."
                )
                continue

            _, destination = definition

        destination = destination.strip()

        if not destination:
            problems.append(
                f"Line {line_number}: empty link destination."
            )
            continue

        if destination.startswith("#"):
            continue

        parsed = urlsplit(destination)

        if parsed.scheme or parsed.netloc:
            continue

        if destination.startswith("//"):
            continue

        local_path = unquote(parsed.path)

        if not local_path:
            continue

        target = (
            readme_path.parent / local_path
        ).resolve()

        if not target.exists():
            problems.append(
                f"Line {line_number}: local target does not exist: "
                f"'{local_path}'."
            )

    return {
        "check": "Local links and image files",
        "status": "FAIL" if problems else "PASS",
        "message": (
            " ".join(problems)
            if problems
            else "All checked local targets exist."
        ),
    }


def analyze_readme(file_path: str | Path) -> dict:
    """Analyze a README and return a structured report."""
    path = Path(file_path).expanduser().resolve()

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not path.is_file():
        raise ValueError(f"Path is not a file: {path}")

    content = path.read_text(encoding="utf-8")

    if not content.strip():
        raise ValueError("README file is empty.")

    headings, destinations, definitions = extract_document(content)

    findings = [
        check_title(headings),
        *check_required_sections(headings),
        check_heading_hierarchy(headings),
        check_duplicate_headings(headings),
        check_local_links(path, destinations, definitions),
    ]

    passed = sum(
        item["status"] == "PASS" for item in findings
    )
    failed = sum(
        item["status"] == "FAIL" for item in findings
    )

    return {
        "tool": "README...Again",
        "version": VERSION,
        "file": str(path),
        "summary": {
            "passed": passed,
            "failed": failed,
            "total": len(findings),
        },
        "findings": findings,
    }


def print_report(report: dict) -> None:
    """Print a human-readable report."""
    print()
    print("README...Again - Documentation Report")
    print("=" * 48)
    print(f"File: {report['file']}")
    print(f"Version: {report['version']}")
    print("-" * 48)

    for item in report["findings"]:
        print(f"{item['status']}: {item['check']}")
        print(f"  {item['message']}")

    summary = report["summary"]

    print("-" * 48)
    print(
        f"Result: {summary['passed']} passed, "
        f"{summary['failed']} failed, "
        f"{summary['total']} total checks."
    )
    print()


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="readme-doctor",
        description=(
            "Check README structure and local Markdown references."
        ),
    )

    parser.add_argument(
        "file",
        nargs="?",
        default="README.md",
        help="README file to analyze (default: README.md).",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Output the report as JSON.",
    )

    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with status 1 if any check fails.",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {VERSION}",
    )

    return parser


def main() -> int:
    """Run the command-line application."""
    parser = build_parser()
    args = parser.parse_args()

    try:
        report = analyze_readme(args.file)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_report(report)

    if args.strict and report["summary"]["failed"] > 0:
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
