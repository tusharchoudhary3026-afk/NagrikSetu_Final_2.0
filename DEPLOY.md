# Deployment hardening

## Streamlit Community Cloud

Community Cloud is the simplest host for this prototype. Select the GitHub repository,
`main`, and `app.py`, then provide secrets in the app's Secrets settings. Community
Cloud does not let this project install its own Caddy/nginx reverse proxy or set the
response headers below. Use only synthetic demo data there. Its local SQLite database
and uploaded photos are not a durable production datastore.

## VPS or container host

For durable demo deployments, use a Linux host with a DNS name and ports 80/443 open.
Set a unique `SITE_ADDRESS` and create a private `.env` from `.env.example`. Provide
fresh `NAGRIKSETU_AUTH_SECRET`, `SARVAM_API_KEY`, and (if photo uploads are enabled)
`NYAYAFLOW_ATTACHMENT_KEY` values. Never bake them into the image or commit `.env`.

```sh
docker compose up --build -d
docker compose logs -f app caddy
```

The app container runs as UID 10001, has a read-only root filesystem, and is reachable
only on the private Compose network. SQLite and encrypted uploads use named persistent
volumes outside any static web root. The raw Streamlit port is not published. Caddy
obtains and renews HTTPS certificates for `SITE_ADDRESS` and forwards Streamlit's
WebSocket traffic with long timeouts.

An nginx alternative is in `deploy/nginx.conf`. Replace the example hostname and
certificate paths, configure the app to bind to `127.0.0.1:8501`, and run nginx on the
same host. Nginx limits new `/_stcore/` HTTP requests and concurrent client connections.
Streamlit sends login messages through the same WebSocket endpoint, so the proxy cannot
separate login attempts by URL; database-backed login lockout remains the per-account
control. The Caddy image in Compose does not include a rate-limit module.

Both proxy examples set HSTS, `nosniff`, frame denial, referrer and permissions policies,
COOP, body-size limits, WebSocket proxying, and deny dotfiles and source/data extensions.
The CSP is **Report-Only** and intentionally permits inline/eval behavior Streamlit may
need. It has not been browser-console validated here and must not be described as an
enforced or tested CSP. Microphone access is allowed for this origin because the app
has a speech-input feature; camera, geolocation, and payment remain disabled.

After deployment, verify from an external client:

```sh
curl -sSI https://YOUR_HOST/
curl -sSI https://YOUR_HOST/core/auth.py
curl -sSI https://YOUR_HOST/.env
```

The first response should include the configured response headers; the latter two must
return 404. A successful curl header check does not replace browser testing of Streamlit
sign-in, WebSocket flows, accessibility, or authorization. This environment could not
start Docker or a live HTTPS host, so no live response-header claim is made.

## Required production work

This codebase still uses prototype authentication and SQLite. Real deployments need
real email/SMS verification, MFA and recovery flows, a managed persistent database,
backup/restore tests, secret rotation, and a privacy review. Do not use synthetic staff
accounts or the demo seed mechanism for real public-service operations.
