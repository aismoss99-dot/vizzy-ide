// Loads the parser/serializer/DSL code from a Vizzy IDE HTML file into Node for tests.
// It extracts the contiguous <script> span from `const BLOCK_DEFS = []` through `treeXml7`,
// and supplies a DOMParser/XMLSerializer shim backed by Python's xml.etree (python3 required).
const fs = require('fs');
const path = require('path');

const SHIM = fs.readFileSync(path.join(__dirname, 'ide-shim.js'), 'utf8');

function extractScript(htmlPath) {
  const lines = fs.readFileSync(htmlPath, 'utf8').split('\n');
  let start = lines.findIndex(l => l.includes('const BLOCK_DEFS = []')) - 1;
  while (lines[start].trim() !== '<script>') start--;
  const treeLine = lines.findIndex(l => l.includes('function treeXml7(n)'));
  let end = treeLine;
  while (lines[end].trim() !== '</script>') end++;
  const code = [];
  let inside = false;
  for (const l of lines.slice(start, end + 1)) {
    if (l.trim() === '<script>') { inside = true; continue; }
    if (l.trim() === '</script>') { inside = false; continue; }
    if (inside) code.push(l);
  }
  return code.join('\n');
}

function loadEditor(htmlPath) {
  const shimCode = SHIM;
  const body = extractScript(path.resolve(__dirname, '..', htmlPath));
  const fn = new Function('require', 'global', shimCode + '\n' + body +
    '\nreturn {parseXmlToProgram, serializeProgram, programToDsl, parseProgramDsl, DEFS_BY_ID, BLOCK_DEFS};');
  return fn(require, global);
}

module.exports = { loadEditor, extractScript };
