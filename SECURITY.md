# Security Policy (v132)

This is a paper-only research system. No live trading, no real funds, no private keys required.

## Reporting
If you discover a security issue in the research codebase, please open a private issue or contact the maintainer.

## Key Practices
- Never commit secrets. All outputs are redacted.
- Rotate any demo HMAC keys immediately in production-like research.
- Use environment variables or vaults for any credentials.
- Principle of least privilege.

See docs/ARCHITECTURE.md for full zero-trust design.
