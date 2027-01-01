// Import/round-trip check for AutoOrbit_Vizzy.xml in both editors.
// Run: node tests/autoorbit-import.test.js   (requires python3)
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { loadEditor } = require('./ide-harness');

const src = fs.readFileSync(path.join(__dirname, '..', 'AutoOrbit_Vizzy.xml'), 'utf8');

function canon(e) {
  return [e.tag, Object.entries(e.attrs || {}).filter(([k]) => k !== 'id').sort(),
    (e.text || '').trim(), (e.children || []).map(canon)];
}

for (const editor of ['IDE.html', 'codeIDE.html']) {
  const ed = loadEditor(editor);
  const r = ed.parseXmlToProgram(src);
  assert.strictEqual((r.errors || []).length, 0, `${editor}: import errors ${JSON.stringify((r.errors || []).slice(0, 3))}`);
  assert.strictEqual(r.program.threads.length, 1, `${editor}: one controller thread`);
  const out = ed.serializeProgram(r.program);
  const orig = new DOMParser().parseFromString(src, 'text/xml').documentElement;
  const back = new DOMParser().parseFromString(out, 'text/xml').documentElement;
  assert.deepStrictEqual(canon(back), canon(orig), `${editor}: XML round-trip is not semantically identical`);
  const p = ed.parseProgramDsl(ed.programToDsl(r.program));
  assert.strictEqual((p.errors || []).length, 0, `${editor}: DSL parse errors`);
  console.log('ok', editor);
}
console.log('autoorbit import tests passed');
