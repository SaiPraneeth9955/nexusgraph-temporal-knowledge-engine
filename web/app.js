const view = document.querySelector('#view');
const navigation = document.querySelector('#navigation');
const routes = {
  explorer: ['Knowledge Explorer', 'network', 'Explore entities, relationships and the source records behind them.'],
  reasoning: ['Reasoning Desk', 'route', 'Follow a multi-hop question from supporting passages to an answer.'],
  temporal: ['Temporal Atlas', 'clock', 'Compare when a claim was valid with when it entered the record.'],
  extraction: ['Extraction Studio', 'extract', 'Inspect typed mentions and the evidence span for each assertion.'],
  corpus: ['Corpus Registry', 'docs', 'Browse immutable document versions and their source text.'],
  retrieval: ['Retrieval Lab', 'search', 'Compare ranked passages and how each method found them.'],
  evaluation: ['Evaluation Bench', 'chart', 'Review the measured outcomes and their underlying cases.'],
};
const shapes = {
  network: '<circle cx="12" cy="5" r="2.4"/><circle cx="5" cy="17" r="2.4"/><circle cx="19" cy="17" r="2.4"/><path d="m11 7-5 8m7-8 5 8M8 17h8"/>',
  route: '<circle cx="5" cy="5" r="2"/><circle cx="19" cy="19" r="2"/><path d="M5 7v8a4 4 0 0 0 4 4h8M10 5h8m-3-3 3 3-3 3"/>',
  clock: '<circle cx="12" cy="12" r="8"/><path d="M12 7v5l3 2"/>',
  extract: '<path d="M8 5H5v14h3m8-14h3v14h-3M9 12h6m-3-3v6"/>',
  docs: '<path d="M7 3h7l4 4v13H7zM14 3v5h4M10 12h5m-5 4h5"/>',
  search: '<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 4.5 4.5"/>',
  chart: '<path d="M4 4v16h16M8 15v-3m4 3V9m4 6V6"/>',
  Service: '<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M8 10h8m-8 4h8"/>',
  Team: '<circle cx="9" cy="9" r="2.4"/><path d="M4 18c0-4 10-4 10 0m1-11a2.4 2.4 0 0 1 0 4.8m1 3.2c2 0 4 1 4 3"/>',
  Person: '<circle cx="12" cy="8" r="3"/><path d="M5 19c0-6 14-6 14 0"/>',
  Region: '<path d="M18 10c0 5-6 10-6 10s-6-5-6-10a6 6 0 1 1 12 0Z"/><circle cx="12" cy="10" r="2"/>',
  Document: '<path d="M7 3h7l4 4v13H7zM14 3v5h4M10 12h5m-5 4h5"/>',
};
const colors = {Service: '#a7dd9a', Team: '#a9c9f7', Person: '#d0b9f0', Region: '#efd091', Document: '#93d8d3'};
const label = value => String(value).toLowerCase().replaceAll('_', ' ');
const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const svg = key => '<svg class="ico" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">' + shapes[key] + '</svg>';
const button = (text, attrs = '', css = '') => '<button type="button" class="button ' + css + '" ' + attrs + '>' + text + '</button>';
const chip = text => '<span class="chip' + (['conflict','retracted','missing'].includes(text) ? ' alert' : '') + '">' + escape(text) + '</span>';
const pct = n => (n * 100).toFixed(1) + '%';
const panel = (title, body, css = '') => '<section class="panel ' + css + '"><header class="panel-head"><h2>' + title + '</h2></header><div class="panel-body">' + body + '</div></section>';
const keyed = value => escape(value);
const edgeName = edge => edge.from_name + ' → ' + edge.to_name;
const layouts = {
  'Beacon Gateway': [.46,.41], 'Signal Relay': [.28,.22], 'Sentinel Monitor': [.62,.19],
  'Harbor Store': [.13,.56], 'North Quay': [.78,.39], 'West Basin': [.26,.78],
  'Atlas Platform': [.38,.64], 'Edge Reliability': [.67,.57], 'Risk Engineering': [.83,.20],
  'Data Operations': [.13,.30], 'Mira Chen': [.82,.73], 'Owen Park': [.46,.81],
  'Inez Rao': [.09,.14], 'Jo Vale': [.87,.12], 'Beacon Runbook': [.58,.77],
  'Relay Runbook': [.13,.15], 'Atlas': [.25,.56], 'Shadow Relay': [.58,.72],
  'Harbor': [.16,.84], 'Quay Cache': [.10,.70], 'Continuity Plan': [.16,.40],
};
const state = {
  page: 'explorer', selected: null, selectedEdge: null, version: null,
  search: '', relation: '', list: false, expanded: false, onlyPath: false,
  valid: '', recorded: '', live: false, liveAvailable: false, method: 'graph',
  liveResult: null, busy: false, notice: '',
};
let snapshot;
let activeGraph;
let cleanupGraph = () => {};
let pendingGraph = 0;

function route() {
  const key = location.hash.slice(1);
  return Object.hasOwn(routes, key) ? key : 'explorer';
}

