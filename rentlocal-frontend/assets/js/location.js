/* Visitor position (for distance search and contact checks) and on-demand Leaflet loading. */
(() => {
const RL = window.RL, C = window.RL_CONFIG, KEY = 'rl.pos';

RL.loadLeaflet = () => window.L ? Promise.resolve() : new Promise((ok, fail) => {
  const css = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: C.LEAFLET.css, integrity: C.LEAFLET.cssHash, crossOrigin: '' });
  const js = Object.assign(document.createElement('script'), { src: C.LEAFLET.js, integrity: C.LEAFLET.jsHash, crossOrigin: '' });
  js.onload = ok;
  js.onerror = () => fail(new Error('The map could not be loaded. Check your connection and try again.'));
  document.head.append(css, js);
});
RL.tiles = map => L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; OpenStreetMap' }).addTo(map);

// Kept per browser tab (sessionStorage), never sent anywhere except as search/contact coordinates.
RL.pos = {
  get() {
    try { const p = JSON.parse(sessionStorage.getItem(KEY) || 'null'); return p && isFinite(p.lat) && isFinite(p.lng) ? p : null } catch { return null }
  },
  set(lat, lng) { try { sessionStorage.setItem(KEY, JSON.stringify({ lat: +lat, lng: +lng })) } catch {} },
  clear() { try { sessionStorage.removeItem(KEY) } catch {} },
  geolocate: () => new Promise((ok, fail) => {
    if (!navigator.geolocation) return fail(new Error('unsupported'));
    navigator.geolocation.getCurrentPosition(p => ok({ lat: p.coords.latitude, lng: p.coords.longitude }), fail, { timeout: 10000, maximumAge: 0 });
  }),
  async request() {
    let p;
    try { p = await RL.pos.geolocate() } catch { p = await RL.pos.pick() }
    if (p) RL.pos.set(p.lat, p.lng);
    return p;
  },
  // Fallback when the browser cannot or may not share a position: pick it on a map. Resolves null if cancelled.
  pick: () => RL.loadLeaflet().then(() => new Promise(resolve => {
    const d = document.createElement('dialog');
    d.className = 'pick-dialog';
    d.innerHTML = '<form method="dialog"><h2>Set your location</h2><p class="hint">Click the map where you are. It is only used to find nearby listings and to check an owner\'s service area.</p><div class="map-box" id="pick-map"></div><p class="field-error" id="pick-err" role="alert"></p><div class="dialog-actions"><button class="btn btn-outline" value="cancel">Cancel</button><button class="btn btn-primary" id="pick-ok" value="ok">Use this location</button></div></form>';
    document.body.append(d);
    d.showModal();
    let chosen = null, marker;
    const map = L.map('pick-map').setView(C.DEFAULT_MAP_CENTER, C.DEFAULT_MAP_ZOOM);
    RL.tiles(map);
    map.on('click', e => { chosen = e.latlng; marker ? marker.setLatLng(chosen) : marker = L.marker(chosen).addTo(map); d.querySelector('#pick-err').textContent = '' });
    setTimeout(() => map.invalidateSize(), 50);
    d.querySelector('#pick-ok').addEventListener('click', e => { if (!chosen) { e.preventDefault(); d.querySelector('#pick-err').textContent = 'Click the map to choose a spot.' } });
    d.addEventListener('close', () => {
      const ok = d.returnValue === 'ok' && chosen;
      map.remove(); d.remove();
      resolve(ok ? { lat: chosen.lat, lng: chosen.lng } : null);
    });
  })),
};
})();
