(async () => {
  const s = document.getElementById('search-cat');
  if (!s) return;
  s.innerHTML = RL.categoryOptions('All categories');
  await RL.loadCategories();
  s.innerHTML = RL.categoryOptions('All categories');
})();
