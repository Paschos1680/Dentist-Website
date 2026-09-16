import re
import smtplib
from unittest.mock import patch
import pytest
from app import create_app


@pytest.fixture
def app():
    return create_app({'TESTING': True, 'SECRET_KEY': 'test-secret', 'SMTP_HOST': 'smtp.example.org',
                       'MAIL_FROM': 'website@example.org', 'SESSION_COOKIE_SECURE': False})


@pytest.fixture
def client(app):
    return app.test_client()


def form(client, **overrides):
    client.get('/contact/')
    with client.session_transaction() as session:
        token = session['csrf']
    return dict(csrf=token, name='Test Patient', phone='+30 210 123 4567',
                period='Πρωί', consent='yes', website='', **overrides)


@pytest.mark.parametrize('path', ['/', '/dentist/', '/practice/', '/contact/', '/privacy/', '/robots.txt', '/sitemap.xml', '/health'])
def test_public_routes(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers['X-Content-Type-Options'] == 'nosniff'


def test_assets_and_internal_links(client):
    for path in ['/', '/dentist/', '/practice/', '/contact/', '/privacy/']:
        html = client.get(path).get_data(as_text=True)
        assert '<html lang="el">' in html
        assert html.count('<h1>') == 1
        for target in re.findall(r'(?:href|src)="(/[^"#]*)', html):
            assert client.get(target).status_code == 200, target


def test_success_only_after_email_acceptance(client):
    data = form(client)
    with patch('app.send_callback') as send:
        response = client.post('/contact/', data=data)
        assert response.status_code == 303
        send.assert_called_once()
    assert 'στάλθηκε' in client.get(response.location).get_data(as_text=True)
    assert client.get('/contact/success/').status_code == 302
    assert client.post('/contact/', data=data).status_code == 400


@pytest.mark.parametrize('field,value', [('name','A'), ('phone','bad'), ('phone','1234567'), ('period','Midnight'), ('consent','no'), ('name','x'*81)])
def test_invalid_input_never_sends(client, field, value):
    data = form(client)
    data[field] = value
    with patch('app.send_callback') as send:
        assert client.post('/contact/', data=data).status_code == 422
        send.assert_not_called()


def test_csrf_and_honeypot(client):
    assert client.post('/contact/', data={'name': 'Test'}).status_code == 400
    assert client.post('/contact/', data={'csrf': 'μη έγκυρο'}).status_code == 400
    data = form(client)
    data['website'] = 'spam.example'
    with patch('app.send_callback') as send:
        assert client.post('/contact/', data=data).status_code == 400
        send.assert_not_called()


def test_rate_limit(client):
    data = form(client)
    data['phone'] = 'invalid'
    for _ in range(5):
        assert client.post('/contact/', data=data).status_code == 422
    assert client.post('/contact/', data=data).status_code == 429


def test_delivery_failure_does_not_claim_success(client):
    with patch('app.send_callback', side_effect=smtplib.SMTPException('failure')):
        response = client.post('/contact/', data=form(client))
    assert response.status_code == 503
    assert 'Το αίτημα δεν στάλθηκε' in response.get_data(as_text=True)
    assert client.get('/contact/success/').status_code == 302


def test_unconfigured_email_uses_contact_links(app, client):
    app.config['SMTP_HOST'] = ''
    html = client.get('/contact/').get_data(as_text=True)
    assert '<form' not in html
    assert 'tel:+302109014001' in html
    with patch('app.send_callback') as send:
        assert client.post('/contact/', data=form(client)).status_code == 503
        send.assert_not_called()


def test_input_is_escaped(client):
    data = form(client)
    data.update(name='<script>alert(1)</script>', phone='bad')
    html = client.post('/contact/', data=data).get_data(as_text=True)
    assert '<script>alert(1)</script>' not in html
    assert '&lt;script&gt;' in html


def test_errors_and_redirects(client):
    assert client.get('/missing').status_code == 404
    assert client.post('/contact/', data={'name': 'x'*9000}).status_code == 413
    assert client.get('/index.files/Page385.htm').status_code == 301
    assert client.get('/index.files/Page385.htm').location == '/dentist/'


def test_smtp_uses_tls(app):
    from app import send_callback
    with patch('app.smtplib.SMTP') as smtp:
        smtp.return_value.__enter__.return_value.send_message.return_value = {}
        send_callback(app.config, {'name': 'Test', 'phone': '2101234567', 'period': 'Πρωί'})
        smtp.return_value.__enter__.return_value.starttls.assert_called_once()
        message = smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
        assert message['To'] == app.config['MAIL_TO']
        assert '2101234567' in message.get_content()


def test_production_requires_secret(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'production')
    monkeypatch.delenv('SECRET_KEY', raising=False)
    with pytest.raises(RuntimeError):
        create_app()


def test_rate_limit_expires(client):
    data = form(client)
    data['phone'] = 'invalid'
    with patch('app.time.monotonic', return_value=1000):
        for _ in range(5):
            assert client.post('/contact/', data=data).status_code == 422
        assert client.post('/contact/', data=data).status_code == 429
    with patch('app.time.monotonic', return_value=1601):
        assert client.post('/contact/', data=data).status_code == 422
