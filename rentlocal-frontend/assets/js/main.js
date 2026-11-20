/* RentLocal core: shared helpers, reusable components, header/footer, page dispatch. Data comes from the Django API (api.js). */
(() => {
const RL = window.RL = window.RL || {};
RL.root = document.body.dataset.root || '';
RL.P = RL.root ? '' : 'pages/';
RL.esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// Only same-site page names may be used as a post-login destination (blocks open redirects).
RL.safeNext = n => /^[a-z-]+\.html(\?[\w=&.%-]*)?$/i.test(n || '') ? n : null;
const here = location.pathname.split('/').pop() || 'index.html';
if (document.body.hasAttribute('data-protected') && !RL.session.token())
  location.replace(`${RL.P}login.html?next=${encodeURIComponent(here + location.search)}`);
window.addEventListener('rl:session-expired', () => {
  if (document.body.hasAttribute('data-protected'))
    location.replace(`${RL.P}login.html?expired=1&next=${encodeURIComponent(here + location.search)}`);
  else RL.chrome();
});

// Categories come from GET /api/categories/ (admin-managed). Emoji are presentation only; the API has no icon field.
let catPromise;
RL.categories = [];
RL.loadCategories = () => catPromise ||= RL.api.categories().then(c => RL.categories = c).catch(e => { catPromise = null; RL.categoriesError = e; return [] });
const ICONS = [[/tool|drill|hardware/i, '🔧'], [/camera|electronic|photo|video|laptop/i, '📷'], [/event|party|wedding|chair/i, '🎪'], [/outdoor|camp|hik|tent|sport/i, '⛺'], [/bike|vehicle|cycle|scooter|car/i, '🚲'], [/generator|power|solar|inverter/i, '⚡']];
RL.icon = name => (ICONS.find(([re]) => re.test(name || '')) || [, '📦'])[1];
const TONES = ['#E8F2EC', '#F6EEDD', '#F1E4DA', '#E3EDF0'];
const STATUS = { active: 'Active', paused: 'Paused', rented: 'Rented out' };
RL.statusLabel = s => STATUS[s] || s;
RL.categoryOptions = (first) => `<option value="">${first}</option>` + RL.categories.map(c => `<option value="${c.id}">${RL.esc(c.name)}</option>`).join('');

RL.detailUrl = id => `${RL.P}listing-details.html?id=${id}`;
RL.place = loc => [loc.city, loc.district, loc.province, loc.country].filter(Boolean).map(RL.esc).join(', ');
RL.card = (l, o = {}) => {
  const f = RL.fromPrice(l), img = l.images && l.images[0], url = RL.detailUrl(l.id);
  const media = img ? `<img src="${RL.esc(img.image)}" alt="${RL.esc(l.title)}" loading="lazy">` : `<span aria-hidden="true">${RL.icon(l.category_name)}</span>`;
  const badge = o.owner ? `<span class="badge">${RL.esc(RL.statusLabel(l.status))}</span>` : l.distance_km != null ? `<span class="badge">Within ${l.distance_km} km</span>` : '';
  return `<article class="card"><a class="card-media" href="${url}" style="--tone:${TONES[l.id % 4]}" aria-label="View ${RL.esc(l.title)}">${media}${badge}</a><div class="card-body"><p class="small muted">${RL.esc(l.category_name)}, ${RL.esc(l.location.city)}</p><h3><a href="${url}">${RL.esc(l.title)}</a></h3><p class="price">${f ? `<strong>${RL.money(f.amount)}</strong> per ${f.unit}` : 'No price set'}</p><a class="btn btn-call" href="${url}">View details</a></div></article>`;
};
RL.empty = (title, msg) => `<div class="empty" style="grid-column:1/-1"><h3>${RL.esc(title)}</h3><p>${msg}</p></div>`;
RL.errorHtml = e => `<div class="empty" style="grid-column:1/-1"><h3>Could not load listings</h3><p>${RL.esc(e.message)}</p><button type="button" class="btn btn-outline" data-retry>Try again</button></div>`;
RL.say = (el, msg, type = '') => { if (!el) return; el.hidden = !msg; el.className = 'notice ' + type; el.textContent = msg || '' };
RL.busy = (btn, on, label) => { if (!btn) return; if (on) btn.dataset.label = btn.textContent; btn.disabled = on; btn.textContent = on ? (label || 'Please wait…') : btn.dataset.label };

RL.chrome = () => {
  const R = RL.root, P = RL.P, user = RL.session.token() && RL.session.user();
  const links = [[R + 'index.html', 'Home'], [P + 'browse.html', 'Browse'], [P + 'add-listing.html', 'List an item'], [P + 'dashboard.html', 'Dashboard']];
  const account = user
    ? `<a href="${P}profile.html">${RL.esc(user.name)}</a><button type="button" class="btn btn-outline" id="logout">Log out</button>`
    : `<a href="${P}login.html">Log in</a><a class="btn btn-primary" href="${P}register.html">Sign up</a>`;
  document.getElementById('site-header').innerHTML = `<div class="container"><a class="brand" href="${R}index.html"><img src="${R}assets/images/branding/logo.svg" alt="">Rent<b>Local</b></a><button class="nav-toggle" aria-expanded="false" aria-controls="nav">Menu</button><nav class="nav" id="nav" aria-label="Main">${links.map(l => `<a href="${l[0]}"${l[0].endsWith(here) ? ' aria-current="page"' : ''}>${l[1]}</a>`).join('')}${account}</nav></div>`;
  document.getElementById('site-footer').innerHTML = `<div class="container"><div><a class="brand" href="${R}index.html" style="color:#fff"><img src="${R}assets/images/branding/logo-white.svg" alt="">RentLocal</a><p>Find. Rent. Call.</p><p class="small">Rent what you need from people nearby.</p></div><div><h3>Explore</h3><p><a href="${P}browse.html">Browse listings</a></p><p><a href="${P}add-listing.html">List an item</a></p><p><a href="${P}about.html">About</a></p><p><a href="${P}contact.html">Contact</a></p></div><div><h3>Account</h3><p><a href="${P}dashboard.html">Dashboard</a></p><p><a href="${P}profile.html">Profile</a></p><p><a href="${P}privacy-policy.html">Privacy policy</a></p><p><a href="${P}terms-and-conditions.html">Terms and conditions</a></p>${user ? '' : `<p><a href="${P}login.html">Log in</a></p><p><a href="${P}register.html">Sign up</a></p>`}</div><p class="legal">RentLocal connects renters and owners. There are no in-app payments or messages: you agree price and pickup by phone.</p></div>`;
  const out = document.getElementById('logout');
  if (out) out.onclick = async () => { await RL.logout(); location.href = R + 'index.html' };
  window.dispatchEvent(new Event('rl:chrome'));
};
RL.chrome();

document.addEventListener('DOMContentLoaded', () => { const p = RL.pages && RL.pages[document.body.dataset.page]; if (p) p() });
})();
