
"""README...Again - Open Source.

Deterministic checks for README structure and local Markdown references.
Uses only the Python standard library. External URLs are not requested or
checked. This is a lightweight checker, not a complete Markdown parser.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

VERSION = "2.2.0"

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

FENCE_OPEN_PATTERN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
ATX_HEADING_PATTERN = re.compile(
    r"^ {0,3}(#{1,6})(?:[ \t]+|$)(.*?)\s*$"
)
SETEXT_HEADING_PATTERN = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
REFERENCE_DEFINITION_PATTERN = re.compile(
    r"^ {0,3}\[([^\]]+)\]:[ \t]*(?:<([^>]+)>|(\S+))"
)
INLINE_LINK_PATTERN = re.compile(
    r"!? \[[^\]]*\] \([ \t]*(?:<([^>]+)>|((?:\\.|[^()\s])+))"
    .replace(" ", "")
)
REFERENCE_USE_PATTERN = re.compile(
    r"!? \[([^\]]+)\](?:\[([^\]]*)\])?"
    .replace(" ", "")
)


def normalize_text(value: str) -> str:
    """Normalize heading/reference labels for comparisons."""
    value = value.strip().lower()
    value = re.sub(r"[`*_~]", "", value)
    value = re.sub(r"[^\w\s-]", "", value)
    value = re.sub(r"[-_]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def _fence_match(line: str):
    """Return a Markdown fence marker match, if present."""
    return FENCE_OPEN_PATTERN.match(line)


def extract_document(
    content: str,
) -> tuple[list[dict], list[tuple[int, str]], dict]:
    """Extract headings, link destinations and reference definitions.

    Fenced code blocks and inline code spans are ignored. This supports
    common Markdown syntax rather than implementing the full specification.
    """
    lines = content.splitlines()
    headings: list[dict] = []
    link_destinations: list[tuple[int, str]] = []
    reference_definitions: dict[str, tuple[int, str]] = {}
    definition_lines: set[int] = set()

    # Collect definitions first, so links can refer to definitions below.
    in_fence = False
    fence_character = ""
    fence_length = 0

    for line_number, line in enumerate(lines, start=1):
        match = _fence_match(line)

        if in_fence:
            if match:
                marker = match.group(1)
                remainder = match.group(2)

                if (
                    marker[0] == fence_character
                    and len(marker) >= fence_length
                    and not remainder.strip()
                ):
                    in_fence = False
                    fence_character = ""
                    fence_length = 0
            continue

        if match:
            marker = match.group(1)
            in_fence = True
            fence_character = marker[0]
            fence_length = len(marker)
            continue

        definition = REFERENCE_DEFINITION_PATTERN.match(line)
        if definition:
            label = normalize_text(definition.group(1))
            destination = (
                definition.group(2) or definition.group(3) or ""
            )
            reference_definitions[label] = (
                line_number,
                destination,
            )
            definition_lines.add(line_number)

    # Parse headings and links, excluding fenced blocks and definitions.
    in_fence = False
    fence_character = ""
    fence_length = 0
    previous_plain_line: str | None = None

    for line_number, line in enumerate(lines, start=1):
        match = _fence_match(line)

        if in_fence:
            if match:
                marker = match.group(1)
                remainder = match.group(2)

                if (
                    marker[0] == fence_character
                    and len(marker) >= fence_length
                    and not remainder.strip()
                ):
                    in_fence = False
                    fence_character = ""
                    fence_length = 0

            previous_plain_line = None
            continue

        if match:
            marker = match.group(1)
            in_fence = True
            fence_character = marker[0]
            fence_length = len(marker)
            previous_plain_line = None
            continue

        if line_number in definition_lines:
            previous_plain_line = None
            continue

        heading_match = ATX_HEADING_PATTERN.match(line)

        if heading_match:
            title = re.sub(
                r"[ \t]+#+[ \t]*$",
                "",
                heading_match.group(2),
            ).strip()

            if title:
                headings.append({
                    "level": len(heading_match.group(1)),
                    "title": title,
                    "line": line_number,
                })

            previous_plain_line = None

        else:
            setext_match = SETEXT_HEADING_PATTERN.match(line)

            if setext_match and previous_plain_line:
                headings.append({
                    "level": (
                        1
                        if setext_match.group(1).startswith("=")
                        else 2
                    ),
                    "title": previous_plain_line.strip(),
                    "line": line_number - 1,
                })
                previous_plain_line = None
            else:
                previous_plain_line = (
                    line if line.strip() else None
                )

        # Remove inline code spans before searching for links.
        cleaned_line = re.sub(r"(`+).*?\1", "", line)

        # Find inline links/images and mask them to avoid double parsing.
        masked = list(cleaned_line)

        for link_match in INLINE_LINK_PATTERN.finditer(cleaned_line):
            destination = (
                link_match.group(1) or link_match.group(2)
            )

            if destination:
                link_destinations.append((
                    line_number,
                    destination.replace(r"\)", ")"),
                ))

            for index in range(
                link_match.start(),
                link_match.end(),
            ):
                masked[index] = " "

        remaining = "".join(masked)

        for reference_match in REFERENCE_USE_PATTERN.finditer(
            remaining
        ):
            text_label = reference_match.group(1)
            explicit_label = reference_match.group(2)

            if explicit_label is not None:
                label = explicit_label or text_label
                link_destinations.append((
                    line_number,
                    f"reference:{normalize_text(label)}",
                ))
            else:
                # A shortcut reference is a link only if defined.
                label = normalize_text(text_label)

                if label in reference_definitions:
                    link_destinations.append((
                        line_number,
                        f"reference:{label}",
                    ))

    return headings, link_destinations, reference_definitions


def check_required_sections(headings: list[dict]) -> list[dict]:
    """Check that all required Markdown sections exist."""
    normalized_headings = {
        normalize_text(item["title"]) for item in headings
    }

    results = []

    for section, accepted_names in REQUIRED_SECTIONS.items():
        found = bool(
            normalized_headings.intersection(accepted_names)
        )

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


def check_title(headings: list[dict]) -> dict:
    """Check whether exactly one top-level heading exists."""
    top_level = [
        item for item in headings if item["level"] == 1
    ]

    if len(top_level) == 1 and top_level[0]["title"].strip():
        status = "PASS"
        message = "Exactly one H1 project title was found."
    elif not top_level:
        status = "FAIL"
        message = "No H1 project title was found."
    else:
        status = "FAIL"
        message = (
            f"Found {len(top_level)} H1 headings; "
            "expected exactly one."
        )

    return {
        "check": "Main project title",
        "status": status,
        "message": message,
    }


def check_heading_hierarchy(headings: list[dict]) -> dict:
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


def check_duplicate_headings(headings: list[dict]) -> dict:
    """Report headings with duplicate normalized text."""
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
    destinations: list[tuple[int, str]],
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

        parsed = urlsplit(destination)

        # External URLs and mailto links are not checked.
        if parsed.scheme or parsed.netloc:
            continue

        local_path = unquote(parsed.path)

        if not local_path:
            continue

        # Treat leading-slash paths as relative to the README directory.
        local_path = local_path.lstrip("/")
        target = (readme_path.parent / local_path).resolve()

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

    content = path.read_text(encoding="utf-8-sig")

    if not content.strip():
        raise ValueError("README file is empty.")

    headings, destinations, definitions = extract_document(
        content
    )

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
    failed = len(findings) - passed
    total = len(findings)
    score = round((passed / total) * 100) if total else 0

    return {
        "tool": "README...Again",
        "version": VERSION,
        "file": str(path),
        "summary": {
            "passed": passed,
            "failed": failed,
            "total": total,
            "score": score,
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
    print(f"Completeness score: {summary['score']}/100")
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
    args = build_parser().parse_args()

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