function graphRows() {
  if (state.live) return activeGraph.edges;
  const eligible = snapshot.graph.edges.filter(edge => edge.recorded_on <= state.recorded);
  const latest = new Map();
  for (const row of snapshot.documents) {
    if (row.recorded_on <= state.recorded && (!latest.has(row.document_id) ||
        latest.get(row.document_id) < row.recorded_on)) latest.set(row.document_id, row.recorded_on);
  }
  const rows = eligible.map(edge => ({...edge, status:
    edge.recorded_on !== latest.get(edge.document_id) ? 'superseded' :
    !edge.valid_from ? 'undated' :
    edge.valid_from > state.valid || (edge.valid_to && state.valid >= edge.valid_to) ?
      'outside interval' : 'active',
  }));
  const revoked = new Set(rows.filter(row => row.status === 'active' && row.predicate === 'RETRACTS_OWNERSHIP')
    .map(row => row.from_id + row.to_id));
  const owners = new Map();
  for (const row of rows) {
    if (row.predicate !== 'OWNS' || row.status !== 'active') continue;
    if (revoked.has(row.from_id + row.to_id)) {
      row.status = 'retracted';
      continue;
    }
    if (!owners.has(row.to_id)) owners.set(row.to_id, new Set());
    owners.get(row.to_id).add(row.from_id);
  }
  for (const row of rows) {
    if (row.predicate === 'OWNS' && row.status === 'active' && owners.get(row.to_id)?.size > 1)
      row.status = 'conflict';
  }
  return rows;
}

const nodes = () => (state.live ? activeGraph : snapshot.graph).nodes;

function graphScope() {
  const results = graphRows().filter(row => ['active', 'conflict'].includes(row.status) &&
    row.predicate !== 'RETRACTS_OWNERSHIP' && (!state.relation || row.predicate === state.relation));
  let ids = new Set(nodes().map(row => row.id));
  if (state.onlyPath) {
    ids = new Set(results.filter(row => snapshot.chain.includes(row.id)).flatMap(row => [row.from_id,row.to_id]));
  } else if (state.search) {
    ids = new Set(nodes().filter(row => row.name.toLowerCase().includes(state.search.toLowerCase()))
      .map(row => row.id));
    for (const row of results.filter(row => ids.has(row.from_id) || ids.has(row.to_id))) {
      ids.add(row.from_id);
      ids.add(row.to_id);
    }
  } else if (!state.expanded && state.selected) {
    ids = new Set([state.selected]);
    for (const row of results.filter(row => row.from_id === state.selected || row.to_id === state.selected)) {
      ids.add(row.from_id);
      ids.add(row.to_id);
    }
    for (const row of results.filter(row => ids.has(row.from_id) || ids.has(row.to_id))) {
      ids.add(row.from_id);
      ids.add(row.to_id);
    }
  }
  const edgeSet = results.filter(row => ids.has(row.from_id) && ids.has(row.to_id) &&
    (!state.onlyPath || snapshot.chain.includes(row.id)));
  const included = new Set(edgeSet.flatMap(row => [row.from_id, row.to_id]));
  for (const id of ids) {
    if ((state.search && nodes().find(node => node.id === id)?.name.toLowerCase().includes(state.search.toLowerCase()))
        || (id === state.selected && !state.onlyPath)) included.add(id);
  }
  const shown = nodes().filter(node => included.has(node.id)).slice(0, 36);
  const shownIds = new Set(shown.map(node => node.id));
  return {nodes: shown, edges: edgeSet.filter(row => shownIds.has(row.from_id) && shownIds.has(row.to_id))};
}

function dates() {
  return '<div class="filters"><label class="field inline">Valid on <input type="date" data-date="valid" value="' +
    keyed(state.valid) + '" required></label><label class="field inline">Known on <input type="date" data-date="recorded" value="' +
    keyed(state.recorded) + '" required></label></div>';
}

function timeline() {
  const counts = new Map();
  for (const doc of snapshot.documents) counts.set(doc.recorded_on, (counts.get(doc.recorded_on) ?? 0) + 1);
  const points = [...counts].sort().map(([date, count]) =>
    '<button type="button" class="timeline-point" data-known="' + keyed(date) + '" aria-label="Known on ' + keyed(date) +
    ', ' + count + ' document versions" aria-pressed="' + (date === state.recorded) + '"><i aria-hidden="true" style="--bar:' +
    Math.min(34, 12 + count * 8) + 'px"></i>' + escape(date) + '</button>').join('');
  return '<section class="panel timeline"><header class="panel-head"><h2>' + svg('clock') +
    ' Recorded timeline</h2>' + dates() + '</header><div class="panel-body"><div class="timeline-points">' +
    points + '</div></div></section>';
}

function assertButton(edge, selected = false) {
  return '<li><button type="button" data-edge="' + keyed(edge.id) + '" aria-pressed="' + selected + '"><span>' +
    escape(edgeName(edge)) + '<small>' + escape(label(edge.predicate)) + '</small></span>' +
    chip(edge.status) + '</button></li>';
}

