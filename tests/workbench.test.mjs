import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';

const data = JSON.parse(await readFile(new URL('../web/snapshot.json', import.meta.url), 'utf8'));
test('saved evidence keeps the temporal fixture separate from public benchmark results', () => {
  assert.equal(data.evaluation.mode, 'fictional fixture verification');
  assert.equal(data.mode, 'saved evidence');
  assert.ok(data.benchmark.n > data.evaluation.temporal.length);
});
test('saved graph chain follows the storage dependency to its region', () => {
  const [first, second] = data.chain.map(id => data.graph.edges.find(edge => edge.id === id));
  assert.equal(first.predicate, 'DEPENDS_ON');
  assert.equal(first.to_id, second.from_id);
  assert.equal(second.predicate, 'RUNS_IN');
  assert.equal(second.to_name, data.answer);
});
