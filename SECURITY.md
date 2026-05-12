# Security Policy

## Supported Versions

Security fixes are currently provided for the latest minor release on the `main` branch.

| Version | Supported |
|---------|-----------|
| 1.2.x   | Yes       |
| < 1.2   | No        |

## Reporting a Vulnerability

Please do not open public issues for sensitive vulnerabilities.

1. Send details privately to the maintainers through your preferred private channel.
2. Include reproduction steps, impact, and potential fix ideas if available.
3. Expect an initial response within 7 days.

## Handling Secrets

- Never commit `.env` or real tokens.
- Rotate Strava tokens immediately if exposed.
- Remove sensitive logs before sharing issues.
