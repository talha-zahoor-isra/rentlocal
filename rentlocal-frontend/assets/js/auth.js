/* Login and registration forms. The backend returns { token, user }; the token is sent as "Authorization: Token <key>". */
(() => {
const RL = window.RL, f = document.querySelector('form[data-auth]');
if (!f) return;
const mode = f.dataset.auth, status = document.getElementById('form-status'), btn = f.querySelector('[type=submit]');
const q = new URLSearchParams(location.search);
if (q.get('expired')) RL.say(status, 'Your session has expired. Please log in again.', 'err');
else if (q.get('next') && mode === 'login') RL.say(status, 'Please log in to continue.');

f.addEventListener('rl:valid', async () => {
  const v = Object.fromEntries(new FormData(f));
  RL.say(status, '');
  RL.busy(btn, true, mode === 'login' ? 'Logging in…' : 'Creating account…');
  try {
    const r = mode === 'login'
      ? await RL.api.login(v.email.trim(), v.password)
      : await RL.api.register({ name: v.name.trim(), email: v.email.trim(), phone_number: v.phone.trim(), password: v.password });
    RL.session.save(r.token, r.user);
    location.href = RL.safeNext(q.get('next')) || 'dashboard.html';
  } catch (e) {
    RL.say(status, RL.applyApiErrors(f, e, { phone_number: 'phone' }), 'err');
    RL.busy(btn, false);
  }
});
})();
