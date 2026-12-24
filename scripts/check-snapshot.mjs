import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const data = JSON.parse(await readFile(new URL('../web/snapshot.json', import.meta.url), 'utf8'));
const ids = new Set(data.graph.nodes.map(node => node.id));
for (const row of data.graph.edges) {
  assert.ok(ids.has(row.from_id) && ids.has(row.to_id), row.id);
  const source = data.bodies[row.version_id];
  assert.equal(Array.from(source).slice(row.start, row.end).join(''), row.text, row.id);
}
assert.ok(data.chain.every(id => data.graph.edges.some(edge => edge.id === id && edge.status === 'active')));
assert.ok(data.evaluation.temporal.every(row => row.passed));
assert.equal(data.mode, 'saved evidence');
console.log('Snapshot integrity verified');
