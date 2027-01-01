// Regression tests for the attribute scanner used by the Vizzy IDE XML importers.
// Run: node tests/parse-attrs.test.js
// Extracts parseAttrs from IDE.html and codeIDE.html and checks that quoted values
// (apostrophes, {0:n0} placeholders, style="prop-name") survive intact.
const fs = require('fs');
const path = require('path');
const assert = require('assert');

function extract(file) {
  const src = fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
  const start = src.indexOf('function parseAttrs(attrStr, lineNo, errors, tagName){');
  assert.ok(start >= 0, 'parseAttrs not found in ' + file);
  // Find matching closing brace by scanning (function body has no braces inside strings that matter here).
  let depth = 0, i = src.indexOf('{', start);
  for (; i < src.length; i++) {
    if (src[i] === '{') depth++;
    else if (src[i] === '}') { depth--; if (depth === 0) break; }
  }
  const fnSrc = src.slice(start, i + 1);
  const xmlDecodeEntities = (s) => s.replace(/&(amp|lt|gt|quot|apos);/g, (_, n) => ({amp:'&',lt:'<',gt:'>',quot:'"',apos:"'"})[n]);
  // eslint-disable-next-line no-new-func
  return new Function('xmlDecodeEntities', fnSrc + '\nreturn parseAttrs;')(xmlDecodeEntities);
}

const cases = [
  ['apostrophe in quoted text', ` name="Don't stop" style="prop-name"`, { name: "Don't stop", style: 'prop-name' }],
  ['placeholder braces', ` text="REC: BB {0:n0}s | brake {2:n0}s"`, { text: 'REC: BB {0:n0}s | brake {2:n0}s' }],
  ['entity apos', ` text="it&apos;s"`, { text: "it's" }],
  ['single-quoted value with dq inside', ` text='say "hi"'`, { text: 'say "hi"' }],
  ['double quote inside single', ` a='x"y' b="z"`, { a: 'x"y', b: 'z' }],
  ['vector-op norm', ` style="vec-op-1" op="norm"`, { style: 'vec-op-1', op: 'norm' }],
  ['self-closing slash', ` op="norm" /`, { op: 'norm' }],
  ['unquoted legacy value', ` id=abc`, { id: 'abc' }],
  ['spaces around =', ` a = "1"  b= '2'`, { a: '1', b: '2' }],
];

for (const file of ['IDE.html', 'codeIDE.html']) {
  const parseAttrs = extract(file);
  for (const [name, input, expected] of cases) {
    const errors = [];
    const got = parseAttrs(input, 1, errors, 'Tag');
    assert.deepStrictEqual({ ...got }, expected, `${file}: ${name}`);
    assert.strictEqual(errors.length, 0, `${file}: ${name} produced warnings: ${JSON.stringify(errors)}`);
  }
  // Junk detection still reports stray fragments.
  const errors = [];
  parseAttrs(` a="1" zzz`, 1, errors, 'Tag');
  assert.ok(errors.length === 1 && errors[0].msg.includes('zzz'), `${file}: stray fragment not reported`);
  console.log('ok', file);
}
console.log('all parseAttrs tests passed');
