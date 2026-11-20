(() => {
const set = o => {
  const n = document.getElementById('nav'), b = document.querySelector('.nav-toggle');
  if (!n || !b) return;
  n.classList.toggle('open', o);
  b.setAttribute('aria-expanded', o);
};
document.addEventListener('click', e => {
  if (e.target.closest('.nav-toggle')) set(!document.getElementById('nav').classList.contains('open'));
});
document.addEventListener('keydown', e => { if (e.key === 'Escape') set(false) });
})();
document.querySelectorAll('.sub-nav a').forEach(a => { if (a.getAttribute('href') === location.pathname.split('/').pop()) a.setAttribute('aria-current', 'page') });
