import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {parse,compare,money} from '../web/engine.mjs';
const header = 'batch_id,booking_id,transaction_ref,amount_paise,fee_paise\n';
const file = (...rows) => parse(header+rows.join('\n'));
test('100-transaction sample reconciles to the documented shortfall', () => {
  const maps = ['marketplace_records.csv','settlement_batch_001.csv'].map(name =>
    parse(readFileSync(new URL('../web/examples/'+name,import.meta.url),'utf8'))
  );
  assert.deepEqual(maps.map(records => records.size), [100,100]);
  const result = compare(...maps);
  assert.equal(result.rows.length,100);
  assert.equal(money(result.delta),'−₹217.50');
  const differences = result.rows.filter(r => r.reason !== 'Matched');
  assert.deepEqual(differences.map(r => [r.e.transaction_ref,r.reason]), [
    ['P-1012','Amount mismatch'], ['P-1027','Fee mismatch'], ['P-1046','Amount mismatch'],
    ['P-1062','Fee mismatch'], ['R-1080','Amount mismatch'], ['P-1093','Booking mismatch']
  ]);
});
test('handles absent records, booking differences, refunds and amount differences', () => {
  const left = file('x,B,A,9,0','x,B,B,-8,0','x,B,C,9,0');
  const right = file('x,Q,A,9,0','x,B,B,-7,0','y,B,C,9,0');
  assert.deepEqual(compare(left,right).rows.map(r=>r.reason),['Booking mismatch','Amount mismatch','Missing settlement','Unexpected settlement']);
});
test('validates records and retains integer precision', () => {
  assert.throws(()=>file('x,B,A,2,0','x,B,A,2,0'),/duplicate/);
  assert.throws(()=>file('x,B,A,2,-1'),/nonnegative/);
  assert.throws(()=>file('x,B,A,1.5,0'),/integer/);
  assert.equal([...file('x,"B, C",A,9007199254740993,0').values()][0].amount_paise,9007199254740993n);
});
