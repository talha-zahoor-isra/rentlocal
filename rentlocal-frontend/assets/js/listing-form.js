/* Add and edit listing. Create flow: location -> listing -> photos. The owner's phone comes from the account profile. */
(() => {
const RL = window.RL, f = document.getElementById('listing-form'), page = document.body.dataset.page;
if (!f || !['add', 'edit'].includes(page)) return;
const edit = page === 'edit', E = f.elements, status = document.getElementById('form-status'), btn = f.querySelector('[type=submit]');
const params = new URLSearchParams(location.search), id = params.get('id');
const FIELD_MAP = { category: 'cat', description: 'desc', location: 'country', latitude: 'lat', longitude: 'lng', coverage_radius_km: 'radius' };
let listing = null;

const val = n => E[n].value.trim();
const price = n => val(n) === '' ? null : val(n);
const collect = () => ({
  location: { country: val('country'), province: val('province'), district: val('district'), city: val('city'), latitude: Number(E.lat.value), longitude: Number(E.lng.value), coverage_radius_km: Number(E.radius.value) },
  listing: { title: val('title'), description: val('desc'), category: Number(E.cat.value), prices: { hourly_price: price('p_hour'), daily_price: price('p_day'), weekly_price: price('p_week'), monthly_price: price('p_month') } },
});

async function uploadPhotos(listingId) {
  const failed = [];
  for (const file of RL.images.files()) {
    try { await RL.api.uploadImage(listingId, file) } catch (e) { failed.push(`${file.name}: ${e.message}`) }
  }
  return failed;
}

async function submit() {
  RL.say(status, '');
  if (!E.lat.value || !E.lng.value) {
    document.getElementById('map-error').textContent = 'Click the map to set your location.';
    return document.getElementById('map-box').scrollIntoView({ block: 'center' });
  }
  const data = collect();
  RL.busy(btn, true, edit ? 'Saving…' : 'Publishing…');
  let locId = edit ? listing.location.id : null, listingId = edit ? listing.id : null, created = false;
  try {
    if (edit) {
      await RL.api.updateLocation(locId, data.location);
      await RL.api.updateListing(listingId, { ...data.listing, status: E.status.value });
    } else {
      locId = (await RL.api.createLocation(data.location)).id;
      listingId = (await RL.api.createListing({ ...data.listing, location: locId, status: 'active' })).id;
      created = true;
    }
  } catch (e) {
    if (!edit && locId && !created) RL.api.deleteLocation(locId).catch(() => {}); // do not leave an unused location behind
    RL.say(status, RL.applyApiErrors(f, e, FIELD_MAP), 'err');
    RL.busy(btn, false);
    return;
  }
  const failed = await uploadPhotos(listingId);
  if (failed.length) {
    RL.say(status, `Your listing was saved, but ${failed.length} photo(s) failed: ${failed.join('; ')}. You can add them again by editing the listing.`, 'err');
    status.insertAdjacentHTML('beforeend', ` <a href="edit-listing.html?id=${listingId}">Edit listing</a>`);
    RL.busy(btn, false);
    return;
  }
  location.href = RL.detailUrl(listingId);
}

document.addEventListener('DOMContentLoaded', async () => {
  if (!RL.session.token()) return; // main.js is already redirecting to the login page
  await RL.loadCategories();
  E.cat.insertAdjacentHTML('beforeend', RL.categories.map(c => `<option value="${c.id}">${RL.esc(c.name)}</option>`).join(''));
  const phone = document.getElementById('owner-phone'), u = RL.session.user();
  phone.textContent = u ? u.phone_number : '';
  RL.api.profile().then(p => { RL.session.setUser(p); phone.textContent = p.phone_number }).catch(() => {});

  if (edit) {
    try { listing = await RL.api.listing(id) }
    catch (e) { f.insertAdjacentHTML('afterbegin', `<p class="notice err">${e.status === 404 ? 'Listing not found.' : RL.esc(e.message)} <a href="my-listings.html">Back to your listings</a></p>`); btn.disabled = true; return }
    if (!listing.location || listing.location.latitude === undefined) {
      f.insertAdjacentHTML('afterbegin', '<p class="notice err">You can only edit your own listings. <a href="my-listings.html">Back to your listings</a></p>'); btn.disabled = true; return;
    }
    const L = listing.location, P = listing.prices || {};
    E.title.value = listing.title; E.cat.value = listing.category; E.desc.value = listing.description; E.status.value = listing.status;
    ['country', 'province', 'district', 'city'].forEach(k => E[k].value = L[k] || '');
    E.p_hour.value = P.hourly_price || ''; E.p_day.value = P.daily_price || ''; E.p_week.value = P.weekly_price || ''; E.p_month.value = P.monthly_price || '';
    if (RL.map) RL.map.set(L.latitude, L.longitude, L.coverage_radius_km);
    RL.images.setExisting(listing.images, img => RL.api.deleteImage(listing.id, img.id));
  }
  f.addEventListener('rl:valid', submit);
});
})();
