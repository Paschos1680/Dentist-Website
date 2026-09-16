# Validation — 2026-09-16

- 25 automated server tests passed in the project's isolated Python environment.
- Waitress `serve.py` started successfully and `/health` returned HTTP 200.
- Chromium browser checks passed at 1440, 768, 390 and 320 px widths with no horizontal page overflow.
- All five public pages and local assets loaded without browser errors before deliberately testing the SMTP failure case.
- Mobile navigation, Escape dismissal, page navigation and FAQ toggling passed.
- Callback success and SMTP failure states passed using mocked transport. Failed requests retain user input and allow retry.
- Navigation and form submission passed with JavaScript disabled.
- Desktop and mobile homepage screenshots were visually inspected.
- Standalone `preview.html` passed a Chromium `file://` test with network disabled: all embedded assets, five pages, FAQ, contact anchors, mobile navigation and reload worked. No HTTP requests were made.

Not exercised: Docker image build, live DNS/HTTPS provisioning, or real SMTP inbox delivery. These require the target deployment environment / credentials. The local screenshots and test artifacts are excluded from the source ZIP.
