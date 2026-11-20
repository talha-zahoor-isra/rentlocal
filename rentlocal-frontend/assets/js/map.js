/* Owner location picker: Leaflet + OpenStreetMap. Click or drag to set the point; the circle shows the coverage radius. */
(() => {
const RL = window.RL, C = window.RL_CONFIG;
const box = document.getElementById('map-box');
if (!box) return;
const f = box.closest('form'), lat = f.elements.lat, lng = f.elements.lng, rad = f.elements.radius;
const out = document.getElementById('radius-out'), coords = document.getElementById('coords-out'), err = document.getElementById('map-error'), gps = document.getElementById('use-gps');
if (typeof L === 'undefined') { box.innerHTML = '<p class="notice err" style="margin:1rem">The map could not be loaded. Check your connection and reload the page.</p>'; return }

box.innerHTML = '<div id="leaflet-map" style="width:100%;height:100%"></div>';
const start = RL.pos.get();
const map = L.map('leaflet-map').setView(start ? [start.lat, start.lng] : C.DEFAULT_MAP_CENTER, start ? 12 : C.DEFAULT_MAP_ZOOM);
RL.tiles(map);
let marker = null, circle = null;
const radius = () => Number(rad.value) * 1000;

const move = p => {
  lat.value = p.lat.toFixed(6); lng.value = p.lng.toFixed(6);
  circle.setLatLng(p);
  coords.textContent = `Selected: ${lat.value}, ${lng.value}`;
  err.textContent = '';
};
const place = p => {
  if (!marker) {
    marker = L.marker(p, { draggable: true }).addTo(map);
    circle = L.circle(p, { radius: radius(), color: '#176B45', fillColor: '#176B45', fillOpacity: .15 }).addTo(map);
    marker.on('drag dragend', () => move(marker.getLatLng()));
  }
  marker.setLatLng(p);
  move(L.latLng(p));
};
map.on('click', e => place(e.latlng));
rad.addEventListener('input', () => { if (circle) circle.setRadius(radius()); out.textContent = rad.value + ' km' });
out.textContent = rad.value + ' km';

RL.map = {
  set(la, ln, km) {
    if (km != null) { rad.value = km; out.textContent = km + ' km' }
    place(L.latLng(la, ln));
    map.fitBounds(circle.getBounds());
  },
};
if (gps) gps.addEventListener('click', async () => {
  try { const p = await RL.pos.geolocate(); RL.map.set(p.lat, p.lng) }
  catch { err.textContent = 'Could not get your current position. Click the map instead.' }
});
setTimeout(() => map.invalidateSize(), 300);
})();
