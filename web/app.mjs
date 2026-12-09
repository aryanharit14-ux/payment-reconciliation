import {parse, compare, money} from './engine.mjs';

const el = id => document.getElementById(id);
const node = (tag, value) => {
  const element = document.createElement(tag);
  element.textContent = value;
  return element;
};
let generation = 0;
let result;
function clear() {
  generation++;
  result = undefined;
  el('report').hidden = true;
  el('status').textContent = '';
  el('rows').replaceChildren();
  el('kind').value = '';
}
function transaction({e,a,difference,reason}) {
  const record = e ?? a;
  const card = document.createElement('details');
  card.className = 'item';
  const summary = document.createElement('summary');
  const badge = node('span',reason);
  badge.className = 'reason';
  summary.append(node('span',record.transaction_ref), badge, node('strong',money(difference)));
  const table = document.createElement('table');
  table.createCaption().textContent = 'Batch ' + record.batch_id;
  const head = table.createTHead().insertRow();
  for (const title of ['Field','Expected','Reported']) head.append(node('th', title));
  const body = table.createTBody();
  for (const [label, format] of [
    ['Booking', r => r.booking_id], ['Amount', r => money(r.amount_paise)],
    ['Fee', r => money(r.fee_paise)], ['Net', r => money(r.amount_paise-r.fee_paise)]
  ]) {
    const row = body.insertRow();
    row.append(node('th',label), node('td',e ? format(e) : '—'), node('td',a ? format(a) : '—'));
  }
  card.append(summary,table);
  return card;
}
function renderRows() {
  const exceptions = result.rows.filter(row => row.reason !== 'Matched');
  el('counts').textContent = exceptions.length + ' discrepancies across ' + result.rows.length + ' transactions.';
  const kind = el('kind').value;
  const visible = kind === '*' ? result.rows : kind ? result.rows.filter(row => row.reason === kind) : exceptions;
  el('counts').textContent += ' Showing ' + visible.length + ' transactions.';
  const list = el('rows');
  list.replaceChildren();
  if (!visible.length) list.append(node('p',kind ? 'No transactions match this filter.' : 'All transactions matched.'));
  let offset = 0;
  const more = node('button','Show more transactions');
  function page() {
    more.remove();
    for (const row of visible.slice(offset,offset+50)) list.append(transaction(row));
    offset += 50;
    if (offset < visible.length) list.append(more);
  }
  more.onclick = page;
  page();
}
async function start(sample) {
  clear();
  const token = generation;
  const files = [el('expected'),el('actual')];
  try {
    if (sample) files.forEach(input => { input.value = ''; });
    const names = ['marketplace','provider'];
    const records = await Promise.all(files.map(async (input,i) => {
      const file = input.files[0];
      let contents;
      if (sample) {
        const response = await fetch('/api/desk?action=' + names[i]);
        if (response.status === 401) { location.replace('/'); throw Error('Please sign in again.'); }
        if (!response.ok) throw Error('Could not load the sample.');
        contents = await response.text();
      } else {
        if (!file) throw Error('Choose both CSV files to compare.');
        if (file.size > 5*1024*1024) throw Error('Each CSV must be 5 MiB or smaller.');
        contents = await file.text();
      }
      try { return parse(contents); }
      catch (error) { throw Error((i === 0 ? 'Marketplace records: ' : 'Provider settlement: ') + error.message); }
    }));
    if (token !== generation) return;
    result = compare(...records);
    for (const id of ['exp','act','delta']) el(id).textContent = money(result[id]);
    el('source').textContent = sample ? 'Sample settlement' : 'Your files';
    el('report').hidden = false;
    renderRows();
  } catch (error) {
    if (token === generation) el('status').textContent = error.message;
  }
}
for (const id of ['expected','actual']) el(id).onchange = clear;
el('kind').onchange = renderRows;
el('run').onclick = () => start(false);
el('sample').onclick = () => start(true);
start(true);
