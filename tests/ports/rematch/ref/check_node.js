// check_node.js: confirms that the expected matches in the copied JSON test
// files are what node's ECMAScript RegExp produces with the global and
// multiline flags, using the same match loop that made the test files:
//   new RegExp(pattern, 'gm'); while exec gives a match, record it;
//   after an empty match, advance lastIndex by one code unit; stop once
//   lastIndex has reached the end of the input.
//
// Three small adaptations are needed to compare with a plain non-Unicode JS
// RegExp; each is reported when used and changes nothing else:
//   1. "{,m}" is Rematch's spelling of "{0,m}" (not valid JS quantifier
//      syntax), so ",{" is rewritten to "{0," when compiling for node.
//   2. "\u{H...}" is a code point escape; JS needs the "u" flag for it, so
//      the pattern gets flags "gmu" when it contains "\u{".
//   3. A few JSON expectations spell a capture group that did not take
//      part as "" (the old Rematch convention); ECMAScript gives null.
//      Those cells are counted and reported as legacy-empty matches.
//
// Usage: node ref/check_node.js
// Exit code 0 when every input agrees node's result.

const fs = require('fs');
const path = require('path');

const dir = path.join(__dirname, '..');
const files = fs
  .readdirSync(dir)
  .filter((name) => name.endsWith('.json'))
  .sort();

let totalInputs = 0;
let totalMismatchInputs = 0;
let totalLegacyCells = 0;
let totalRewrites = 0;
let totalUnicodeFlag = 0;

function matchCellsEqual(exp, got) {
  if (exp === got) return true;
  if (exp === '' && got === null) return true; // legacy empty for unmatched
  return false;
}

function matchesEqual(expMatches, gotMatches) {
  if (expMatches.length !== gotMatches.length) return false;
  for (let i = 0; i < expMatches.length; i++) {
    const a = expMatches[i];
    const b = gotMatches[i];
    if (a.length !== b.length) return false;
    for (let j = 0; j < a.length; j++) {
      if (!matchCellsEqual(a[j], b[j])) return false;
      if (a[j] === '' && b[j] === null) totalLegacyCells++;
    }
  }
  return true;
}

function runNode(pattern, text) {
  let source = pattern;
  if (source.includes('{,')) {
    source = source.replace(/\{,/g, '{0,');
    totalRewrites++;
  }
  let flags = 'gm';
  if (source.includes('\\u{')) {
    flags = 'gmu';
    totalUnicodeFlag++;
  }
  const re = new RegExp(source, flags);
  const matches = [];
  let guard = 0;
  while (re.lastIndex < text.length) {
    const m = re.exec(text);
    if (m === null) break;
    if (guard++ > 1000000) throw new Error('too many matches');
    matches.push(Array.from(m).map((x) => (x === undefined ? null : x)));
    if (m[0] === '') re.lastIndex++;
  }
  return matches;
}

for (const file of files) {
  const tests = JSON.parse(fs.readFileSync(path.join(dir, file), 'utf8'));
  let fileInputs = 0;
  let fileBad = 0;
  let fileLegacy = 0;
  for (const test of tests) {
    for (const input of test.inputs) {
      fileInputs++;
      totalInputs++;
      let got;
      try {
        got = runNode(test.pattern, input.text);
      } catch (e) {
        fileBad++;
        totalMismatchInputs++;
        console.log(
          `MISMATCH ${file} pattern ${JSON.stringify(test.pattern)} input ${JSON.stringify(input.text)}: ${e.message}`
        );
        continue;
      }
      const before = totalLegacyCells;
      if (!matchesEqual(input.matches, got)) {
        fileBad++;
        totalMismatchInputs++;
        console.log(`MISMATCH ${file} pattern ${JSON.stringify(test.pattern)}`);
        console.log(`  input    ${JSON.stringify(input.text)}`);
        console.log(`  expected ${JSON.stringify(input.matches)}`);
        console.log(`  node     ${JSON.stringify(got)}`);
      } else {
        fileLegacy += totalLegacyCells - before;
      }
    }
  }
  console.log(
    `${file}: ${fileInputs - fileBad}/${fileInputs} inputs match node` +
      (fileLegacy > 0 ? ` (${fileLegacy} legacy empty cell(s) for unmatched groups)` : '')
  );
}

console.log(
  `check_node: ${totalInputs - totalMismatchInputs}/${totalInputs} inputs match node; ` +
    `${totalRewrites} {,m} pattern rewrite(s), ${totalUnicodeFlag} \\u{...} pattern(s) checked with u, ` +
    `${totalLegacyCells} legacy empty cell(s) for unmatched groups`
);
process.exit(totalMismatchInputs === 0 ? 0 : 1);
