# odo.gr — Konstantinos Paschos dental practice

A complete Greek-language website for the actual practice at odo.gr. Flask serves real pages; Waitress runs the production server. CSS, JavaScript, photographs and fonts are local assets. No Node.js, CDN, database or frontend build is required.

## Open the preview without installing anything

Download `preview.html` and double-click it to open it in Chrome, Edge, Firefox or Safari. You can send that single file to someone on another computer. It includes all five pages, styling, JavaScript, images and fonts, and needs no server or internet connection to display. On GitHub, open the file and select **Download raw file**; GitHub's code view does not render the website.

Navigation, FAQ and responsive layout work in the preview. Phone, email and Google Maps links open the corresponding external apps/services. Appointment requests use direct phone/email links; the server-backed form requires the full project and SMTP configuration. This preview does not publish the site or create a public web address.

After changing the website, regenerate the preview with `.venv\Scripts\python.exe build_preview.py` (Windows) or `.venv/bin/python build_preview.py` (macOS/Linux).

With the browser test dependencies installed, run `.venv\Scripts\python.exe tests\preview_check.py` to verify the file offline.

## Start locally (Windows)

Requires Python 3.11 or newer. From this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe serve.py
```

Open **http://127.0.0.1:5000**. If `.venv` is already installed, only the last command is needed. The site works immediately with the practice's phone, email and directions links.

macOS / Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/python serve.py
```

## Pages and behavior

- `/`: introduction, dentist profile link, first-visit information, FAQ and appointment links.
- `/dentist/`: biography and qualifications from the original site.
- `/practice/`: actual clinic photograph and access information.
- `/contact/`: phone, mobile, email, maps and an optional callback request form.
- `/privacy/`: description of the implemented data handling.
- `/health`, `/robots.txt`, `/sitemap.xml`: operational and search-engine endpoints.
- Original `index.files/Page*.htm` addresses redirect permanently to their replacements.

Includes mobile navigation, keyboard support, visible focus states, reduced-motion support, native FAQ accordions, descriptive metadata, social previews, canonical URLs and custom error pages. Pages and form submission work without JavaScript. No fabricated reviews, opening hours, prices or treatment specialties are included.

## Enable appointment requests

Set the following in `.env`, using an email account / SMTP provider you control:

```dotenv
SMTP_HOST=smtp.your-provider.example
SMTP_PORT=587
SMTP_SSL=false
SMTP_USER=your-account
SMTP_PASSWORD=your-app-password
MAIL_FROM=website@your-verified-domain.example
MAIL_TO=pascos@otenet.gr
```

The values above are configuration examples, not working credentials. Use port 465 with `SMTP_SSL=true` for providers requiring implicit TLS. Port 587 uses mandatory STARTTLS with certificate verification. `MAIL_FROM` must be a sender approved by your provider. Configure SPF/DKIM according to that provider.

The form becomes visible when `SMTP_HOST` and `MAIL_FROM` are supplied. Without them, visitors see direct phone/email options. The form collects only name, phone, preferred callback period and consent. It does not accept medical history or files. The practice receives an email; no patient database is created. A success page appears only after the SMTP server accepts the message. SMTP acceptance cannot guarantee final inbox delivery: check the recipient mailbox during launch testing.

Requests have server-side validation, a session CSRF token, a honeypot, an 8 KB body limit and a limit of five attempts per direct client IP within ten minutes. The in-memory rate limit is suitable for one application process; configure a shared limit at the gateway if scaling to multiple instances. Behind a reverse proxy, the app deliberately uses the direct peer address, so the limit may be shared across visitors. Configure trusted client IP forwarding at the server or gateway for a high-traffic deployment; never blindly trust incoming `X-Forwarded-For` headers. No form contents are written to application logs.

## Launch with Docker

1. Copy `.env.example` to `.env` and configure the hostname and email if needed.
2. Generate a secret with `python -c "import secrets; print(secrets.token_hex(32))"` and paste it into `SECRET_KEY`.
3. Set `APP_ENV=production` and `SITE_URL=https://odo.gr`.
4. Run `docker compose up -d --build`.
5. Put an HTTPS reverse proxy in front of `127.0.0.1:5000`. The supplied `Caddyfile` works with Caddy installed on the host; point `odo.gr` and `www.odo.gr` DNS to the server and allow ports 80/443.
6. Verify `/health`, contact links, mobile navigation, legacy redirects and a real email request over HTTPS.

The container runs as a non-root user and has a health check. Port 5000 is bound to loopback only. Production refuses to start without a secret of at least 32 characters, and sets Secure session cookies. Therefore use HTTPS to test the production contact form. Keep `.env` out of source control; it is also excluded from the image. Restart after environment changes.

Alternatively run `python serve.py` on a Python-capable host behind HTTPS. This project needs a Python process or Docker hosting; uploading the templates to HTML-only hosting will not run the application.

The project is prepared for deployment; no hosting account, DNS changes or live publication have been performed. A public launch still needs hosting/domain access. SMTP credentials are needed only for the callback form. The original site supplied no current opening hours; the website asks visitors to telephone for availability.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

The tests exercise routes, local assets, form validation, CSRF, honeypot, throttling, SMTP TLS, email failure handling, output escaping and original-page redirects. No real patient emails are sent by tests.

Browser checks:

```powershell
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests\browser_check.py
```

The browser script starts its own temporary local server and checks desktop/mobile layouts, navigation, FAQ behavior, no-JavaScript fallback, successful and failed form submission with mocked email transport. Screenshots are written to `artifacts/`.

## Project layout

```text
app.py                  Routes, security headers, validation and SMTP delivery
serve.py                Production Waitress entry point
templates/              Shared layout and individual Greek pages
static/style.css        Responsive design
static/app.js           Mobile navigation and form feedback
static/images/          Original practice photos and decorative hero image
static/fonts/           Local font subsets and their licenses
tests/                  Server and browser checks
.env.example            Configuration template
Dockerfile              Production container
compose.yaml            Local container deployment
Caddyfile               Example HTTPS reverse proxy
SOURCES.md              Content and asset provenance
```

Edit practice contact details in `PRACTICE` in `app.py`; edit copy in `templates/`. The phone also appears in server-side form messages, so update those when changing the number. Replace photos with higher-resolution originals when available; the supplied portrait is 176 × 180 and the clinic image is 540 × 272, exactly as provided by the existing site. No replacement clinic or doctor has been invented. Confirm the published details and the practice's mailbox retention arrangements with its operator when handing over the site.

Runtime documentation: [Flask / Waitress](https://flask.palletsprojects.com/en/stable/deploying/waitress/), [Python SMTP](https://docs.python.org/3/library/smtplib.html).
