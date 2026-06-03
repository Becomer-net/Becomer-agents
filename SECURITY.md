# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in becomer-agents, please email **security@becomer.net** instead of using the public issue tracker.

Please include:

- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Your suggested fix (if any)

We will acknowledge your report within 48 hours and work with you on a responsible disclosure timeline.

## Supported Versions

| Version | Status | Support Until |
|---------|--------|---------------|
| 0.1.x   | Alpha  | Current       |

## Security Best Practices

When using becomer-agents:

1. **Keep your API key secure** — Never commit it to version control
2. **Use environment variables** — Store `BECOMER_API_KEY` as an env var
3. **Enable 2FA** — For your GitHub and PyPI accounts
4. **Monitor dependencies** — Keep `becomer` and other packages updated
5. **Review access logs** — Check BECOMER API audit logs regularly

## Security Updates

We release security patches for critical vulnerabilities as soon as available. Subscribe to releases to stay informed.