function inspector() {
  const entity = nodes().find(row => row.id === state.selected);
  if (!entity) return panel('Evidence inspector', '<p class="empty">Select an entity or relationship to inspect its source.</p>', 'inspector');
  const current = graphRows().filter(row => [row.from_id,row.to_id].includes(entity.id));
  const ordered = current.slice().sort((a,b) => {
    const priority = row => ({active: 0, conflict: 0, retracted: 1, undated: 2})[row.status] ?? 3;
    return priority(a)-priority(b);
  });
  const edge = ordered.find(row => row.id === state.selectedEdge) ?? ordered[0];
  const shown = edge && !ordered.slice(0,5).includes(edge) ? [edge, ...ordered.slice(0,4)] : ordered.slice(0,5);
  return '<section class="panel inspector"><header class="panel-head"><h2>Evidence inspector</h2>' +
    chip('Entity') + '</header><div class="panel-body"><div class="entity-title"><span class="icon-wrap">' + svg(entity.kind) +
    '</span><div><h2>' + escape(entity.name) + '</h2><small>' + escape(entity.kind) + ' · ' + current.length +
    ' source assertions</small></div></div><div class="inspector-actions">' +
    button(state.expanded ? 'Focus neighborhood' : 'Expand network', 'data-expand', 'subtle') +
    button('View history', 'data-route="temporal"', 'subtle') +
    '</div><p class="label">Connected assertions</p><ul class="relations">' +
    (shown.map(row => assertButton(row, row.id === edge?.id)).join('') || '<li class="empty">No assertions in this snapshot.</li>') +
    '</ul>' + (edge ? '<div style="margin-top:14px"><p class="label">Source passage</p><blockquote class="quote">' +
    escape(edge.text) + '</blockquote><button type="button" class="link-button" data-source="' + keyed(edge.version_id) +
    '" data-span="' + keyed(edge.id) + '">' + escape(edge.title) + ' ↗</button><small>Recorded ' +
    escape(edge.recorded_on) + '</small></div>' : '') + '</div></section>';
}

function explorer() {
  const scope = graphScope();
  const relations = [...new Set(graphRows().map(row => row.predicate))].sort();
  const options = relations.map(item => '<option value="' + keyed(item) + '"' +
    (state.relation === item ? ' selected' : '') + '>' + escape(label(item)) + '</option>').join('');
  const table = '<div class="table-scroll"><table><thead><tr><th scope="col">Entity</th><th scope="col">Type</th>' +
    '<th scope="col">Connections</th></tr></thead><tbody>' + scope.nodes.map(node =>
      '<tr' + (state.selected === node.id ? ' class="selected"' : '') +
      '><td><button type="button" class="link-button" data-node="' + keyed(node.id) + '">' + escape(node.name) +
      '</button></td><td>' + escape(node.kind) + '</td><td>' +
      scope.edges.filter(row => [row.from_id,row.to_id].includes(node.id)).length + '</td></tr>').join('') +
    '</tbody></table>' + (scope.nodes.length ? '' : '<p class="empty">No matching entities.</p>') + '</div>';
  const canvas = '<div class="graph-stage" id="stage" tabindex="0" role="region" aria-label="Graph camera. Use arrow keys to pan"><canvas aria-hidden="true"></canvas><div class="graph-nodes"></div>' +
    '<div class="graph-overlay">' + scope.nodes.length + ' entities · ' + scope.edges.length + ' relationships</div>' +
    (scope.nodes.length ? '' : '<p class="empty" style="margin-top:34px">No matching entities.</p>') +
    '<div class="graph-controls" aria-label="Graph camera"><button type="button" data-camera="out" aria-label="Zoom out">−</button>' +
    '<button type="button" data-camera="in" aria-label="Zoom in">+</button><button type="button" data-camera="reset" aria-label="Reset graph view">⌖</button></div></div>';
  return '<div class="explorer"><section class="graph-card" aria-label="Graph results"><div class="toolbar">' +
    '<form class="search-box" id="search-form" role="search">' + svg('search') +
    '<input class="search" name="entity" type="search" value="' + keyed(state.search) +
    '" placeholder="Find an entity" aria-label="Find an entity" list="entity-names"><datalist id="entity-names">' +
    nodes().map(row => '<option value="' + keyed(row.name) + '"></option>').join('') + '</datalist>' +
    '<button class="button" type="submit">Find</button></form><select class="pick" id="relationship" aria-label="Relationship filter">' +
    '<option value="">All relationships</option>' + options + '</select><div class="segment" aria-label="Graph display">' +
    '<button type="button" data-list="false" aria-pressed="' + !state.list + '">Graph</button>' +
    '<button type="button" data-list="true" aria-pressed="' + state.list + '">List</button></div></div>' +
    (state.list ? table : canvas) + '<footer class="graph-footer">' +
    Object.keys(colors).map((type, i) => '<span class="legend"><span class="dot" style="--node-color:' +
      ['#44704f','#486b9c','#77589d','#886225','#357875'][i] + '"></span>' + type + '</span>').join('') +
    (state.onlyPath ? button('Clear path', 'data-highlight="false"') : '') +
    '</footer></section>' + inspector() + '</div>' + timeline();
}

