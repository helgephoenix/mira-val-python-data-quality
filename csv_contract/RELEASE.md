# CSV Contract release procedure

Run from the repository root of a clean checkout of the intended public commit, using Python 3.12+ and a disposable virtual environment. Do not include private data or credentials in artifacts. Build tools may require network access; the installed validator does not.

1. Confirm the version in `pyproject.toml`, review `CHANGELOG.md`, and ensure CI is green for the exact commit. Remove the unreleased marker before tagging.
2. Run the source tests:

```sh
cd csv_contract
python -B -m unittest -v test_csv_contract test_cli
cd ..
```

3. From the repository root (where `pyproject.toml` and `LICENSE` reside), build into a new, empty directory. Do not build from inside `csv_contract/`.

```sh
python -m pip install build twine
python -m build --outdir release-dist
python -m twine check --strict release-dist/*
```

4. Inspect both archives for unintended files, including customer data, credentials and unrelated demos. Verify the MIT license is included. Install the generated wheel in a second clean virtual environment using `pip install --no-index --no-deps` followed by the exact wheel path. Also install the source archive in a separate disposable build environment to verify that it can produce a wheel; build dependencies may need network access. From outside the checkout, run `mira-csv-contract --help` and validate a synthetic CSV containing `id` and one data row with `--required id` (exit 0), then a CSV with an empty required value (exit 1). Confirm JSON reports contain no raw values.
5. Generate SHA-256 checksums for both distributions (for example `python -m hashlib` is not a CLI; use `sha256sum` on Linux or `Get-FileHash -Algorithm SHA256` in PowerShell). Record the exact commit, test results and hashes in release notes.
6. After verification, create the version tag on that commit and publish a GitHub Release with the wheel, source archive and checksums. Do not overwrite an existing tag or release; investigate mismatches first. Do not publish to PyPI without separate authorization.

A source version, passing CI or a draft release alone is not evidence of a published distribution. Verify the public release URL and downloadable assets after publication.
