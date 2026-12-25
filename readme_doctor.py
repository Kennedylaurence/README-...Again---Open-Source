
"""README...Again - Open Source

A lightweight tool for checking README documentation.
"""

import sys
from pathlib import Path

CHECKS = {
    "Project description": ["description", "about"],
    "Installation instructions": ["installation", "install"],
    "Usage instructions": ["usage", "example"],
    "License information": ["license", "licence"],
    "Contribution guidance": ["contributing", "contribute"],
}


def analyze_readme(file_path):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    content = path.read_text(encoding="utf-8").lower()

    results = {}

    for section, keywords in CHECKS.items():
        results[section] = any(
            keyword in content for keyword in keywords
        )

    passed = sum(results.values())
    total = len(results)
    score = round((passed / total) * 100)

    print("\nREADME...Again - Analysis")
    print("-" * 35)

    for section, found in results.items():
        status = "PASS" if found else "MISSING"
        print(f"{status}: {section}")

    print("-" * 35)
    print(f"Documentation score: {score}/100")

    return results


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python readme_doctor.py README.md")
        sys.exit(1)

    analyze_readme(sys.argv[1])