function mountGraph() {
  const stage = document.querySelector('#stage');
  if (!stage) return;
  const canvas = stage.querySelector('canvas');
  const context = canvas.getContext('2d');
  const group = stage.querySelector('.graph-nodes');
  const scope = graphScope();
  const positions = new Map();
  const points = new Map();
  const camera = {x:0, y:0, scale:1};
  let width = 1, height = 1, frame = 0, moving;
  scope.nodes.forEach((row, index) => {
    const fallback = [.5 + .36 * Math.cos(index * 2.39996), .51 + .33 * Math.sin(index * 2.39996)];
    const chain = snapshot.chain.map(id => snapshot.graph.edges.find(edge => edge.id === id));
    const pathNodes = [chain[0]?.from_id, ...chain.map(edge => edge?.to_id)];
    const pathPosition = state.onlyPath ? pathNodes.indexOf(row.id) : -1;
    positions.set(row.id, pathPosition >= 0 ? [.22 + .28 * pathPosition, .44 + .08 * (pathPosition % 2)] :
      layouts[row.name] ?? fallback);
    const node = document.createElement('button');
    node.className = 'graph-node';
    node.type = 'button';
    node.dataset.node = row.id;
    node.dataset.kind = row.kind;
    node.style.setProperty('--node-color', colors[row.kind] ?? colors.Service);
    node.setAttribute('aria-label', row.name + ', ' + row.kind);
    node.setAttribute('aria-pressed', String(row.id === state.selected));
    node.innerHTML = '<span class="shape">' + (shapes[row.kind] ? svg(row.kind) : '') + '</span><span>' + escape(row.name) + '</span>';
    group.append(node);
    points.set(row.id, node);
  });

  function renderFrame() {
    frame = 0;
    context.clearRect(0,0,width,height);
    const anchors = new Map();
    for (const [id, [x, y]] of positions) {
      const sx = (x - .5) * width * camera.scale + width / 2 + camera.x;
      const sy = (y - .5) * height * camera.scale + height / 2 + camera.y;
      const node = points.get(id);
      node.style.left = sx + 'px';
      node.style.top = (sy + 8) + 'px';
      anchors.set(id, [sx, sy]);
    }
    const pair = new Set();
    for (const row of scope.edges) {
      const key = [row.from_id,row.to_id].sort().join(':');
      if (pair.has(key)) continue;
      pair.add(key);
      const [ax,ay] = anchors.get(row.from_id);
      const [bx,by] = anchors.get(row.to_id);
      const strong = state.onlyPath || [row.from_id,row.to_id].includes(state.selected);
      context.strokeStyle = row.status === 'conflict' ? '#e6b977' : strong ? '#96bca2' : '#557464';
      context.lineWidth = strong ? 1.5 : 1;
      context.setLineDash(row.status === 'conflict' ? [5,4] : []);
      context.beginPath();
      context.moveTo(ax,ay);
      context.lineTo(bx,by);
      context.stroke();
      const distance = Math.hypot(bx-ax,by-ay);
      if (distance > 64) {
        const ux = (bx-ax)/distance, uy = (by-ay)/distance;
        const x = bx - ux * 24, y = by - uy * 24;
        context.setLineDash([]);
        context.beginPath();
        context.moveTo(x - ux * 5 - uy * 3, y - uy * 5 + ux * 3);
        context.lineTo(x,y);
        context.lineTo(x - ux * 5 + uy * 3, y - uy * 5 - ux * 3);
        context.stroke();
      }
      if (strong && distance > 96 && width > 550) {
        const text = label(row.predicate);
        context.font = '10px Cascadia Mono, Consolas, monospace';
        const box = context.measureText(text).width + 12;
        const centerX = (ax + bx) / 2, centerY = (ay + by) / 2;
        context.fillStyle = '#1b3027';
        context.fillRect(centerX - box/2, centerY - 8, box, 15);
        context.textAlign = 'center'; context.textBaseline = 'middle'; context.fillStyle = '#d2e2d3';
        context.fillText(text,centerX,centerY);
      }
    }
  }
  const refresh = () => { if (!frame) frame = requestAnimationFrame(renderFrame); };
  function resizeGraph() {
    width = stage.clientWidth; height = stage.clientHeight;
    const ratio = Math.min(devicePixelRatio, 2);
    canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio);
    context.setTransform(ratio,0,0,ratio,0,0);
    renderFrame();
  }
  resizeGraph();
  const observer = new ResizeObserver(resizeGraph);
  observer.observe(stage);

  function zoom(factor, x = width/2, y = height/2) {
    const prior = camera.scale;
    camera.scale = Math.max(.65, Math.min(2.8, prior * factor));
    const change = camera.scale / prior;
    camera.x = x - width/2 - (x - width/2 - camera.x) * change;
    camera.y = y - height/2 - (y - height/2 - camera.y) * change;
    refresh();
  }

  stage.addEventListener('keydown', event => {
    if (event.target !== stage) return;
    const movement = {ArrowLeft:[40,0],ArrowRight:[-40,0],ArrowUp:[0,40],ArrowDown:[0,-40]}[event.key];
    if (!movement) return;
    event.preventDefault();
    camera.x += movement[0];
    camera.y += movement[1];
    refresh();
  });
  stage.addEventListener('wheel', event => {
    if (!event.ctrlKey && !event.metaKey) return;
    event.preventDefault();
    const rect = stage.getBoundingClientRect();
    zoom(event.deltaY < 0 ? 1.12 : 1/1.12,event.clientX - rect.left,event.clientY - rect.top);
  }, {passive:false});
  stage.addEventListener('pointerdown', event => {
    if (event.button !== 0 || event.target.closest('button')) return;
    moving = {x:event.clientX-camera.x,y:event.clientY-camera.y,id:event.pointerId};
    stage.setPointerCapture(event.pointerId);
    stage.classList.add('is-dragging');
  });
  stage.addEventListener('pointermove', event => {
    if (moving?.id !== event.pointerId) return;
    camera.x = event.clientX-moving.x; camera.y = event.clientY-moving.y;
    refresh();
  });
  for (const name of ['pointerup','pointercancel','lostpointercapture']) stage.addEventListener(name, event => {
    if (moving?.id !== event.pointerId) return;
    moving = null;
    stage.classList.remove('is-dragging');
  });
  stage.addEventListener('click', event => {
    const action = event.target.closest('[data-camera]')?.dataset.camera;
    if (action === 'in') zoom(1.25);
    if (action === 'out') zoom(.8);
    if (action === 'reset') { camera.x=0; camera.y=0; camera.scale=1; refresh(); }
  });
  cleanupGraph = () => { observer.disconnect(); cancelAnimationFrame(frame); };
}


