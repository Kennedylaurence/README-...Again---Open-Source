
# README...Again – Open Source

**Documentation quality checks for every repository.**

README...Again is a lightweight Python command-line tool that checks README files for common structural and technical documentation issues.

It helps developers maintain consistent documentation and integrate automated README quality checks into their development workflows.

## Project description

A README is often the first point of contact between a software project and its users. Missing information, broken local references, and inconsistent heading structures can make a project harder to understand and use.

README...Again helps identify these issues through deterministic checks that can be repeated locally or automatically in a CI workflow.

The tool is designed to be lightweight, transparent, and easy to integrate into existing Python projects.

## Latest report

The following screenshot shows README...Again version 2.2.0 running a successful documentation check.

![README...Again documentation report showing 9 passed checks and a completeness score of 100/100](IMG_2634.jpeg)

The displayed result is from the standard command-line mode:

```bash
python readme_doctor.py README.md
```

## Features

- Checks for a main project title.
- Checks for a project description.
- Checks for installation instructions.
- Checks for usage instructions.
- Checks for license information.
- Checks for contribution guidance.
- Detects Markdown heading hierarchy problems.
- Detects duplicate headings.
- Checks local links and image file references.
- Supports JSON output for machine-readable reports.
- Supports strict mode for CI pipelines.
- Uses Python's standard library without additional runtime dependencies.

## Requirements

- Python 3.11 or newer.
- No external Python packages are required.

## Installation

Clone the repository:

```bash
git clone https://github.com/Kennedylaurence/README-...Again---Open-Source.git
```

Navigate into the project directory:

```bash
cd README-...Again---Open-Source
```

No additional package installation is necessary.

## Usage

Run the README checker:

```bash
python readme_doctor.py README.md
```

Run the checks in strict mode:

```bash
python readme_doctor.py README.md --strict
```

Generate a JSON report:

```bash
python readme_doctor.py README.md --json
```

Display the tool version:

```bash
python readme_doctor.py --version
```

## GitHub Actions integration

README...Again includes a GitHub Actions workflow that automatically runs the automated tests and README quality checks.

This makes it possible to detect common documentation problems during repository development.

The strict mode can be used to make README quality checks part of a CI workflow.

## Automated tests

The project includes automated tests using Python's built-in `unittest` framework.

Run the test suite with:

```bash
python -m unittest discover -s tests -v
```

## Understanding the report

README...Again provides a report containing:

- Individual PASS or FAIL results.
- A summary of passed and failed checks.
- A total number of checks.
- A completeness score.

A score of 100/100 means that all checks implemented by the tool passed. It does not mean that the documentation is complete in every possible sense.

## Scope and limitations

README...Again focuses on structural and technical README checks.

It does not:

- Evaluate writing quality or readability.
- Verify whether technical claims are correct.
- Determine whether installation instructions actually work.
- Guarantee that external websites are reachable.
- Replace human documentation reviews.

Its purpose is to provide repeatable checks for common README issues, not to replace editorial or technical review.

## Contributing

Contributions, suggestions, bug reports, and improvements are welcome.

If you find a problem or have an idea for an improvement, please open a GitHub Issue.

Pull requests are welcome. Please run the automated tests before submitting changes.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
