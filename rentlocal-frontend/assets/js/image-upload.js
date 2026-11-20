/* Photo manager. New files are previewed locally and uploaded (multipart) after the listing is saved; existing server photos can be deleted. */
(() => {
const RL = window.RL, C = window.RL_CONFIG, input = document.getElementById('images');
if (!input) return;
const MAX = C.MAX_IMAGES, files = [], existing = [], urls = new Map();
const box = document.getElementById('previews'), err = document.getElementById('images-error');
let onDelete = null;
const total = () => files.length + existing.length;

const fig = (src, alt, label, remove) => {
  const f = document.createElement('figure'), im = new Image(), b = document.createElement('button');
  im.src = src; im.alt = alt; b.type = 'button'; b.textContent = '×'; b.setAttribute('aria-label', label); b.onclick = remove;
  f.append(im, b);
  return f;
};
const draw = () => {
  box.innerHTML = '';
  existing.forEach((e, i) => box.append(fig(e.image, `Photo ${i + 1}`, `Delete photo ${i + 1}`, async () => {
    if (!confirm('Delete this photo? This cannot be undone.')) return;
    try { await onDelete(e); existing.splice(existing.indexOf(e), 1); err.textContent = '' } catch (x) { err.textContent = x.message }
    draw();
  })));
  files.forEach((f, i) => {
    if (!urls.has(f)) urls.set(f, URL.createObjectURL(f));
    box.append(fig(urls.get(f), `New photo ${i + 1}: ${f.name}`, `Remove ${f.name}`, () => { URL.revokeObjectURL(urls.get(f)); urls.delete(f); files.splice(files.indexOf(f), 1); draw() }));
  });
  input.disabled = total() >= MAX;
};

input.addEventListener('change', () => {
  let msg = '';
  for (const f of input.files) {
    if (!/^image\/(jpeg|png|webp)$/.test(f.type)) msg = 'Only JPG, PNG or WebP images are allowed.';
    else if (f.size > C.MAX_IMAGE_MB * 1048576) msg = `${f.name} is over ${C.MAX_IMAGE_MB} MB.`;
    else if (total() >= MAX) msg = `You can have up to ${MAX} photos.`;
    else files.push(f);
  }
  input.value = '';
  draw();
  err.textContent = msg;
});

RL.imageCount = total;
RL.images = {
  files: () => files.slice(),
  setExisting(list, handler) { existing.splice(0, existing.length, ...list); onDelete = handler; draw() },
};
})();