function temporal() {
  const rows = graphRows().filter(row => !state.selected || [row.from_id,row.to_id].includes(state.selected));
  const options = '<option value="">All entities</option>' + nodes().map(node => '<option value="' +
    keyed(node.id) + '"' + (state.selected === node.id ? ' selected' : '') + '>' + escape(node.name) + '</option>').join('');
  const table = '<div class="table-scroll"><table><thead><tr><th scope="col">Assertion</th><th scope="col">Valid interval</th>' +
    '<th scope="col">Recorded</th><th scope="col">State</th><th scope="col">Evidence</th></tr></thead><tbody>' + rows.map(row =>
      '<tr><td><strong>' + escape(edgeName(row)) + '</strong><small>' + escape(label(row.predicate)) +
      '</small></td><td class="mark-code">' + escape(row.valid_from ?? 'Unknown') + '<br>' +
      escape(row.valid_to ?? 'Open end') + '</td><td class="mark-code">' + escape(row.recorded_on) +
      '</td><td>' + chip(row.status) + '</td><td>' + sourceLink(row) + '</td></tr>').join('') +
    '</tbody></table>' + (rows.length ? '' : '<p class="empty">No assertions for this selection and recorded date.</p>') + '</div>';
  return timeline() + '<div style="margin-top:14px">' + panel('Assertion history', '<label class="field" style="max-width:250px">Entity' +
    '<select id="temporal-entity">' + options + '</select></label><div style="margin-top:12px">' + table + '</div>') + '</div>';
}

function sourceLink(row) {
  return '<button type="button" class="link-button" data-source="' +
    keyed(row.version_id) + '" data-span="' + keyed(row.id) + '">' + escape(row.title) + '</button>';
}

function reasoning() {
  const live = state.liveResult;
  const traces = live?.evidence ?? (!state.live ? snapshot.traces.graph.evidence : []);
  const chain = state.live ?
    (live?.paths ?? []).reduce((best, path) => path.length > best.length ? path : best, []) : snapshot.chain;
  const rows = chain.map(id => graphRows().find(item => item.id === id)).filter(Boolean);
  const examples = !state.live ? '<p class="help">Saved deterministic demonstration. The answer below is labeled by the fictional fixture.</p>' :
    '<p class="help">Queries run on the local graph. Enable generation to request an extractive answer from Ollama.</p>';
  const form = state.live ? '<form class="query" id="query-form"><label class="field">Question<input name="question" maxlength="500" required value="' +
    keyed(live?.question ?? snapshot.question) + '"></label><label class="field inline"><input type="checkbox" name="generate"> Generate with Ollama</label>' +
    '<button type="submit" class="button primary"' + (state.busy ? ' disabled' : '') + '>' +
    (state.busy ? 'Running…' : 'Run query') + '</button></form>' : '<h2>' + escape(snapshot.question) + '</h2>';
  const answer = state.live ? live?.generation?.answer : snapshot.answer;
  const status = state.live ? live?.generation?.status ?? (live ? 'retrieval only' : '') : 'fixture reference';
  return '<div class="contained">' + panel('Question and answer', '<div class="stack">' + examples + form +
    (state.notice ? '<p role="status">' + escape(state.notice) + '</p>' : '') +
    (status ? '<div><span class="label">Answer · ' + escape(status) + '</span>' +
      (answer ? '<p class="answer">' + escape(answer) + '</p>' : '<p class="help">No answer returned.</p>') + '</div>' : '') +
    (rows.length ? '<div><p class="label">Evidence chain</p><ol class="relations">' + rows.map(row =>
      '<li><blockquote class="quote">' + escape(row.text) + '</blockquote>' + sourceLink(row) + '</li>').join('') + '</ol></div>' : '') +
    (!state.live ? button(svg('network') + ' View path on graph', 'data-highlight="true"', 'primary') : '') +
    '</div>') + panel('Retrieved passages', traces.length ? passageList(traces) : '<p class="empty">Run a query to inspect evidence.</p>') + '</div>';
}

