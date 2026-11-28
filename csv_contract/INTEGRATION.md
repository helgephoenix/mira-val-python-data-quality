# Integration examples

Use this tool as a structural gate before ingestion. It does not upload, modify or repair the input and does not certify data accuracy. All examples below use synthetic inputs.

## Local shell gate

Create `example.csv` containing:

```csv
id,email
1,example@example.org
```

After installation:

```sh
mira-csv-contract example.csv --required id --required email
```

Continue to a separate authorized import step only after exit code 0. Exit code 1 indicates validation failure, and 2 indicates an inaccessible input or CLI usage error. Handle other nonzero codes as execution failures.

## Python automation

```python
import subprocess
import json

result = subprocess.run(
    ["mira-csv-contract", "example.csv", "--required", "id"],
    capture_output=True, text=True, timeout=30, check=False,
)
if result.returncode != 0:
    raise RuntimeError("CSV gate failed; import stopped")
report = json.loads(result.stdout)
if report.get("valid") is not True:
    raise RuntimeError("Unexpected validation report")
# Proceed with a separately authorized import.
```

Catch timeout, missing executable and JSON decoding errors at the workflow boundary; fail closed. For a real workflow, choose a timeout appropriate to the file size. Do not pass a path supplied by an untrusted agent without checking authorization.

## Agent or low-code workflow

1. Receive an authorized local file path and the agreed required-column names.
2. Invoke the CLI in an isolated execution environment using an argument array, not a shell string assembled from untrusted text.
3. Branch on the exit code and report validity. Stop on any error.
4. Return aggregate issue counts only; do not place raw records or filesystem paths in public logs.

This is an integration pattern, not a tested MCP server or n8n node. Do not send data to a cloud tool unless explicitly authorized.
