"""Real Chromium checks against a temporary local server. No external email."""
import os
import logging
from pathlib import Path
import sys
from threading import Thread
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if (ROOT / '.cache' / 'browsers').exists():
    os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache' / 'browsers'))

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from app import create_app


def main():
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    application = create_app({'TESTING': True, 'SECRET_KEY': 'browser-test-only',
        'SMTP_HOST': 'smtp.example.org', 'MAIL_FROM': 'test@example.org', 'SESSION_COOKIE_SECURE': False})
    server = make_server('127.0.0.1', 0, application, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}'
    output = ROOT / 'artifacts'
    output.mkdir(exist_ok=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel='chromium')
            page = browser.new_page(viewport={'width': 1440, 'height': 1000}, device_scale_factor=1)
            failures = []
            page.on('pageerror', lambda error: failures.append(str(error)))
            page.on('response', lambda response: failures.append(f'{response.status} {response.url}') if response.status >= 400 else None)
            for path in ['/', '/dentist/', '/practice/', '/contact/', '/privacy/']:
                page.goto(base + path)
                page.evaluate('document.fonts.ready')
                assert page.locator('h1').count() == 1
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), path
            page.goto(base)
            page.evaluate('document.fonts.ready')
            page.screenshot(path=str(output / 'desktop.png'), full_page=True)
            page.locator('summary').first.click()
            assert page.locator('details').first.get_attribute('open') is not None
            page.locator('summary').first.click()
            assert page.locator('details').first.get_attribute('open') is None
            page.goto(base + '/contact/')
            page.locator('#name').fill('Browser Test')
            page.locator('#phone').fill('2101234567')
            page.locator('#consent').check()
            with patch('app.send_callback') as send:
                page.locator('.submit-button').click()
                page.wait_for_url('**/contact/success/**')
                send.assert_called_once()
            assert 'στάλθηκε' in page.locator('h1').inner_text()
            assert not failures, failures
            # An expected SMTP outage must show a useful error, preserve fields,
            # and re-enable submission instead of navigating to success.
            page.goto(base + '/contact/')
            page.locator('#name').fill('Delivery Failure')
            page.locator('#phone').fill('2101234567')
            page.locator('#consent').check()
            with patch('app.send_callback', side_effect=OSError('offline')):
                page.locator('.submit-button').click()
                page.locator('[role=alert]').wait_for()
            assert page.locator('#name').input_value() == 'Delivery Failure'
            assert page.locator('.submit-button').is_enabled()
            page.screenshot(path=str(output / 'contact-error.png'), full_page=True)
            for width in [320, 390, 768]:
                page.set_viewport_size({'width': width, 'height': 844})
                for path in ['/', '/dentist/', '/practice/', '/contact/', '/privacy/']:
                    page.goto(base + path)
                    page.evaluate('document.fonts.ready')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, path)
                page.goto(base)
                assert page.locator('.mobile-phone[href="tel:+302109014001"]').is_visible()
                assert page.locator('.doctor-link').evaluate(
                    '(card) => card.scrollWidth <= card.clientWidth'
                ), width
                menu = page.locator('.menu-toggle')
                assert not page.locator('#navigation').is_visible()
                menu.click()
                assert page.locator('#navigation').is_visible()
                page.keyboard.press('Escape')
                assert menu.get_attribute('aria-expanded') == 'false'
                menu.click()
                page.locator('#navigation a[href="/dentist/"]').click()
                page.wait_for_url('**/dentist/')
                assert not page.locator('#navigation').is_visible()
                if width == 390:
                    page.goto(base)
                    page.screenshot(path=str(output / 'mobile.png'), full_page=True)
            context = browser.new_context(java_script_enabled=False, viewport={'width': 390, 'height': 844})
            fallback = context.new_page()
            fallback.goto(base)
            assert fallback.locator('#navigation').is_visible()
            fallback.locator('#navigation a[href="/contact/"]').click()
            assert fallback.locator('form').is_visible()
            fallback.locator('#name').fill('No JavaScript')
            fallback.locator('#phone').fill('2101234567')
            fallback.locator('#consent').check()
            with patch('app.send_callback'):
                fallback.locator('.submit-button').click()
                fallback.wait_for_url('**/contact/success/**')
            browser.close()
        print('Browser checks passed: desktop, 320/390/768px, navigation, FAQ, forms, and no-JavaScript fallback.')
    finally:
        server.shutdown()
        thread.join(timeout=5)


if __name__ == '__main__':
    main()
