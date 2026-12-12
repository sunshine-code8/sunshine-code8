'use strict';

const byId = id => document.getElementById(id);
const hour = 3600000;
const day = 24 * hour;
const poll = 30000;
const fmt = (key, options) => new Date(key).toLocaleDateString('en-GB', { ...options, timeZone: 'UTC' });
const shanghai = ms => new Date(ms + 8 * hour).toISOString();
const dateKey = ms => shanghai(ms).slice(0, 10);
const clock = ms => shanghai(ms).slice(11, 19);
const todayUTC = () => Date.parse(dateKey(Date.now()));
const firstMonth = today => {
  const d = new Date(today);
  return Date.UTC(d.getUTCFullYear(), d.getUTCMonth() - 11, 1);
};

let records, lastCheck = 0, busy = false, daily = false, lastDraw = '', retryAt = 0;

async function fetchPublic(today) {
  const from = new Date(firstMonth(today)).toISOString().slice(0, 10);
  const to = new Date(today).toISOString().slice(0, 10);
  const q = 'author:sunshine-code8 is:public author-date:' + from + '..' + to;
  const result = [];
  for (let page = 1; page <= 10; page++) {
    const params = new URLSearchParams({ q, sort: 'author-date', order: 'desc', per_page: 100, page });
    const response = await fetch('https://api.github.com/search/commits?' + params, {
      cache: 'no-store', credentials: 'omit', signal: AbortSignal.timeout(15000)
    });
    if (!response.ok) {
      if ([403, 429].includes(response.status)) {
        retryAt = Math.max(Number(response.headers.get('x-ratelimit-reset')) * 1000, Date.now() + 60000);
      }
      throw new Error('Unavailable');
    }
    const data = await response.json();
    if (data.incomplete_results || !Number.isInteger(data.total_count) || data.total_count > 1000) {
      throw new Error('Incomplete result');
    }
    for (const item of data.items) {
      const stamp = Date.parse(item.commit.author.date);
      if (item.repository.private !== false || !Number.isFinite(stamp)) throw new Error('Unexpected result');
      result.push(stamp);
    }
    if (result.length === data.total_count) return result.sort((a, b) => b - a);
    if (data.items.length < 100) break;
  }
  throw new Error('Incomplete result');
}

function updateChart() {
  byId('year').setAttribute('aria-pressed', String(!daily));
  byId('month').setAttribute('aria-pressed', String(daily));
  if (!records) return;
  const today = todayUTC();
  const signature = [daily, today, ...records].join(',');
  if (lastDraw === signature) return;
  const start = daily ? today - 29 * day : firstMonth(today);
  const dates = Array.from({ length: daily ? 30 : 12 }, (_, i) => {
    const d = new Date(start);
    if (daily) d.setUTCDate(d.getUTCDate() + i);
    else d.setUTCMonth(d.getUTCMonth() + i);
    return d.toISOString().slice(0, 10);
  });
  const inRange = records.filter(t => t >= start - 8 * hour && t < today + 16 * hour);
  const keys = inRange.map(dateKey);
  const bins = dates.map(date => keys.filter(key => daily ? key === date : key.startsWith(date.slice(0, 7))).length);
  const max = Math.max(1, ...bins);
  const formatDay = d => fmt(d, {day:'numeric', month:'short', year:'numeric'});
  byId('total').textContent = inRange.length.toLocaleString('en');
  byId('active').textContent = new Set(keys).size;
  byId('latest').textContent = keys.length ? formatDay(keys[0]) + ' · ' + clock(inRange[0]).slice(0, 5) : '—';
  byId('period').textContent = formatDay(start) + ' – ' + formatDay(today);
  const chart = byId('chart');
  chart.classList.toggle('daily', daily);
  const fragment = document.createDocumentFragment();
  const buttons = dates.map((date, i) => {
    const count = bins[i];
    const name = daily ? formatDay(date) : fmt(date, {month:'long', year:'numeric'});
    const button = document.createElement('button');
    const description = name + ' · ' + count + (count === 1 ? ' commit' : ' commits');
    button.setAttribute('aria-label', description);
    button.classList.toggle('zero', !count);
    button.style.setProperty('--height', 71 * count / max + '%');
    const tick = daily ? (i % 6 === 0 || i === 29 ? date.slice(-2) : '') : fmt(date, {month:'short'});
    for (const [cls, value] of [['count',count], ['column',''], ['tick',tick]]) {
      const part = document.createElement('span');
      part.className = cls;
      part.textContent = value;
      button.append(part);
    }
    function select() {
      for (const other of buttons) other.classList.toggle('selected', other === button);
      byId('detail').textContent = description;
    }
    for (const type of ['click','focus','pointerenter']) button.addEventListener(type, select);
    fragment.append(button);
    return button;
  });
  chart.replaceChildren(fragment);
  buttons.at(-1).click();
  lastDraw = signature;
}

async function refresh() {
  const now = Date.now();
  if (busy || document.hidden || now - lastCheck < 3000 || now < retryAt) return;
  busy = true;
  byId('refresh').disabled = true;
  byId('state').textContent = 'Checking GitHub';
  try {
    records = await fetchPublic(todayUTC());
    updateChart();
    byId('fallback').hidden = byId('error').hidden = true;
    byId('summary').hidden = document.querySelector('figure').hidden = false;
    byId('updated').textContent = 'Checked ' + clock(Date.now()) + ' · UTC+8';
    byId('state').textContent = 'Live · 30s';
    byId('state').className = 'live';
  } catch {
    byId('state').className = '';
    byId('state').textContent = 'Retrying soon';
    byId('error').hidden = false;
    byId('error').textContent = 'GitHub data is unavailable. ' + (records ? 'Showing the last successful check.' : 'Showing the latest profile snapshot.');
    if (!records) {
      byId('summary').hidden = document.querySelector('figure').hidden = true;
      byId('fallback').src = 'https://raw.githubusercontent.com/sunshine-code8/sunshine-code8/activity/activity.svg';
      byId('fallback').hidden = false;
    }
  } finally {
    busy = false;
    lastCheck = Date.now();
    byId('refresh').disabled = false;
  }
}

byId('refresh').addEventListener('click', refresh);
byId('month').addEventListener('click', () => { daily = true; updateChart(); });
byId('year').addEventListener('click', () => { daily = false; updateChart(); });
document.addEventListener('visibilitychange', refresh);
window.setInterval(refresh, poll);
refresh();
