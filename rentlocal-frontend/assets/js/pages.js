/* Page renderers, dispatched by <body data-page> from main.js. */
(() => {
const RL = window.RL, id = () => new URLSearchParams(location.search).get('id');
const wire = (root, fn) => { const b = root.querySelector('[data-retry]'); if (b) b.onclick = fn };

async function allMine() {
  let page = 1, out = [], d;
  do { d = await RL.api.mine({ page }); out = out.concat(d.results); page++ } while (d.next && page < 50);
  return out;
}
async function removeListing(l) {
  await RL.api.deleteListing(l.id);
  if (l.location && l.location.id) RL.api.deleteLocation(l.location.id).catch(() => {}); // tidy the now-unused location
}
const confirmDelete = l => confirm(`Delete "${l.title}"? This also removes its photos and cannot be undone.`);

RL.pages = {
  async home() {
    const near = document.getElementById('nearby'), hint = document.getElementById('nearby-hint'), title = document.getElementById('nearby-title');
    RL.loadCategories().then(() => {
      document.getElementById('cats').innerHTML = RL.categories.length
        ? RL.categories.map(c => `<a class="cat-card" href="${RL.P}browse.html?cat=${c.id}"><span aria-hidden="true">${RL.icon(c.name)}</span>${RL.esc(c.name)}</a>`).join('')
        : '<p class="muted">Categories are not available right now.</p>';
    });
    const load = async () => {
      const pos = RL.pos.get();
      title.textContent = pos ? 'Near you' : 'Latest listings';
      hint.innerHTML = pos ? 'Showing owners who serve your location. <button type="button" class="linklike" id="clear-pos">Clear my location</button>' : '<button type="button" class="linklike" id="set-pos">Use my location</button> to see items near you.';
      const set = document.getElementById('set-pos'), clear = document.getElementById('clear-pos');
      if (set) set.onclick = async () => { try { await RL.pos.request() } catch {} load() };
      if (clear) clear.onclick = () => { RL.pos.clear(); load() };
      near.innerHTML = '<p class="muted" style="grid-column:1/-1">Loading listings…</p>';
      try {
        const d = await RL.api.listings(pos ? { lat: pos.lat, lng: pos.lng } : {});
        near.innerHTML = d.results.length ? d.results.slice(0, 4).map(RL.card).join('') : RL.empty('No listings yet', pos ? 'No owners serve your location yet. Try browsing all listings.' : `Be the first: <a href="${RL.P}add-listing.html">list an item</a>.`);
      } catch (e) { near.innerHTML = RL.errorHtml(e); wire(near, load) }
    };
    load();
  },

  async details() {
    const box = document.getElementById('detail'), lid = id();
    const load = async () => {
      if (!/^\d+$/.test(lid || '')) return box.innerHTML = '<div class="empty"><h2>Listing not found</h2><p><a href="browse.html">Back to browse</a></p></div>';
      let l;
      try { l = await RL.api.listing(lid) }
      catch (e) {
        box.innerHTML = e.status === 404 ? '<div class="empty"><h2>Listing not found</h2><p>It may have been removed or paused.</p><p><a href="browse.html">Back to browse</a></p></div>' : `<div class="empty"><h2>Could not load this listing</h2><p>${RL.esc(e.message)}</p><button type="button" class="btn btn-outline" data-retry>Try again</button></div>`;
        return wire(box, load);
      }
      const mine = l.location.latitude !== undefined, imgs = l.images || [];
      document.title = l.title + ' | RentLocal';
      const gallery = imgs.length
        ? `<div class="gallery-main" id="gmain"><img src="${RL.esc(imgs[0].image)}" alt="${RL.esc(l.title)}, photo 1"></div>${imgs.length > 1 ? `<div class="thumbs" role="group" aria-label="Photos">${imgs.map((m, i) => `<button type="button" aria-pressed="${i === 0}" aria-label="Show photo ${i + 1}" data-i="${i}"><img src="${RL.esc(m.image)}" alt=""></button>`).join('')}</div>` : ''}`
        : `<div class="gallery-main" style="--tone:#E8F2EC" role="img" aria-label="No photo provided">${RL.icon(l.category_name)}</div>`;
      const rates = RL.UNITS.map(([k, n]) => Number(l.prices[k]) > 0 ? `<div class="rate on"><span>Per ${n}</span><strong>${RL.money(l.prices[k])}</strong></div>` : `<div class="rate off"><span>Per ${n}</span><strong>Not offered</strong></div>`).join('');
      const side = mine
        ? `<a class="btn btn-outline btn-lg" href="edit-listing.html?id=${l.id}">Edit your listing</a><p class="hint" style="margin-top:.5rem">This is your listing. Status: ${RL.esc(RL.statusLabel(l.status))}.</p>`
        : `<div id="contact-area"><button type="button" class="btn btn-call btn-lg" id="call-btn">Call owner</button></div><p id="contact-msg" class="notice" role="status" hidden style="margin-top:.75rem"></p><p class="hint" style="margin-top:.5rem">Log in and share your location to see the number. Owners only share it with people inside their service area. Agree price, deposit and pickup on the call.</p>`;
      box.innerHTML = `<p class="crumbs muted"><a href="browse.html">Browse</a> / ${RL.esc(l.category_name)}</p><div class="split"><div>${gallery}<h1 style="margin-top:1.5rem">${RL.esc(l.title)}</h1><p class="muted">${RL.place(l.location)}</p><h2 style="margin-top:1.5rem">Rental prices</h2><div class="rates">${rates}</div><h2>About this item</h2><p style="white-space:pre-line">${RL.esc(l.description)}</p></div><aside class="sticky-box"><div class="panel"><h2 style="font-size:1.3rem">${RL.esc(l.owner_name)}</h2><div class="meta-list small"><span>Serves within ${RL.esc(l.location.coverage_radius_km)} km of ${RL.esc(l.location.city)}</span><span>Location shown is approximate</span></div>${side}</div></aside></div>`;
      box.querySelectorAll('.thumbs button').forEach(b => b.onclick = () => {
        box.querySelectorAll('.thumbs button').forEach(x => x.setAttribute('aria-pressed', x === b));
        box.querySelector('#gmain img').src = imgs[b.dataset.i].image;
      });
      const btn = box.querySelector('#call-btn');
      if (btn) btn.onclick = () => call(l, btn, box.querySelector('#contact-msg'), box.querySelector('#contact-area'));
    };

    async function call(l, btn, msg, area, forcePick) {
      if (!RL.session.token()) return location.href = `login.html?next=${encodeURIComponent('listing-details.html?id=' + l.id)}`;
      RL.say(msg, '');
      RL.busy(btn, true, 'Checking…');
      try {
        let pos = !forcePick && RL.pos.get();
        if (!pos) { pos = forcePick ? await RL.pos.pick() : await RL.pos.request(); if (pos) RL.pos.set(pos.lat, pos.lng) }
        if (!pos) { RL.say(msg, 'We need your location to check you are inside this owner\'s service area.'); return RL.busy(btn, false) }
        const r = await RL.api.contact(l.id, { latitude: pos.lat, longitude: pos.lng });
        const ok = /^tel:\+?\d{5,20}$/.test(r.tel_link);
        area.innerHTML = `<a class="btn btn-call btn-lg" ${ok ? `href="${RL.esc(r.tel_link)}"` : ''}>Call ${RL.esc(r.owner_name)}: ${RL.esc(r.phone_number)}</a>`;
        if (ok) location.href = r.tel_link;
      } catch (e) {
        RL.busy(btn, false);
        RL.say(msg, e.status === 401 ? 'Your session has expired. Please log in again.' : e.message, 'err');
        if (e.status === 403) {
          msg.insertAdjacentHTML('beforeend', ' <button type="button" class="linklike" id="retry-loc">Use a different location</button>');
          msg.querySelector('#retry-loc').onclick = () => call(l, btn, msg, area, true);
        }
      }
    }
    load();
  },

  async mylistings() {
    const grid = document.getElementById('mine-grid');
    const draw = l => `<div data-id="${l.id}">${RL.card(l, { owner: true })}<div class="row-actions"><a class="btn btn-outline" href="edit-listing.html?id=${l.id}">Edit</a><button type="button" class="btn btn-outline danger" data-del>Delete</button></div></div>`;
    const load = async () => {
      grid.innerHTML = '<p class="muted" style="grid-column:1/-1">Loading your listings…</p>';
      try {
        const list = await allMine();
        grid.innerHTML = list.length ? list.map(draw).join('') : RL.empty('No listings yet', '<a href="add-listing.html">List your first item</a>');
        grid.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => {
          const wrap = b.closest('[data-id]'), l = list.find(x => x.id == wrap.dataset.id);
          if (!confirmDelete(l)) return;
          b.disabled = true;
          try { await removeListing(l); wrap.remove(); if (!grid.children.length) load() } catch (e) { alert(e.message); b.disabled = false }
        });
      } catch (e) { grid.innerHTML = RL.errorHtml(e); wire(grid, load) }
    };
    load();
  },

  async dashboard() {
    const stats = document.getElementById('stats'), tbody = document.getElementById('mine'), who = document.getElementById('whoami');
    const user = RL.session.user();
    if (user) who.textContent = `Signed in as ${user.name}`;
    RL.api.profile().then(p => { RL.session.setUser(p); who.textContent = `Signed in as ${p.name} · ${p.phone_number}`; RL.chrome() }).catch(() => {});
    const load = async () => {
      try {
        const list = await allMine(), n = s => list.filter(l => l.status === s).length;
        stats.innerHTML = [['Total listings', list.length], ['Active', n('active')], ['Paused or rented out', n('paused') + n('rented')]].map(s => `<div class="stat"><strong>${s[1]}</strong>${s[0]}</div>`).join('');
        tbody.innerHTML = list.length ? list.map(l => { const f = RL.fromPrice(l); return `<tr data-id="${l.id}"><td><a href="${RL.detailUrl(l.id)}">${RL.esc(l.title)}</a></td><td>${RL.esc(l.category_name)}</td><td>${RL.esc(l.location.city)}</td><td>${RL.esc(RL.statusLabel(l.status))}</td><td>${f ? `${RL.money(f.amount)} / ${f.unit}` : '—'}</td><td><a class="btn btn-outline" href="edit-listing.html?id=${l.id}">Edit</a> <button type="button" class="btn btn-outline danger" data-del>Delete</button></td></tr>` }).join('') : '<tr><td colspan="6"><div class="empty"><h3>No listings yet</h3><p><a href="add-listing.html">List your first item</a></p></div></td></tr>';
        tbody.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => {
          const l = list.find(x => x.id == b.closest('tr').dataset.id);
          if (!confirmDelete(l)) return;
          b.disabled = true;
          try { await removeListing(l); load() } catch (e) { alert(e.message); b.disabled = false }
        });
      } catch (e) { stats.innerHTML = ''; tbody.innerHTML = `<tr><td colspan="6">${RL.esc(e.message)} <button type="button" class="linklike" data-retry>Try again</button></td></tr>`; wire(tbody, load) }
    };
    load();
  },

  async profile() {
    const f = document.getElementById('profile-form'), status = document.getElementById('form-status'), btn = f.querySelector('[type=submit]');
    try { const p = await RL.api.profile(); RL.session.setUser(p); f.elements.name.value = p.name; f.elements.email.value = p.email; f.elements.phone.value = p.phone_number }
    catch (e) { return RL.say(status, e.message, 'err') }
    f.addEventListener('rl:valid', async () => {
      RL.say(status, '');
      RL.busy(btn, true, 'Saving…');
      try {
        const p = await RL.api.updateProfile({ name: f.elements.name.value.trim(), phone_number: f.elements.phone.value.trim() });
        RL.session.setUser(p); RL.chrome();
        RL.say(status, 'Profile saved. Callers will now reach you on ' + p.phone_number + '.', 'ok');
      } catch (e) { RL.say(status, RL.applyApiErrors(f, e, { phone_number: 'phone' }), 'err') }
      RL.busy(btn, false);
    });
  },
};
})();
