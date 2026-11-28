# Security and privacy

This repository contains offline tools and synthetic examples, not a hosted service. The CSV validator does not transmit data and is designed to return aggregate issue counts, not raw cell values. The other examples have their own documented limitations.

## Reporting

Please use GitHub's private vulnerability reporting feature if enabled for this repository. If unavailable, contact the maintainer privately using the contact information in the project README, with a brief non-sensitive description first. Do not publish credentials, live customer data, exploit details, or production configuration in an issue.

Include the affected version or commit, minimal synthetic steps to reproduce, expected behavior and potential impact. We cannot promise a response or resolution deadline.

## Safe operation

- Run tools against files you have permission to process, preferably in an isolated environment.
- Review output and exit codes before automated import or migration.
- Structural CSV validation does not prove that the data is accurate, authorized or safe for downstream use.
- Do not put real datasets in test fixtures, issue attachments, commits or public logs.
- Audit dependencies and deployment settings separately when integrating these tools into production.

The current project is an early-stage open-source effort. Do not assume any release has undergone independent security certification.
