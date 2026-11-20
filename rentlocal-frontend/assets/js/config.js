/* The only file to edit when the API moves. Local: backend on port 8000. Anywhere else: same-origin /api (nginx proxy). */
window.RL_CONFIG = {
  API_BASE: ['localhost', '127.0.0.1', ''].includes(location.hostname) ? `http://${location.hostname || 'localhost'}:8000/api` : '/api',
  CURRENCY: 'Rs',
  SUPPORT_EMAIL: 'hello@rentlocal.example',
  MAX_IMAGES: 5,
  MAX_IMAGE_MB: 5,
  MAX_COVERAGE_KM: 100,
  MAX_SEARCH_KM: 200,
  DEFAULT_MAP_CENTER: [30.4068, 71.8667],
  DEFAULT_MAP_ZOOM: 5,
  LEAFLET: {
    js: 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
    jsHash: 'sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=',
    css: 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',
    cssHash: 'sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=',
  },
};
