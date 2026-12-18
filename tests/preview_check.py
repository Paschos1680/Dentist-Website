"""Verify the portable HTML using file:// with network access disabled."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if (ROOT / '.cache/browsers').exists():
    os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/browsers'))

from playwright.sync_api import sync_playwright
from build_preview import build


def main():
    output = build()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='chromium')
        context = browser.new_context(offline=True, viewport={'width': 1440, 'height': 1000})
        page = context.new_page()
        failures, network = [], []
        page.on('pageerror', lambda error: failures.append(str(error)))
        page.on('request', lambda request: network.append(request.url) if request.url.startswith(('http:', 'https:')) else None)
        page.goto(output.as_uri())
        page.evaluate('document.fonts.ready')
        assert page.locator('h1:visible').count() == 1
        assert page.locator('form').count() == 0
        assert page.evaluate('[...document.images].every(image => image.complete && image.naturalWidth > 0)')
        for path in ['/dentist/', '/practice/', '/contact/', '/privacy/', '/']:
            page.evaluate('(path) => { location.hash = path; }', path)
            page.wait_for_function('(path) => document.querySelector(`[data-preview-page="${path}"]`).hidden === false', arg=path)
            assert page.locator('h1:visible').count() == 1
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('.trust-grid a[href="#/practice/#access"]').click()
        page.locator('#access').wait_for(state='visible')
        assert page.locator('#access a[href*="google.com/maps"]').is_visible()
        page.locator('footer a[href="#/#faq"]').click()
        page.locator('#faq').wait_for(state='visible')
        page.locator('summary').first.click()
        assert page.locator('details').first.get_attribute('open') is not None
        page.locator('.hero .button').click()
        page.locator('#appointment').wait_for(state='visible')
        assert page.locator('#appointment').is_visible()
        assert page.locator('#appointment a[href="tel:+302109014001"]').is_visible()
        page.locator('.footer-bottom a[href="#"]').click()
        assert page.locator('[data-preview-page="/contact/"]').is_visible()
        page.set_viewport_size({'width': 390, 'height': 844})
        page.locator('.menu-toggle').click()
        page.locator('#navigation a[href="#/dentist/"]').click()
        page.locator('[data-preview-page="/dentist/"]').wait_for(state='visible')
        assert page.locator('[data-preview-page="/dentist/"]').is_visible()
        assert not page.locator('#navigation').is_visible()
        page.reload()
        assert page.locator('[data-preview-page="/dentist/"]').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not failures, failures
        assert not network, network
        browser.close()
    print('Portable preview passed: file://, offline, all pages/assets, anchors, FAQ, mobile navigation and reload.')


if __name__ == '__main__':
    main()