function passageList(rows) {
  return '<ol class="plain-list">' + rows.map(row => '<li><div class="label">' + escape(row.title) + ' · ' +
    escape(row.score) + '</div><blockquote class="quote">' + escape(row.text) + '</blockquote>' +
    sourceLink(row) + '</li>').join('') + '</ol>';
}

function extraction() {
  const rows = graphRows();
  const info = '<p class="help">The typed extractor stores two source mentions, the normalized predicate and a zero-based character span.</p>';
  return panel('Extracted assertions', info + '<div class="table-scroll"><table><thead><tr><th scope="col">Source mentions</th>' +
    '<th scope="col">Canonical relationship</th><th scope="col">Resolution</th><th scope="col">Evidence offsets</th></tr></thead><tbody>' +
    rows.map(row => '<tr><td>' + escape(row.from_mention + ' → ' + row.to_mention) + '<small>' +
      escape(row.from_kind + ' → ' + row.to_kind) + '</small></td><td>' + escape(edgeName(row)) + '<small>' +
      escape(label(row.predicate)) + '</small></td><td>' + escape(row.from_resolution) + '<small>' + escape(row.to_resolution) +
      '</small></td><td><span class="mark-code">[' + row.start + ', ' + row.end + ')</span><br>' + sourceLink(row) + '</td></tr>').join('') +
    '</tbody></table>' + (rows.length ? '' : '<p class="empty">No assertions in this snapshot.</p>') + '</div>');
}

function corpus() {
  const versions = snapshot.documents;
  const item = versions.find(row => row.id === state.version) ?? versions[0];
  const text = item ? snapshot.bodies[item.id] : '';
  const edge = graphRows().find(row => row.id === state.selectedEdge && row.version_id === item?.id);
  const mark = edge && text ? escape(Array.from(text).slice(0,edge.start).join('')) + '<mark>' +
    escape(edge.text) + '</mark>' + escape(Array.from(text).slice(edge.end).join('')) : escape(text);
  const list = '<ul class="plain-list">' + versions.map(doc => '<li><button type="button" class="list-button" data-source="' +
    keyed(doc.id) + '" aria-pressed="' + (doc.id === item?.id) + '"><span>' + escape(doc.title) + '<small>' +
    escape(doc.source + ' · ' + doc.recorded_on) + '</small></span>' + chip(doc.parse_status) + '</button></li>').join('') + '</ul>';
  return '<div class="contained">' + panel('Document versions', list || '<p class="empty">No documents.</p>') +
    panel('Source record', item ? '<div class="stack"><h3>' + escape(item.title) + '</h3><span class="label">Content fingerprint</span>' +
      '<code class="mark-code">' + escape(item.sha256) + '</code><div class="source-body">' +
      (mark || 'Empty source record.') + '</div></div>' : '<p class="empty">Select a source record.</p>') + '</div>';
}

function retrieval() {
  const methods = [['bm25','BM25'],['iterative','Iterative text'],['graph','Graph traversal']];
  if (state.live) methods.push(['dense','Dense'],['hybrid','Lexical + dense'],['graph-hybrid','Graph + text']);
  const tabs = '<div class="segment" aria-label="Retrieval methods">' + methods.map(([key,title]) => '<button type="button" data-method="' +
    key + '" aria-pressed="' + (state.method === key) + '">' + title + '</button>').join('') + '</div>';
  const trace = state.live ? state.liveResult : snapshot.traces[state.method];
  const form = '<form class="query" id="query-form"><label class="field">Question<input name="question" maxlength="500" required value="' +
    keyed(trace?.question ?? snapshot.question) + '"></label><button class="button primary" type="submit"' +
    (state.busy ? ' disabled' : '') + '>' + (state.busy ? 'Running…' : 'Retrieve') + '</button></form>';
  return '<div class="contained">' + panel('Comparison', '<div class="stack">' + (state.live ? form : '<p>' + escape(snapshot.question) + '</p>') +
    tabs + '<p class="help">' + (state.live ? 'Run each method with the same question and dates.' :
      'Saved retrieval traces over the same fictional question and evidence budget.') + '</p>' +
    (state.notice ? '<p role="status">' + escape(state.notice) + '</p>' : '') +
    (trace ? '<dl><dt class="label">Passages</dt><dd>' + trace.evidence.length + '</dd><dt class="label">Recorded retrieval time</dt><dd>' +
      escape(trace.retrieval_ms) + ' ms</dd><dt class="label">Complete paths shown</dt><dd>' + trace.paths.length + '</dd></dl>' : '') +
    '</div>') + panel('Ranked evidence', trace?.evidence.length ? passageList(trace.evidence) : '<p class="empty">No results to show.</p>') + '</div>';
}

