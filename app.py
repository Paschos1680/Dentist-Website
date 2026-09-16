"""ODO dental practice: server-rendered website and secure callback requests."""
import os
import re
import secrets
import smtplib
import ssl
import time
from collections import defaultdict, deque
from datetime import timedelta
from email.message import EmailMessage
from threading import Lock

from flask import Flask, abort, redirect, render_template, request, session, url_for
from dotenv import load_dotenv

load_dotenv()

PRACTICE = dict(name='Κωνσταντίνος Πάσχος', phone='210 901 4001', tel='+302109014001',
                mobile='694 555 0468', email='pascos@otenet.gr',
                address='Γ. Καφαντάρη 10, 116 31 Αθήνα',
                maps='https://www.google.com/maps/search/?api=1&query=Γ.+Καφαντάρη+10+11631+Αθήνα')


def send_callback(config, data):
    message = EmailMessage()
    message['Subject'] = 'ODO.GR — Νέο αίτημα επικοινωνίας'
    message['From'] = config['MAIL_FROM']
    message['To'] = config['MAIL_TO']
    message.set_content(f"Αίτημα τηλεφωνικής επικοινωνίας\n\nΌνομα: {data['name']}\nΤηλέφωνο: {data['phone']}\nΠροτίμηση επικοινωνίας: {data['period']}\n\nΤο αίτημα δεν αποτελεί επιβεβαιωμένο ραντεβού.")
    context = ssl.create_default_context()
    client = smtplib.SMTP_SSL if config['SMTP_SSL'] else smtplib.SMTP
    kwargs = {'context': context} if config['SMTP_SSL'] else {}
    with client(config['SMTP_HOST'], config['SMTP_PORT'], timeout=15, **kwargs) as smtp:
        if not config['SMTP_SSL']:
            smtp.starttls(context=context)
        if config['SMTP_USER']:
            smtp.login(config['SMTP_USER'], config['SMTP_PASSWORD'])
        refused = smtp.send_message(message)
        if refused:
            raise smtplib.SMTPRecipientsRefused(refused)


