/* API helper: base URL, auth header, JSON and multipart requests, error normalisation, session storage. */
(() => {
const RL = window.RL = window.RL || {}, C = window.RL_CONFIG;
const store = {
  get: k => { try { return localStorage.getItem(k) } catch { return null } },
  set: (k, v) => { try { localStorage.setItem(k, v) } catch {} },
  del: k => { try { localStorage.removeItem(k) } catch {} },
};

RL.session = {
  token: () => store.get('rl.token'),
  user() { try { return JSON.parse(store.get('rl.user') || 'null') } catch { return null } },
  save(token, user) { store.set('rl.token', token); store.set('rl.user', JSON.stringify(user)) },
  setUser(user) { store.set('rl.user', JSON.stringify(user)) },
  clear() { store.del('rl.token'); store.del('rl.user') },
};

const text = v => Array.isArray(v) ? v.map(text).join(' ') : v && typeof v === 'object' ? Object.values(v).map(text).join(' ') : String(v);

class ApiError extends Error {
  constructor(status, data) {
    const fields = {};
    let message = '';
    if (data && typeof data === 'object') {
      message = typeof data.detail === 'string' ? data.detail : '';
      for (const [k, v] of Object.entries(data)) if (k !== 'detail') fields[k] = text(v);
      message = message || fields.non_field_errors || Object.values(fields)[0] || '';
    }
    super(message || 'Something went wrong. Please try again.');
    this.status = status; this.data = data; this.fields = fields;
  }
}
RL.ApiError = ApiError;

async function request(method, path, { params, body, form, auth = true, retry = true } = {}) {
  let url = C.API_BASE + path;
  if (params) {
    const q = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) if (v !== '' && v != null) q.set(k, v);
    if (q.toString()) url += '?' + q;
  }
  const headers = { Accept: 'application/json' };
  const token = auth && RL.session.token();
  if (token) headers.Authorization = 'Token ' + token;
  let payload;
  if (form) payload = form; // multipart: the browser sets the boundary header itself
  else if (body !== undefined) { headers['Content-Type'] = 'application/json'; payload = JSON.stringify(body) }

  let res;
  try { res = await fetch(url, { method, headers, body: payload }) }
  catch { throw new ApiError(0, { detail: 'Cannot reach the RentLocal server. Check your connection and try again.' }) }

  let data = null;
  if (res.status !== 204) {
    const t = await res.text();
    try { data = t ? JSON.parse(t) : null } catch { data = { detail: 'Unexpected response from the server.' } }
  }
  if (res.ok) return data;
  if (res.status === 401 && token) {
    RL.session.clear();
    window.dispatchEvent(new Event('rl:session-expired'));
    if (method === 'GET' && retry) return request(method, path, { params, auth: false, retry: false }); // public pages keep working
  }
  throw new ApiError(res.status, data);
}

const get = (p, params, o) => request('GET', p, { params, ...o });
RL.api = {
  request,
  register: b => request('POST', '/auth/register/', { body: b, auth: false }),
  login: (email, password) => request('POST', '/auth/login/', { body: { email, password }, auth: false }),
  logout: () => request('POST', '/auth/logout/'),
  profile: () => get('/auth/profile/'),
  updateProfile: b => request('PATCH', '/auth/profile/', { body: b }),
  categories: () => get('/categories/', null, { auth: false }),
  listings: params => get('/listings/', params, { auth: false }),
  listing: id => get(`/listings/${id}/`),
  mine: params => get('/listings/mine/', params),
  createListing: b => request('POST', '/listings/', { body: b }),
  updateListing: (id, b) => request('PATCH', `/listings/${id}/`, { body: b }),
  deleteListing: id => request('DELETE', `/listings/${id}/`),
  createLocation: b => request('POST', '/locations/', { body: b }),
  updateLocation: (id, b) => request('PATCH', `/locations/${id}/`, { body: b }),
  deleteLocation: id => request('DELETE', `/locations/${id}/`),
  uploadImage(listingId, file) { const form = new FormData(); form.append('image', file); return request('POST', `/listings/${listingId}/images/`, { form }) },
  deleteImage: (listingId, imageId) => request('DELETE', `/listings/${listingId}/images/${imageId}/`),
  contact: (id, coords) => request('POST', `/listings/${id}/contact/`, { body: coords }),
};

RL.logout = async () => {
  try { await RL.api.logout() } catch {}
  RL.session.clear();
};
})();
