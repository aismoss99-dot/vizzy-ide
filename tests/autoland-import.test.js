// Checks the Luna auto-land program embedded in SimpleBeast_AutoLuna.xml.
// 1) the original craft bytes are preserved outside the inserted block;
// 2) the inserted instruction ids are unique;
// 3) the embedded FlightStart thread imports with 0 errors and round-trips in both editors.
// Run: node tests/autoland-import.test.js   (requires python3)
const assert = require('assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');
const { loadEditor } = require('./ide-harness');

const root = path.join(__dirname, '..');
const orig = fs.readFileSync(path.join(root, 'SimpleBeast.xml'), 'utf8').replace(/^\uFEFF/, '');
const embedded = fs.readFileSync(path.join(root, 'SimpleBeast_AutoLuna.xml'), 'utf8').replace(/^\uFEFF/, '');

// (1) Remove the inserted variables and thread; the rest must match the original exactly.
const vStart = embedded.indexOf('<Variables>');
const vEnd = embedded.indexOf('</Variables>') + '</Variables>'.length;
let stripped = embedded.slice(0, vStart) + '<Variables />' + embedded.slice(vEnd);
const evPos = stripped.indexOf('<Event id="1402"');
const thStart = stripped.lastIndexOf('<Instructions>', evPos);
const exprPos = stripped.indexOf('<Expressions />');
stripped = stripped.slice(0, thStart) + stripped.slice(exprPos);
assert.strictEqual(stripped, orig, 'original craft content changed outside the inserted block');

// (2) Extract the standalone Program (new variables + new thread) for import.
const tmp = path.join(os.tmpdir(), 'autoland_only_' + process.pid + '.xml');
execFileSync('python3', ['-c', `
import sys, xml.etree.ElementTree as ET, collections
r = ET.parse(sys.argv[1]).getroot()
ids = [e.get('id') for e in r.iter() if (e.get('id') or '') .isdigit() and int(e.get('id')) > 1401]
assert len(ids) == len(set(ids)), 'duplicate inserted ids'
P = next(r.iter('Program'))
ours = [t for t in P.findall('Instructions') if any(e.get('id') == '1402' for e in t.iter('Event'))]
assert len(ours) == 1
doc = ET.Element('Program', {'name': 'AutoLuna test'})
doc.append(P.find('Variables')); doc.append(ours[0]); doc.append(ET.Element('Expressions'))
ET.ElementTree(doc).write(sys.argv[2], encoding='utf-8', xml_declaration=True)
`, path.join(root, 'SimpleBeast_AutoLuna.xml'), tmp]);
const src = fs.readFileSync(tmp, 'utf8');

// Numeric attribute text such as "1.0" and "1" is the same value; normalize before comparing.
const normVal = (v) => (v !== '' && isFinite(Number(v)) ? String(Number(v)) : v);
function canon(e) {
  return [e.tag, Object.entries(e.attrs || {}).filter(([k]) => k !== 'id').map(([k, v]) => [k, normVal(v)]).sort(),
    (e.text || '').trim(), (e.children || []).map(canon)];
}

// (3) Import and round-trip in both editors.
for (const editor of ['IDE.html', 'codeIDE.html']) {
  const ed = loadEditor(editor);
  const r = ed.parseXmlToProgram(src);
  assert.strictEqual((r.errors || []).length, 0, `${editor}: import errors ${JSON.stringify((r.errors || []).slice(0, 3))}`);
  assert.strictEqual(r.program.threads.length, 1, `${editor}: one thread`);
  assert.strictEqual(r.program.variables.length, 26, `${editor}: variables`);
  const out = ed.serializeProgram(r.program);
  const a = new DOMParser().parseFromString(src, 'text/xml').documentElement;
  const b = new DOMParser().parseFromString(out, 'text/xml').documentElement;
  assert.deepStrictEqual(canon(b), canon(a), `${editor}: XML round-trip not semantically identical`);
  const p = ed.parseProgramDsl(ed.programToDsl(r.program));
  assert.strictEqual((p.errors || []).length, 0, `${editor}: DSL parse errors`);
  console.log('ok', editor);
}
fs.unlinkSync(tmp);
console.log('autoland import tests passed');
