const toggle = document.querySelector('.menu-toggle');
const nav = document.querySelector('#navigation');
if (toggle && nav) {
  toggle.hidden = false;
  document.documentElement.classList.add('js');
  const close = () => { toggle.setAttribute('aria-expanded', 'false'); nav.classList.remove('open'); };
  toggle.addEventListener('click', () => {
    const open = toggle.getAttribute('aria-expanded') !== 'true';
    toggle.setAttribute('aria-expanded', String(open)); nav.classList.toggle('open', open);
  });
  nav.addEventListener('click', event => { if (event.target.closest('a')) close(); });
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && nav.classList.contains('open')) { close(); toggle.focus(); } });
  document.addEventListener('click', event => { if (!event.target.closest('.header')) close(); });
  window.matchMedia('(min-width: 1001px)').addEventListener('change', close);
}
document.querySelector('#year').textContent = new Date().getFullYear();
document.querySelector('form')?.addEventListener('submit', event => {
  const button = event.target.querySelector('.submit-button');
  if (button) { button.disabled = true; button.textContent = 'Αποστολή…'; }
});
window.addEventListener('pageshow', () => {
  const button = document.querySelector('.submit-button');
  if (button) { button.disabled = false; button.textContent = 'Αποστολή αιτήματος ↗'; }
});
