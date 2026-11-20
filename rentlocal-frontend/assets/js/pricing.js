(() => {
const RL = window.RL;
RL.UNITS = [['hourly_price', 'hour'], ['daily_price', 'day'], ['weekly_price', 'week'], ['monthly_price', 'month']];
RL.money = n => `${window.RL_CONFIG.CURRENCY} ${Number(n).toLocaleString('en-PK', { maximumFractionDigits: 2 })}`;
RL.fromPrice = l => {
  const p = l.prices || {};
  for (const [key, unit] of [['daily_price', 'day'], ['hourly_price', 'hour'], ['weekly_price', 'week'], ['monthly_price', 'month']])
    if (Number(p[key]) > 0) return { amount: p[key], unit };
  return null;
};
})();
