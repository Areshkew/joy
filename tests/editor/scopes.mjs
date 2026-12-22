// scopes.mjs: runs VS Code's TextMate engine (vscode-textmate with the
// Oniguruma regular expressions of vscode-oniguruma) with the Joy grammar
// on files, and writes for each file a line "file <path>" and then, for
// each of its lines, one class letter per byte of the line (UTF-8, without
// the line end and a carriage return before it):
//
//   c comment         s string           e escape          x bad escape
//   h #string text    n number           d directive       a note (@name)
//   K if, while, ...  T struct, enum ... U using, with_context
//   O cast, size_of.. L true false null  t built-in type   . anything else
//
// The oracle side of tests/editor/check_grammar.joy, which compares these
// letters with its own lexer of spec chapter 2. Node only; installed by
// that check into build/editor.
//
// Usage: node scopes.mjs <grammar.json> <list file>   (one path per line)

import { readFileSync } from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const textmate = require("vscode-textmate");
const oniguruma = require("vscode-oniguruma");

const [grammarPath, listPath] = process.argv.slice(2);

const wasm = readFileSync(require.resolve("vscode-oniguruma/release/onig.wasm"));
await oniguruma.loadWASM(wasm.buffer.slice(wasm.byteOffset, wasm.byteOffset + wasm.byteLength));
const registry = new textmate.Registry({
    onigLib: Promise.resolve({
        createOnigScanner: (patterns) => new oniguruma.OnigScanner(patterns),
        createOnigString: (s) => new oniguruma.OnigString(s),
    }),
    loadGrammar: async () => textmate.parseRawGrammar(readFileSync(grammarPath, "utf8"), grammarPath),
});
const grammar = await registry.loadGrammar("source.joy");

// The class letter of a token from its scopes, innermost first.
function letter(scopes) {
    for (let i = scopes.length - 1; i >= 0; i--) {
        const s = scopes[i];
        if (s.startsWith("constant.character.escape")) return "e";
        if (s.startsWith("invalid.illegal")) return "x";
        if (s.startsWith("comment.")) return "c";
        if (s.startsWith("string.unquoted.heredoc")) return "h";
        if (s.startsWith("string.quoted")) return "s";
        if (s.startsWith("constant.numeric")) return "n";
        if (s.startsWith("keyword.other.directive")) return "d";
        if (s.startsWith("storage.modifier.note")) return "a";
        if (s.startsWith("keyword.control")) return "K";
        if (s.startsWith("storage.type")) return "T";
        if (s === "keyword.other.joy") return "U";
        if (/^keyword\.operator\.(cast|sizeof|alignof|typeid)\./.test(s)) return "O";
        if (s.startsWith("constant.language")) return "L";
        if (s.startsWith("support.type.primitive")) return "t";
    }
    return ".";
}

// The number of UTF-8 bytes of the UTF-16 unit at i of s (a surrogate pair
// counts 4 on its first unit and 0 on its second).
function bytesAt(s, i) {
    const c = s.charCodeAt(i);
    if (c < 0x80) return 1;
    if (c < 0x800) return 2;
    if (c >= 0xd800 && c <= 0xdbff) return 4;
    if (c >= 0xdc00 && c <= 0xdfff) return 0;
    return 3;
}

const out = [];
const files = readFileSync(listPath, "utf8").split(/\r?\n/).filter((x) => x.length > 0);
for (const file of files) {
    out.push(`file ${file}`);
    const text = readFileSync(file, "utf8");
    let lines = text.split("\n");
    if (lines.length > 0 && lines[lines.length - 1] === "") lines.pop();
    let stack = textmate.INITIAL;
    for (let line of lines) {
        if (line.endsWith("\r")) line = line.slice(0, -1);
        const r = grammar.tokenizeLine(line, stack);
        stack = r.ruleStack;
        let row = "";
        for (const t of r.tokens) {
            const l = letter(t.scopes);
            const end = Math.min(t.endIndex, line.length);
            for (let i = t.startIndex; i < end; i++) row += l.repeat(bytesAt(line, i));
        }
        out.push(row);
    }
}
process.stdout.write(out.join("\n") + "\n");
