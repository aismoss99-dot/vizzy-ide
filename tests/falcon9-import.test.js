// Import/export compatibility for the native Falcon 9 Vizzy program in both editors.
// Run: node tests/falcon9-import.test.js   (requires python3)
const assert = require('assert');
const path = require('path');
const { loadEditor } = require('./ide-harness');

const root = path.join(__dirname, '..');
const xmlPath = path.join(root, 'Falcon9_Block5_RTLS.xml');
const fs = require('fs');
const src = fs.readFileSync(xmlPath, 'utf8');

// Compare XML trees ignoring `id` attribute values and attribute order.
function canon(e) {
  return [e.tag, Object.entries(e.attrs || {}).filter(([k]) => k !== 'id').sort(),
    (e.text || '').trim(), (e.children || []).map(canon)];
}

for (const editor of ['IDE.html', 'codeIDE.html']) {
  const ed = loadEditor(editor);
  const r = ed.parseXmlToProgram(src);
  const errs = r.errors || [];
  assert.strictEqual(errs.length, 0, `${editor}: import errors ${JSON.stringify(errs.slice(0, 3))}`);
  assert.strictEqual(r.program.variables.length, 342, `${editor}: variables`);
  assert.strictEqual(r.program.threads.length, 4, `${editor}: threads`);

  const out = ed.serializeProgram(r.program);
  // Parse both with the same DOM shim and compare semantically.
  // Semantic round-trip: original and re-exported XML must match apart from ids/attribute order.
  const orig = new DOMParser().parseFromString(src, 'text/xml').documentElement;
  const back = new DOMParser().parseFromString(out, 'text/xml').documentElement;
  assert.deepStrictEqual(canon(back), canon(orig), `${editor}: XML round-trip is not semantically identical`);
  const dsl = ed.programToDsl(r.program);
  assert.ok(dsl.includes('%vec.norm('), `${editor}: DSL should contain vec.norm`);
  assert.ok(dsl.includes('prop-name'), `${editor}: DSL should preserve prop-name style`);
  const p = ed.parseProgramDsl(dsl);
  assert.strictEqual((p.errors || []).length, 0, `${editor}: DSL parse errors`);
  console.log('ok', editor, 'import/export/DSL', out.length, 'bytes');
}
console.log('falcon9 import tests passed');
