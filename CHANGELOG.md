# Changelog

## 0.1.1 (unreleased)

- Optimize required-column lookup for wide CSV schemas ([#2](https://github.com/helgephoenix/mira-val-python-data-quality/pull/2)).
- Add regression coverage for streaming 100,000 synthetic records and detecting late validation errors ([#3](https://github.com/helgephoenix/mira-val-python-data-quality/pull/3)).
- Add a Python allocation regression check using tracemalloc with a 2 MiB threshold for the synthetic test scenario ([#4](https://github.com/helgephoenix/mira-val-python-data-quality/pull/4)). This is not a guarantee of total process memory usage.

## 0.1.0

- Initial package metadata and command-line entry point for offline CSV contract validation.
