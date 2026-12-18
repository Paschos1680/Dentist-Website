"""Build one portable HTML preview, including all pages, images and fonts."""
import base64
import html
import mimetypes
from pathlib import Path
import re

from app import create_app

ROOT = Path(__file__).resolve().parent
PAGES = ['/', '/dentist/', '/practice/', '/contact/', '/privacy/']


def asset_uri(path):
    file = ROOT / path.lstrip('/')
    mime = mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
    return f'data:{mime};base64,' + base64.b64encode(file.read_bytes()).decode('ascii')


def build():
    app = create_app({'TESTING': True, 'SECRET_KEY': 'offline-preview-build-only',
                      'SMTP_HOST': '', 'MAIL_FROM': '', 'SESSION_COOKIE_SECURE': False})
    client = app.test_client()
    pages = []
    for path in PAGES:
        document = client.get(path).get_data(as_text=True)
        title = re.search(r'<title>(.*?)</title>', document, re.S)[1]
        main = re.search(r'<main id="main">(.*?)</main>', document, re.S)[1]
        pages.append(f'<div id="{path}" data-preview-page="{path}" data-title="{html.escape(html.unescape(title), quote=True)}">{main}</div>')
        if path == '/':
            shell = document
    shell = re.sub(r'<main id="main">.*?</main>', lambda _: '<main id="main">' + '\n'.join(pages) + '</main>', shell, flags=re.S)
    # Metadata from the live deployment should not claim this file is the live site.
    shell = re.sub(r'<link rel="canonical"[^>]*>|<meta property="og:[^"]+"[^>]*>', '', shell)
    shell = re.sub(r'<a([^>]*?)href="(/[^\"]*)"', lambda m: f'<a{m[1]}href="#{m[2]}"', shell)
    css = (ROOT / 'static/style.css').read_text(encoding='utf-8')
    css = re.sub(r"url\(['\"]?(/static/[^)'\"]+)['\"]?\)", lambda m: 'url("' + asset_uri(m[1]) + '")', css)
    css += '\n[data-preview-page][hidden]{display:none!important}\n'
    shell = shell.replace('<link rel="stylesheet" href="/static/style.css">', '<style>' + css + '</style>')
    shell = shell.replace('<script src="/static/app.js" defer></script>', '')
    shell = re.sub(r'(src|href)="(/static/[^\"]+)"', lambda m: f'{m[1]}="{asset_uri(m[2])}"', shell)
    navigation = r'''
const previewPages = [...document.querySelectorAll('[data-preview-page]')];
let currentPreviewPath = '/';
function showPreviewPage(initial = false) {
  const [requested, anchor] = location.hash.slice(1).split('#');
  const path = previewPages.some(page => page.dataset.previewPage === requested) ? requested : currentPreviewPath;
  currentPreviewPath = path;
  const active = previewPages.find(page => page.dataset.previewPage === path);
  previewPages.forEach(page => { page.hidden = page !== active; });
  document.title = active.dataset.title;
  document.querySelectorAll('#navigation a').forEach(link => {
    const selected = link.getAttribute('href') === '#' + path;
    if (selected) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  });
  const targetId = anchor || (requested?.startsWith('/') ? '' : requested);
  const target = targetId ? document.getElementById(targetId) : null;
  if (target) target.scrollIntoView();
  else if (!initial) window.scrollTo(0, 0);
  if (!initial && requested?.startsWith('/')) {
    const destination = target || active.querySelector('h1');
    destination?.setAttribute('tabindex', '-1');
    destination?.focus({preventScroll: true});
  }
}
window.addEventListener('hashchange', () => showPreviewPage());
showPreviewPage(true);
'''
    script = (ROOT / 'static/app.js').read_text(encoding='utf-8') + navigation
    shell = shell.replace('</body>', '<script>' + script + '</script></body>')
    # No network resources or form submissions are needed by this portable preview.
    policy = "default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
    shell = shell.replace('<meta charset="utf-8">', '<meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="Content-Security-Policy" content="' + policy + '">')
    licenses = '\n\n'.join((ROOT / 'static/fonts' / name).read_text(encoding='utf-8') for name in ('manrope-OFL.txt', 'notosans-OFL.txt'))
    shell = shell.replace('</head>', '<!-- Embedded font licenses:\n' + licenses.replace('--', '—') + '\n--></head>')
    output = ROOT / 'preview.html'
    shell = re.sub(r'[ \t]+$', '', shell, flags=re.MULTILINE)
    output.write_text(shell, encoding='utf-8')
    print(f'Created {output.name}: {output.stat().st_size:,} bytes; {len(PAGES)} pages, all assets embedded.')
    return output


if __name__ == '__main__':
    build()
