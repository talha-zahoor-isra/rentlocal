/* Browse page. Search, category, place and distance filtering are all done by the API (GET /api/listings/). */
(async () => {
const RL = window.RL, f = document.getElementById('filters');
if (!f) return;
const E = f.elements, q = new URLSearchParams(location.search);
const res = document.getElementById('results'), count = document.getElementById('count'), more = document.getElementById('more');
const locBox = document.getElementById('loc-status'), locBtn = document.getElementById('use-loc'), clearBtn = document.getElementById('clear-loc');
const PLACE = ['country', 'province', 'district', 'city'], seen = Object.fromEntries(PLACE.map(k => [k, new Set()]));
let page = 1, seq = 0;

E.category.innerHTML = RL.categoryOptions('All categories');
await RL.loadCategories();
E.category.innerHTML = RL.categoryOptions('All categories');
E.q.value = q.get('q') || '';
E.category.value = q.get('cat') || '';

const params = () => {
  const p = { search: E.q.value.trim(), category: E.category.value };
  PLACE.forEach(k => p[k] = E[k].value.trim());
  const pos = RL.pos.get();
  if (pos) Object.assign(p, { lat: pos.lat, lng: pos.lng, radius_km: E.distance.value });
  return p;
};
const label = () => E.distance.nextElementSibling.textContent = `Within ${E.distance.value} km`;
const locUi = () => {
  const pos = RL.pos.get();
  E.distance.disabled = !pos; locBtn.hidden = !!pos; clearBtn.hidden = !pos;
  locBox.textContent = pos ? 'Showing listings whose owners serve your location, nearest first.' : 'Set your location to filter by distance and see owners who serve you.';
  label();
};
const remember = list => {
  list.forEach(l => PLACE.forEach(k => l.location[k] && seen[k].add(l.location[k])));
  PLACE.forEach(k => document.getElementById('dl-' + k).innerHTML = [...seen[k]].sort().map(v => `<option value="${RL.esc(v)}">`).join(''));
};

async function load(reset = true) {
  const mine = ++seq;
  if (reset) { page = 1; more.hidden = true; res.innerHTML = '<p class="muted" style="grid-column:1/-1">Loading listings…</p>' }
  more.disabled = true;
  try {
    const d = await RL.api.listings({ ...params(), page });
    if (mine !== seq) return;
    const html = d.results.map(RL.card).join('');
    if (reset) res.innerHTML = html || RL.empty('No listings match', 'Try a wider distance, a different category, or clear a filter.');
    else res.insertAdjacentHTML('beforeend', html);
    count.textContent = `${d.count} listing${d.count === 1 ? '' : 's'}`;
    more.hidden = !d.next;
    remember(d.results);
  } catch (e) {
    if (mine !== seq) return;
    if (reset) { res.innerHTML = RL.errorHtml(e); count.textContent = ''; res.querySelector('[data-retry]').onclick = () => load() }
    else { page--; count.textContent = e.message }
  }
  more.disabled = false;
}

let timer;
f.addEventListener('input', e => { if (e.target === E.distance) return label(); clearTimeout(timer); timer = setTimeout(load, 350) });
f.addEventListener('change', e => { if (e.target.type !== 'search' && e.target.type !== 'text') load() });
f.addEventListener('submit', e => { e.preventDefault(); load() });
f.addEventListener('reset', () => setTimeout(() => { locUi(); load() }));
more.onclick = () => { page++; load(false) };
locBtn.onclick = async () => {
  RL.busy(locBtn, true, 'Locating…');
  try { await RL.pos.request() } catch (e) { locBox.textContent = e.message }
  RL.busy(locBtn, false);
  locUi(); load();
};
clearBtn.onclick = () => { RL.pos.clear(); locUi(); load() };
locUi();
load();
})();
