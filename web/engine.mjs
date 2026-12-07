const fields = ['batch_id','booking_id','transaction_ref','amount_paise','fee_paise'];

function csvRows(source) {
  const rows = [];
  let row = [], field = '', quoted = false, closed = false;
  const finish = () => { row.push(field); field = ''; closed = false; };
  for (let i = 0; i < source.length; i++) {
    const c = source[i];
    if (quoted) {
      if (c !== '"') field += c;
      else if (source[i+1] === '"') { field += '"'; i++; }
      else { quoted = false; closed = true; }
    } else if (c === ',') finish();
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && source[i+1] === '\n') i++;
      finish(); rows.push(row); row = [];
    } else if (c === '"' && !field && !closed) quoted = true;
    else if (c === '"' || closed) throw Error('Invalid CSV quoting.');
    else field += c;
  }
  if (quoted) throw Error('Unclosed CSV quote.');
  if (field || row.length || closed) { finish(); rows.push(row); }
  return rows;
}

export function parse(source) {
  const [header = [], ...rows] = csvRows(source.replace(/^\uFEFF/, ''));
  if (header.length !== fields.length || !fields.every(k => header.includes(k))) throw Error('Check the five required column headers.');
  const entries = new Map();
  for (const [i, cells] of rows.entries()) {
    if (cells.length === 1 && !cells[0]) continue;
    const fail = msg => { throw Error('Record ' + (i+2) + ': ' + msg); };
    if (cells.length !== fields.length) fail('unexpected column count.');
    const r = Object.fromEntries(header.map((k,j) => [k,cells[j].trim()]));
    for (const k of fields.slice(0,3)) if (!r[k] || r[k].length > 150) fail('invalid ' + k);
    for (const k of fields.slice(3)) {
      if (!/^-?\d{1,19}$/.test(r[k])) fail('use integer paise for ' + k);
      r[k] = BigInt(r[k]);
      if (r[k] < -(2n**63n) || r[k] >= 2n**63n) fail('amount outside supported range.');
    }
    if (r.fee_paise < 0n) fail('fee must be nonnegative.');
    const key = JSON.stringify([r.batch_id,r.transaction_ref]);
    if (entries.has(key)) fail('duplicate transaction reference within a batch.');
    entries.set(key,r);
  }
  if (!entries.size) throw Error('File contains no transactions.');
  return entries;
}

export function compare(expected, actual) {
  const rows = [];
  let exp = 0n, act = 0n;
  for (const key of new Set([...expected.keys(), ...actual.keys()])) {
    const e = expected.get(key), a = actual.get(key);
    const left = e ? e.amount_paise-e.fee_paise : 0n;
    const right = a ? a.amount_paise-a.fee_paise : 0n;
    let reason = 'Matched';
    if (!a) reason = 'Missing settlement';
    else if (!e) reason = 'Unexpected settlement';
    else if (e.booking_id !== a.booking_id) reason = 'Booking mismatch';
    else if (e.amount_paise !== a.amount_paise) reason = 'Amount mismatch';
    else if (e.fee_paise !== a.fee_paise) reason = 'Fee mismatch';
    rows.push({e,a,reason,difference:right-left});
    exp += left; act += right;
  }
  return {rows,exp,act,delta:act-exp};
}
export function money(n) {
  const v=n<0n?-n:n;
  return (n<0n?'−':'')+'₹'+(v/100n).toLocaleString('en-IN')+'.'+String(v%100n).padStart(2,'0');
}
