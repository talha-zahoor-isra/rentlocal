(() => {
const RL = window.RL;
RL.validateForm = form => {
  let first = null;
  const bad = (el, msg) => {
    const box = el.closest('.field');
    let e = box.querySelector(':scope > .field-error');
    if (!e) { e = document.createElement('p'); e.className = 'field-error'; e.id = 'err-' + (el.id || el.name); e.setAttribute('role', 'alert'); box.append(e) }
    e.textContent = msg;
    if (msg) { el.setAttribute('aria-invalid', 'true'); el.setAttribute('aria-describedby', e.id); first = first || el } else el.removeAttribute('aria-invalid');
  };
  form.querySelectorAll('input:not([type=file]):not([type=range]):not([type=hidden]),select,textarea').forEach(el => {
    if (el.disabled || el.readOnly || !el.closest('.field')) return;
    let m = '';
    if (!el.checkValidity()) m = el.validity.valueMissing ? 'This field is required.' : el.validity.patternMismatch ? (el.title || 'Check the format.') : el.validationMessage;
    if (!m && el.dataset.match && el.value !== form.elements[el.dataset.match].value) m = 'Passwords do not match.';
    bad(el, m);
  });
  const g = form.querySelector('[data-price-group]');
  if (g) {
    const any = [...g.querySelectorAll('input')].some(i => +i.value > 0);
    g.querySelector(':scope > .field-error').textContent = any ? '' : 'Enter at least one rental price.';
    if (!any) first = first || g.querySelector('input');
  }
  const im = document.getElementById('images-error');
  if (im && RL.imageCount && !RL.imageCount() && !document.getElementById('images').hasAttribute('data-optional')) { im.textContent = 'Add at least one image.'; first = first || document.getElementById('images') }
  if (first) first.focus();
  return !first;
};

// Shows API field errors under the matching inputs. Returns any message that has no field to sit under.
RL.applyApiErrors = (form, err, map = {}) => {
  const rest = [], fields = err.fields || {};
  for (const [k, msg] of Object.entries(fields)) {
    const el = form.elements[map[k] || k];
    const box = k === 'prices' ? form.querySelector('[data-price-group]') : el && el.closest && el.closest('.field');
    if (!box) { rest.push(msg); continue }
    let e = box.querySelector(':scope > .field-error');
    if (!e) { e = document.createElement('p'); e.className = 'field-error'; e.setAttribute('role', 'alert'); box.append(e) }
    e.textContent = msg;
    if (k !== 'prices') el.setAttribute('aria-invalid', 'true');
  }
  return Object.keys(fields).length ? rest.join(' ') : err.message;
};

document.querySelectorAll('form[data-validate]').forEach(f => {
  f.noValidate = true;
  f.addEventListener('submit', e => { e.preventDefault(); if (RL.validateForm(f)) f.dispatchEvent(new CustomEvent('rl:valid')) });
});
})();