function evaluation() {
  const measured = snapshot.benchmark;
  const display = {'bm25':'BM25','dense':'Dense','hybrid':'Lexical + dense','iterative':'Iterative text','graph':'Graph traversal',
    'graph-hybrid':'Graph + text','graph-no-rank':'Graph without path ranking'};
  const result = measured ? '<p class="help">HotpotQA distractor validation · ' + measured.n +
    ' held-out questions · Candidate-restricted sentence retrieval</p><div class="table-scroll"><table>' +
    '<thead><tr><th scope="col">Method</th><th scope="col">Complete chain</th><th scope="col">Recall</th><th scope="col">F1</th>' +
    '<th scope="col">MRR</th></tr></thead><tbody>' + Object.entries(measured.methods).map(([method,row]) =>
      '<tr' + (method === 'graph-hybrid' ? ' class="selected"' : '') + '><th scope="row">' + escape(display[method] ?? method) +
      '</th><td>' + pct(row.complete) + '</td><td>' + pct(row.recall) + '</td><td>' + pct(row.f1) +
      '</td><td>' + row.mrr.toFixed(3) + '</td></tr>').join('') + '</tbody></table></div><p class="help" style="margin-top:10px">' +
    'Graph + text versus iterative text · ' + (measured.graph_hybrid_minus_iterative.difference*100).toFixed(2) +
    ' percentage points</p>' : '<p class="empty">No public benchmark is included in this snapshot.</p>';
  const cases = snapshot.evaluation.temporal;
  return '<div class="stack">' + panel('Public benchmark · evidence retrieval', result) +
    panel('Fictional corpus · temporal checks', '<p class="help">' + cases.filter(row=>row.passed).length +
      ' of ' + cases.length + ' cases matched the frozen reference.</p><ul class="plain-list">' +
      cases.map(row => '<li><button type="button" class="list-button" data-case="' + keyed(row.id) + '"><span>' +
        escape(row.question) + '<small>' + escape(row.observed_owners.join(', ') || row.observed_state) +
        '</small></span>' + chip(row.passed ? 'Passed' : 'Failed') + '</button></li>').join('') + '</ul>') + '</div>';
}

const pages = {explorer, temporal, reasoning, extraction, corpus, retrieval, evaluation};

function draw(focus) {
  cleanupGraph();
  const [title,,description] = routes[state.page];
  document.querySelector('#crumb').textContent = title;
  document.title = title + ' · NexusGraph';
  navigation.innerHTML = '<p class="nav-title">Workspaces</p>' + Object.entries(routes).map(([key,[name,icon]]) =>
    '<a class="nav-link" href="#' + key + '"' + (key === state.page ? ' aria-current="page"' : '') + '>' +
    svg(icon) + escape(name) + '</a>').join('');
  view.innerHTML = '<section class="page-head"><div><span class="eyebrow">Meridian investigation</span><h1 id="page-title" tabindex="-1">' +
    escape(title) + '</h1><p>' + escape(description) + '</p></div></section>' + pages[state.page]();
  view.setAttribute('aria-busy', 'false');
  if (state.page === 'explorer') mountGraph();
  if (focus === 'heading') document.querySelector('#page-title').focus({preventScroll:true});
  if (focus && focus !== 'heading') document.querySelector(focus)?.focus({preventScroll:true});
}

function go(page) {
  if (location.hash !== '#' + page) location.hash = page;
  else draw('heading');
}

async function refreshLive() {
  const request = ++pendingGraph;
  const params = new URLSearchParams({valid:state.valid,recorded:state.recorded,history:true});
  const response = await fetch('./api/graph?' + params);
  if (!response.ok) throw new Error('Local graph request failed');
  const result = await response.json();
  if (request === pendingGraph) activeGraph = result;
}

