
# README...Again – Open Source

Make every open-source project easier to understand.

## Project description

README...Again is a free, open-source Python tool that checks README documentation for common structural issues and missing local references.

It provides deterministic checks and clear feedback to help developers and maintainers improve the completeness and structure of their project documentation.

## Features

- Checks for five common README sections
- Verifies that exactly one main project title exists
- Detects duplicate Markdown headings
- Checks Markdown heading hierarchy
- Checks local links and referenced image files
- Recognizes common Markdown reference links
- Calculates a simple documentation completeness score
- Supports human-readable and JSON reports
- Offers a strict mode for automated checks
- Runs locally using only the Python standard library
- Includes automated unit tests
- Supports integration with GitHub Actions

## Requirements

- Python 3.11 or newer
- No external Python dependencies

## Installation

Clone the repository:

```bash
git clone https://github.com/Kennedylaurence/README-...Again---Open-Source.git
```

Open the project directory:

```bash
cd README-...Again---Open-Source
```

## Usage

Analyze the README in the current directory:

```bash
python readme_doctor.py README.md
```

You can also specify another Markdown file:

```bash
python readme_doctor.py path/to/README.md
```

### Available options

Output the report as JSON:

```bash
python readme_doctor.py README.md --json
```

Enable strict mode. The program exits with status code `1` if any check fails:

```bash
python readme_doctor.py README.md --strict
```

Display the installed version:

```bash
python readme_doctor.py --version
```

## Checks

README...Again currently performs nine checks:

1. Main project title
2. Project description
3. Installation instructions
4. Usage instructions
5. License information
6. Contribution guidance
7. Markdown heading hierarchy
8. Duplicate headings
9. Local links and image files

## Documentation completeness score

The tool calculates a simple score based on the proportion of successful checks.

For example:

- 9 successful checks out of 9: 100/100
- 8 successful checks out of 9: 89/100
- 7 successful checks out of 9: 78/100

All checks currently have equal weight.

Important: This score is a basic structural completeness indicator. It does not measure writing quality, technical accuracy, accessibility, or the overall usefulness of documentation.

## Automated tests

Run the test suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

The tests cover required sections, heading structure, duplicate headings, local files, images, Markdown references, error handling, JSON output, strict mode, and the repository's own README.

## GitHub Actions

This repository includes GitHub Actions workflows for automated README checks and tests.

The automated tests run on Python 3.11 and 3.12. The strict README check runs independently, so a README failure does not prevent the test results from being reported.

## Limitations

README...Again is a lightweight Markdown checker, not a complete Markdown parser.

- External websites are not contacted or checked for availability.
- Complex or multiline Markdown link syntax may not be fully recognized.
- In-page anchors are not checked against actual heading IDs.
- The completeness score does not represent the quality of the written content.

## Contributing

Contributions, bug reports, and suggestions are welcome.

To contribute:

1. Fork the repository.
2. Create a branch for your changes.
3. Make your improvements.
4. Run the automated tests.
5. Open a pull request describing your changes.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
