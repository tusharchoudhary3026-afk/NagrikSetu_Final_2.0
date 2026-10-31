# Security notes

NagrikSetu is a synthetic civic-grievance prototype, not an official municipal service.
The app uses server-side account/role checks, normalized email identifiers, salted
bcrypt or scrypt password hashes, login and verification-code throttling, scoped staff
access, encrypted photo files, and an append-only decision ledger. These controls do not
make the prototype production-ready.

## Known limits

- Email/SMS delivery is simulated in demo mode. There is no real verification, MFA, or
  password reset provider.
- Demo mode is enabled by default for local evaluation. Use only fictional test users.
- Authentication is prototype-level; a fixed process secret is no longer used, but
  production must set a stable random `NAGRIKSETU_AUTH_SECRET`.
- SQLite is not encrypted at rest. Photo encryption depends on retaining the external
  `NYAYAFLOW_ATTACHMENT_KEY` backup.
- Login lockout and request limits are database-backed and intended for a single app
  instance; distributed deployments need shared rate-limiting/session controls.
- Streamlit Community Cloud does not allow this app to set custom HTTP response headers.
- The deployment CSP remains Report-Only until tested against a real browser session.
- Local sample data is synthetic; do not import real citizen complaint data into this
  public prototype without a privacy/security review and durable storage design.

## Secret handling and rotation

Keep credentials in environment variables or the hosting platform's secret store, not
in source files or Git. If a key has ever been pasted into chat, committed, or exposed,
revoke it at its provider and create a replacement. Changing or deleting the source copy
does not revoke the credential or remove it from Git history. Rotate OAuth credentials,
`NAGRIKSETU_AUTH_SECRET`, `SARVAM_API_KEY`, and `NYAYAFLOW_ATTACHMENT_KEY` separately;
preserve the attachment key backup or previously stored encrypted photos become unreadable.

## Reporting

Report suspected vulnerabilities privately to the repository owner. Do not include live
credentials or real complaint data in issues, screenshots, or public pull requests.
