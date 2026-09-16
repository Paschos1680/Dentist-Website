const menuButton = document.getElementById('menu-btn');
const nav = document.getElementById('main-nav');
const revealNodes = document.querySelectorAll('.reveal');
const yearNode = document.getElementById('year');
const form = document.querySelector('.booking-form');

if (yearNode) yearNode.textContent = new Date().getFullYear();

if (menuButton && nav) {
  menuButton.addEventListener('click', () => nav.classList.toggle('open'));
}

const revealObserver = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        revealObserver.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.15 }
);

revealNodes.forEach((item) => revealObserver.observe(item));

if (form) {
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    const button = form.querySelector('button[type="submit"]');
    if (button) {
      button.textContent = 'Το αίτημα στάλθηκε ✓';
      button.disabled = true;
    }
  });
}