window.addEventListener('hashchange', () => {
  state.page = route();
  state.notice = '';
  window.scrollTo(0,0);
  draw('heading');
});
view.addEventListener('click', async event => {
  const el = event.target.closest('button');
  if (!el || !snapshot) return;
  const data = el.dataset;
  let focus;
  if (data.node) {
    state.selected = data.node; state.selectedEdge = null;
    document.querySelector('#announce').textContent = 'Selected ' + nodes().find(row => row.id === data.node)?.name;
    focus = '[data-node="' + CSS.escape(data.node) + '"]';
  } else if (data.edge) {
    state.selectedEdge = data.edge;
    focus = '[data-edge="' + CSS.escape(data.edge) + '"]';
  } else if ('expand' in data) {
    state.expanded = !state.expanded;
    focus = '[data-expand]';
  } else if (data.list) {
    state.list = data.list === 'true';
    focus = '[data-list="' + data.list + '"]';
  } else if (data.source) {
    state.version = data.source;
    state.selectedEdge = data.span ?? null;
    if (state.live && !snapshot.bodies[data.source]) {
      try {
        const response = await fetch('./api/documents/' + encodeURIComponent(data.source));
        if (!response.ok) throw new Error('Source record unavailable');
        snapshot.bodies[data.source] = (await response.json()).body;
      } catch (error) {
        document.querySelector('#announce').textContent = error.message;
      }
    }
    return go('corpus');
  } else if (data.route) return go(data.route);
  else if (data.highlight) {
    state.onlyPath = data.highlight === 'true';
    if (state.onlyPath) {
      const edge = graphRows().find(row => row.id === snapshot.chain[0]);
      state.selected = edge?.from_id ?? state.selected;
      state.selectedEdge = edge?.id ?? null;
    }
    state.search = ''; state.relation = '';
    return go('explorer');
  } else if (data.method) {
    state.method = data.method;
    if (state.liveResult?.method !== data.method) state.liveResult = null;
    focus = '[data-method="' + data.method + '"]';
  } else if (data.known || data.case) {
    const row = snapshot.evaluation.temporal.find(item => item.id === data.case);
    state.recorded = row?.recorded ?? data.known;
    if (row) {
      state.valid = row.valid;
      state.selected = nodes().find(node => node.name === 'Beacon Gateway')?.id;
    }
    if (state.live) {
      try { await refreshLive(); }
      catch (error) { document.querySelector('#announce').textContent = error.message; return; }
    }
    if (data.case) return go('temporal');
    focus = '[data-known="' + data.known + '"]';
  } else return;
  draw(focus);
});

view.addEventListener('change', async event => {
  const input = event.target;
  if (input.id === 'relationship') {
    state.relation = input.value;
    return draw('#relationship');
  }
  if (input.id === 'temporal-entity') {
    state.selected = input.value;
    return draw('#temporal-entity');
  }
  if (input.dataset.date && input.value) {
    state[input.dataset.date] = input.value;
    if (state.live) {
      try { await refreshLive(); }
      catch (error) { document.querySelector('#announce').textContent = error.message; return; }
    }
    draw('[data-date="' + input.dataset.date + '"]');
  }
});

view.addEventListener('submit', async event => {
  event.preventDefault();
  const fields = new FormData(event.target);
  if (event.target.id === 'search-form') {
    state.search = String(fields.get('entity')).trim();
    state.onlyPath = false;
    const exact = nodes().find(node => node.name.toLowerCase() === state.search.toLowerCase());
    if (exact) state.selected = exact.id;
    state.selectedEdge = null;
    draw('.search');
  }
  if (event.target.id === 'query-form' && !state.busy) {
    const page = state.page;
    const payload = {question: String(fields.get('question')), method:page === 'reasoning' ? 'graph' : state.method,
      valid:state.valid,recorded:state.recorded,generate:fields.has('generate')};
    state.busy = true; state.notice = 'Query running…'; draw();
    try {
      const response = await fetch('./api/query',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(payload)});
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Query rejected');
      state.liveResult = result; state.notice = 'Query complete.';
    } catch (error) { state.notice = error.message; }
    finally { state.busy = false; draw(state.page === page ? '#query-form input' : undefined); }
  }
});

document.querySelector('#export').addEventListener('click', () => {
  if (!snapshot) return;
  const payload = state.live ? {graph:activeGraph, query:state.liveResult} : snapshot;
  const link = document.createElement('a');
  const url = URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));
  link.href = url; link.download = 'nexusgraph-evidence.json'; link.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
});

async function initialize() {
  try {
    const response = await fetch('./snapshot.json');
    if (!response.ok) throw new Error('Evidence snapshot is unavailable');
    snapshot = await response.json();
    state.valid = snapshot.graph.valid; state.recorded = snapshot.graph.recorded;
    state.selected = nodes().find(row => row.name === 'Beacon Gateway')?.id ?? null;
    state.page = route();
    draw();
    const localSite = ['localhost','127.0.0.1'].includes(location.hostname);
    if (!localSite) return;
    let health;
    try { health = await fetch('./api/health'); } catch { return; }
    if (health.ok && (await health.json()).mode === 'local') document.querySelector('#runtime').hidden = false;
  } catch (error) {
    view.setAttribute('aria-busy','false');
    view.innerHTML = '<p role="alert">' + escape(error.message) + '. Serve the workbench over HTTP and reload.</p>';
  }
}

document.querySelector('#runtime').addEventListener('click', async event => {
  const control = event.currentTarget;
  control.disabled = true;
  try {
    if (state.live) return location.reload();
    await refreshLive();
    const response = await fetch('./api/documents');
    if (!response.ok) throw new Error('Local corpus request failed');
    snapshot.documents = await response.json();
    snapshot.bodies = {};
    state.live = true;
    state.selected = activeGraph.nodes.find(row=>row.name === 'Beacon Gateway')?.id ?? activeGraph.nodes[0]?.id;
    document.querySelector('#mode').textContent = 'Local runtime';
    control.textContent = 'Use saved evidence';
    draw();
  } catch (error) { document.querySelector('#announce').textContent = error.message; }
  finally { control.disabled = false; }
});

initialize();