def create_app(test_config=None):
    app = Flask(__name__)
    production = os.getenv('APP_ENV') == 'production'
    secret = os.getenv('SECRET_KEY')
    if production and (not secret or len(secret) < 32):
        raise RuntimeError('Set a random SECRET_KEY of at least 32 characters in production.')
    app.config.update(
        SECRET_KEY=secret or secrets.token_hex(32), MAX_CONTENT_LENGTH=8192,
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=production, PERMANENT_SESSION_LIFETIME=timedelta(hours=1),
        SITE_URL=os.getenv('SITE_URL', 'https://odo.gr').rstrip('/'),
        SMTP_HOST=os.getenv('SMTP_HOST', ''), SMTP_PORT=int(os.getenv('SMTP_PORT', '587')),
        SMTP_USER=os.getenv('SMTP_USER', ''), SMTP_PASSWORD=os.getenv('SMTP_PASSWORD', ''),
        SMTP_SSL=os.getenv('SMTP_SSL', 'false').lower() == 'true',
        MAIL_FROM=os.getenv('MAIL_FROM', ''), MAIL_TO=os.getenv('MAIL_TO', PRACTICE['email']),
    )
    if test_config:
        app.config.update(test_config)
    attempts = defaultdict(deque)
    lock = Lock()

    @app.context_processor
    def context():
        return dict(practice=PRACTICE, site_url=app.config['SITE_URL'],
                    mail_ready=bool(app.config['SMTP_HOST'] and app.config['MAIL_FROM']))

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        if production:
            response.headers['Strict-Transport-Security'] = 'max-age=31536000'
        if request.path.startswith('/contact'):
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.get('/')
    def home():
        return render_template('home.html', title='Οδοντίατρος στον Νέο Κόσμο', description='Κωνσταντίνος Πάσχος, χειρουργός οδοντίατρος, MSc, Διδάκτωρ Πανεπιστημίου Αθηνών. Οδοντιατρείο κοντά στο Μετρό Άγιος Ιωάννης.')

    @app.get('/dentist/')
    def dentist():
        return render_template('dentist.html', title='Ο οδοντίατρος', description='Γνωρίστε τον Κωνσταντίνο Πάσχο: σπουδές στην Οδοντιατρική του Πανεπιστημίου Αθηνών, MSc Βιολογίας Στόματος και διδακτορικό.')

    @app.get('/practice/')
    def clinic():
        return render_template('practice.html', title='Το οδοντιατρείο', description='Ο χώρος του οδοντιατρείου στη Γ. Καφαντάρη 10, Αθήνα, κοντά στον σταθμό Μετρό Άγιος Ιωάννης.')

    @app.route('/contact/', methods=['GET', 'POST'])
    def contact():
        session.permanent = True
        session.setdefault('csrf', secrets.token_urlsafe(32))
        errors, values, status = {}, {}, 200
        if request.method == 'POST':
            if not secrets.compare_digest(request.form.get('csrf', '').encode(), session['csrf'].encode()):
                abort(400)
            now = time.monotonic()
            key = request.remote_addr or 'unknown'
            with lock:
                for old in list(attempts):
                    while attempts[old] and now - attempts[old][0] > 600:
                        attempts[old].popleft()
                    if not attempts[old]:
                        del attempts[old]
                if len(attempts[key]) >= 5:
                    return render_template('error.html', title='Πολλά αιτήματα', code=429,
                        message='Περιμένετε 10 λεπτά πριν δοκιμάσετε ξανά ή καλέστε το ιατρείο.'), 429
                attempts[key].append(now)
            if request.form.get('website'):
                abort(400)
            values = {key: request.form.get(key, '').strip() for key in ('name', 'phone', 'period')}
            if not 2 <= len(values['name']) <= 80 or any(ord(c) < 32 for c in values['name']):
                errors['name'] = 'Συμπληρώστε το όνομά σας (2–80 χαρακτήρες).'
            if not re.fullmatch(r'\+?[0-9 ()-]{8,24}', values['phone']) or not 8 <= len(re.sub(r'\D', '', values['phone'])) <= 15:
                errors['phone'] = 'Συμπληρώστε έναν έγκυρο αριθμό τηλεφώνου.'
            if values['period'] not in ('Χωρίς προτίμηση', 'Πρωί', 'Απόγευμα'):
                errors['period'] = 'Επιλέξτε προτίμηση επικοινωνίας.'
            if request.form.get('consent') != 'yes':
                errors['consent'] = 'Χρειάζεται η συγκατάθεσή σας για να επικοινωνήσουμε μαζί σας.'
            if errors:
                status = 422
            elif not (app.config['SMTP_HOST'] and app.config['MAIL_FROM']):
                errors['form'] = 'Η ηλεκτρονική επικοινωνία δεν είναι διαθέσιμη. Καλέστε στο 210 901 4001.'
                status = 503
            else:
                try:
                    send_callback(app.config, values)
                except (OSError, smtplib.SMTPException, ValueError):
                    app.logger.warning('Callback email delivery failed; no patient data logged.')
                    errors['form'] = 'Το αίτημα δεν στάλθηκε. Δοκιμάστε ξανά αργότερα ή καλέστε στο 210 901 4001.'
                    status = 503
                else:
                    session['csrf'] = secrets.token_urlsafe(32)
                    session['request_sent'] = True
                    return redirect(url_for('contact_success'), code=303)
        return render_template('contact.html', title='Επικοινωνία & ραντεβού',
            description='Επικοινωνήστε με το οδοντιατρείο του Κωνσταντίνου Πάσχου. Τηλέφωνο 210 901 4001. Γ. Καφαντάρη 10, 116 31 Αθήνα.',
            errors=errors, values=values), status

    @app.get('/contact/success/')
    def contact_success():
        if not session.pop('request_sent', False):
            return redirect(url_for('contact'))
        return render_template('success.html', title='Το αίτημά σας στάλθηκε')

    @app.get('/privacy/')
    def privacy():
        return render_template('privacy.html', title='Προσωπικά δεδομένα', description='Πληροφορίες για τα δεδομένα της φόρμας επικοινωνίας και τη λειτουργία της ιστοσελίδας.')

    @app.get('/health')
    def health():
        return {'status': 'ok'}

    @app.get('/robots.txt')
    def robots():
        return f"User-agent: *\nAllow: /\nDisallow: /contact/success/\nSitemap: {app.config['SITE_URL']}/sitemap.xml\n", 200, {'Content-Type': 'text/plain; charset=utf-8'}

    @app.get('/sitemap.xml')
    def sitemap():
        from xml.sax.saxutils import escape
        pages = ['/', '/dentist/', '/practice/', '/contact/', '/privacy/']
        body = ''.join(f'<url><loc>{escape(app.config["SITE_URL"] + p)}</loc></url>' for p in pages)
        return f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>', 200, {'Content-Type': 'application/xml'}

    @app.get('/index.files/<page>')
    def legacy(page):
        pages = {'Page385.htm': 'dentist', 'Page435.htm': 'clinic', 'Page488.htm': 'contact', 'Page577.htm': 'contact', 'Page325.htm': 'home'}
        if page not in pages:
            abort(404)
        return redirect(url_for(pages[page]), code=301)

    @app.errorhandler(400)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(500)
    def error(error):
        messages = {400: 'Το αίτημα δεν είναι έγκυρο ή έχει λήξει. Επιστρέψτε στη φόρμα και δοκιμάστε ξανά.', 404: 'Η σελίδα που αναζητάτε δεν βρέθηκε.', 413: 'Το αίτημα είναι πολύ μεγάλο.', 500: 'Παρουσιάστηκε ένα πρόβλημα. Παρακαλούμε δοκιμάστε ξανά αργότερα.'}
        return render_template('error.html', title='Κάτι δεν πήγε όπως περιμέναμε', code=error.code, message=messages[error.code]), error.code

    return app


if __name__ == '__main__':
    create_app().run(host='127.0.0.1', port=5000)
