# Contributing

We welcome bug reports, documentation fixes, integration examples, and tests for the public data-quality tools.

1. Check existing issues before opening one. Include a minimal synthetic reproducer, expected and actual results, platform and Python version. Do not include real customer records, keys or internal company files.
2. Discuss significant API or behavior changes in an issue before implementing them.
3. Create a focused branch and keep unrelated changes out of the pull request. Include a regression test for bug fixes.
4. Run the relevant tests. For the CSV contract tool, run `python -m unittest discover -s csv_contract -p "test_*.py"` from the repository root.
5. Review the diff for private data, credentials, accidental generated files and unlicensed code. Identify any AI-assisted work and confirm that you reviewed and can explain it.
6. Describe the change, test commands and remaining limitations in the pull request. Respect review and do not open duplicate or automated bulk submissions.

Contributions are subject to the repository's MIT license. Only substantive, reviewed contributions are counted as evidence of public project activity.

For a possible security or privacy issue, follow [SECURITY.md](SECURITY.md) rather than posting sensitive details publicly.
