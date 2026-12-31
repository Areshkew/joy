// Runs editors/vscode/extension.js in Node, with a small stand-in for VS Code, against
// the real "joyc lsp" (tests/editor/check_editor.joy starts it):
//
//     node editor_test.cjs <extension.js> <joyc> <folder>
//
// folder is a copy of tests/editor/project. A line "FAIL ..." and exit code 1 say
// what is wrong.
'use strict';

const fs = require('fs');
const path = require('path');
const url = require('url');
const Module = require('module');
const child_process = require('child_process');

const [extension_path, joy, folder] = process.argv.slice(2);
let failed = 0;
let passed = 0;

// --- The stand-in ---

class Position { constructor(line, character) { this.line = line; this.character = character; } }
class Range {
    constructor(a, b, c, d) { this.start = new Position(a, b); this.end = new Position(c, d); }
    toJSON() { return [this.start, this.end]; }     // as VS Code
}
class Location { constructor(uri, range) { this.uri = uri; this.range = range; } }
class Diagnostic { constructor(range, message, severity) { Object.assign(this, { range, message, severity }); } }
class Hover { constructor(contents) { this.contents = contents; } }
class MarkdownString { constructor(value) { this.value = value; } }
class CompletionItem { constructor(label, kind) { this.label = label; this.kind = kind; } }
class DocumentSymbol {
    constructor(name, detail, kind, range, selectionRange) { Object.assign(this, { name, kind, range, selectionRange }); }
}
class ParameterInformation { constructor(label) { this.label = label; } }
class SignatureInformation { constructor(label, documentation) { Object.assign(this, { label, documentation }); } }
class SignatureHelp { }
class TextEdit { constructor(range, newText) { this.range = range; this.newText = newText; } }
class Uri {
    // As VS Code: the ":" of a drive is "%3A" and its letter small.
    static parse(s) { const u = new Uri(); u.text = s.replace(/^file:\/\/\/([A-Za-z])(:|%3A)/i, (m, d) => 'file:///' + d.toLowerCase() + '%3A'); u.scheme = 'file'; return u; }
    static file(p) { return Uri.parse(url.pathToFileURL(p).href); }
    toString() { return this.text; }
}

const listeners = {};
const providers = {};
const shown = new Map();        // the marks of each file
const messages = [];
const event = name => action => { listeners[name] = action; return { dispose() { } }; };
const provider = name => (files, p) => { providers[name] = p; return { dispose() { } }; };
let marks_changed = () => { };
let joy_setting = joy;
let allow_c = false;

const vscode = {
    Position, Range, Location, Diagnostic, Hover, MarkdownString, CompletionItem, DocumentSymbol, TextEdit, Uri,
    ParameterInformation, SignatureInformation, SignatureHelp,
    DiagnosticSeverity: { Error: 0 },
    languages: {
        createDiagnosticCollection: () => ({
            set(uri, list) { shown.set(uri.toString(), list); marks_changed(); },
            clear() { shown.clear(); marks_changed(); },
            dispose() { },
        }),
        registerDefinitionProvider: provider('definition'),
        registerHoverProvider: provider('hover'),
        registerReferenceProvider: provider('references'),
        registerCompletionItemProvider: provider('completion'),
        registerSignatureHelpProvider: provider('signature'),
        registerDocumentSymbolProvider: provider('symbols'),
        registerDocumentFormattingEditProvider: provider('format'),
    },
    window: {
        createOutputChannel: () => ({ append() { }, appendLine() { }, dispose() { } }),
        showErrorMessage: m => { messages.push(m); },
    },
    workspace: {
        isTrusted: true,
        textDocuments: [],
        getConfiguration: () => ({ get: name => name === 'path' ? joy_setting : allow_c }),
        onDidOpenTextDocument: event('open'),
        onDidChangeTextDocument: event('change'),
        onDidSaveTextDocument: event('save'),
        onDidCloseTextDocument: event('close'),
        onDidChangeConfiguration: event('configuration'),
        onDidGrantWorkspaceTrust: event('trust'),
    },
};
const load = Module._load;
Module._load = (name, ...rest) => name === 'vscode' ? vscode : load(name, ...rest);

// An open file of the editor.
class Document {
    constructor(name) {
        this.file = path.join(folder, name);
        this.uri = Uri.file(this.file);
        this.languageId = 'joy';
        this.version = 1;
        this.text = fs.readFileSync(this.file, 'utf8');
        vscode.workspace.textDocuments.push(this);
        listeners.open(this);
    }
    getText() { return this.text; }
    place(offset) {
        const before = this.text.slice(0, offset).split('\n');
        return new Position(before.length - 1, before[before.length - 1].length);
    }
    // The place of text a, of the part of it that starts at mark "|".
    at(a) {
        const i = this.text.indexOf(a.replace('|', ''));
        if (i < 0) { throw new Error('"' + a + '" is not in ' + this.file); }
        return this.place(i + Math.max(0, a.indexOf('|')));
    }
    // Text a becomes b, as if somebody had typed it.
    change(a, b) {
        const i = this.text.indexOf(a);
        if (i < 0) { throw new Error('"' + a + '" is not in ' + this.file); }
        const start = this.place(i);
        const end = this.place(i + a.length);
        this.text = this.text.slice(0, i) + b + this.text.slice(i + a.length);
        this.version += 1;
        const range = new Range(start.line, start.character, end.line, end.character);
        listeners.change({ document: this, contentChanges: [{ range, text: b }] });
    }
    save() { fs.writeFileSync(this.file, this.text); listeners.save(this); }
    close() {
        vscode.workspace.textDocuments.splice(vscode.workspace.textDocuments.indexOf(this), 1);
        listeners.close(this);
    }
}

// --- Checks ---

const token = { onCancellationRequested() { } };

function check(what, got, want) {
    if (got === want) { passed += 1; return; }
    failed += 1;
    console.log('FAIL ' + what + '\n  got:  ' + got + '\n  want: ' + want);
}

const place_text = (uri, r) => path.basename(uri.toString()) + ':' + (r.start.line + 1) + ':' + (r.start.character + 1) + '-' + (r.end.character + 1);
const location_text = l => l === null ? 'null' : place_text(l.uri, l.range);

async function definition(d, a) { return location_text(await providers.definition.provideDefinition(d, d.at(a), token)); }
async function hover(d, a) {
    const h = await providers.hover.provideHover(d, d.at(a), token);
    return h === null ? 'null' : h.contents.value.replace(/\n/g, '~');
}
async function references(d, a, includeDeclaration) {
    const list = await providers.references.provideReferences(d, d.at(a), { includeDeclaration }, token);
    return list.map(location_text).join(' ');
}
async function names(d, a) {
    const list = await providers.completion.provideCompletionItems(d, d.at(a), token);
    return list.map(i => i.label).sort().join(' ');
}

// The help for the call that text, put into d, ends in: the parameter that comes next is in <>.
async function call(d, text) {
    d.change('/* here */', text + '/* here */');
    const h = await providers.signature.provideSignatureHelp(d, d.at(text + '|/* here */'), token);
    d.change(text + '/* here */', '/* here */');
    if (h === null) { return 'null'; }
    const s = h.signatures[h.activeSignature];
    const p = s.parameters[h.activeParameter];
    return p ? s.label.slice(0, p.label[0]) + '<' + s.label.slice(...p.label) + '>' + s.label.slice(p.label[1]) : s.label;
}

// The marks of document d.
function marks(d) {
    return (shown.get(d.uri.toString()) || []).map(m => place_text(d.uri, m.range) + ' ' + m.code.value + ' ' + m.message).join('; ');
}
async function marks_become(what, d, want) {
    const end = Date.now() + 20000;
    while (marks(d) !== want && Date.now() < end) {
        await new Promise(resolve => {
            marks_changed = resolve;
            setTimeout(resolve, 500);
        });
    }
    check(what, marks(d), want);
}

async function project() {
    const main = new Document('src/main.joy');
    const shapes = new Document('src/shapes.joy');
    check('definition in another file', await definition(main, 'are|a(list'), 'shapes.joy:10:1-5');
    check('definition of a member', await definition(main, '|side = 2'), 'shapes.joy:6:5-9');
    check('definition of a value', await definition(main, '.SQU|ARE'), 'shapes.joy:1:16-22');
    check('definition of a local', await definition(main, 'total|, 3'), 'main.joy:7:16-21');
    check('definition of a loop variable', await definition(main, '* |i;'), 'main.joy:8:16-17');
    check('definition in a module', await definition(main, 'str.|from_int'), 'number.joy:57:1-9');
    check('definition of an import', (await definition(main, '"std/|str"')).split(':')[1], '1');
    check('definition of nothing', await definition(main, 'return| biggest'), 'null');
    check('hover on a type', await hover(main, 'Sha|pe{'),
        '```joy~Shape :: struct {~    kind: Kind;~    side: s64;      // of a circle: across it~}~```~~What can be drawn. Its \\*side is in mm.~');
    check('hover on a member', await hover(main, '|side = 2'), '```joy~side: s64~```~~of a circle: across it~');
    check('hover on a local', await hover(main, '|text)'), '```joy~text: string~```~~~');
    check('hover on a parameter', await hover(shapes, 's|.kind'), '```joy~s: Shape~```~~~');
    check('hover in a procedure that nothing calls', await hover(shapes, 'si|de := s'), '```joy~side: s64~```~~~');
    const biggest = await hover(shapes, 'big|gest :: (');
    check('hover on a procedure', /^```joy~biggest :: /.test(biggest), true);
    check('references', await references(main, 'ar|ea(shape)', false), 'main.joy:7:25-29 main.joy:8:37-41');
    check('references with the declaration', await references(shapes, 'side|: s64', true),
        'main.joy:6:44-48 shapes.joy:6:5-9 shapes.joy:11:37-41 shapes.joy:11:46-50 shapes.joy:12:14-18 shapes.joy:12:23-27 shapes.joy:22:15-19');

    const list = await providers.symbols.provideDocumentSymbols(shapes, token);
    const text = s => s.name + ' ' + s.kind + ' ' + (s.range.start.line + 1) + '-' + (s.range.end.line + 1) + (s.children.length ? ' (' + s.children.map(text).join(', ') + ')' : '');
    check('outline', list.map(text).join('; '),
        'Kind 22 1-1 (SQUARE 21 1-1, CIRCLE 21 1-1); Shape 22 4-7 (kind 7 5-5, side 7 6-6); area 11 10-13; biggest 11 15-18; middle 11 21-24');
    // The ends of lines, in a text that is not saved, has an error, and has no end of line at its end.
    const saved = shapes.text;
    shapes.change(saved, 'Pair :: struct {\r\n\ta: s64; b: s64;\r\n}\t// é 𝄞\r\n/* é 𝄞 */ X :: 1; Y :: enum { P;\n\tQ; } // 𝄞\n\nlast :: () {\n    nix(;\n} // é𝄞');
    const place = p => (p.line + 1) + ':' + (p.character + 1);
    const ranges = s => s.name + ' ' + place(s.range.start) + '-' + place(s.range.end) + (s.children.length ? ' (' + s.children.map(ranges).join(', ') + ')' : '');
    check('places of an outline', (await providers.symbols.provideDocumentSymbols(shapes, token)).map(ranges).join('; '),
        'Pair 1:1-3:10 (a 2:2-2:3, b 2:10-2:11); X 4:12-4:13; Y 4:20-5:12 (P 4:32-4:33, Q 5:2-5:3); last 7:1-9:9');
    shapes.change(shapes.text, saved);

    // An editor can send one half of a surrogate pair.
    const old = 'biggest :: (';
    shapes.change(old, '/* \u{1F600} */ ' + old);
    shapes.change('\uDE00', '\uDE01');
    check('after the second half of a character', await hover(shapes, 'big|gest :: ('), biggest);
    shapes.change('\uD83D', 'x\uD83C');
    check('after the first half of a character', await hover(shapes, 'big|gest :: ('), biggest);
    shapes.change('/* x\uD83C\uDE01 */ ' + old, '/* \uDE01 \\\\uD83D */ ' + old);
    check('after a half alone', await hover(shapes, 'big|gest :: ('), biggest);
    shapes.change(shapes.text, saved);

    // Errors, in a text that is not saved, and what can stand in unfinished lines.
    main.change('return biggest(total, 3);', 'return biggest(totl, 3);');
    await marks_become('an error', main, 'main.joy:11:20-24 E0401 unknown name \'totl\'');
    main.change('return biggest(totl, 3);', 'list[0].\n    return 0;');
    check('members after a dot', await names(main, 'list[0].|'), 'kind side');
    main.change('list[0].\n', 'list[0].kind = .\n');
    check('values after a dot', await names(main, 'kind = .|\n'), 'CIRCLE SQUARE');
    main.change('list[0].kind = .\n', 'to\n');
    check('names at a place', (await names(main, '    to|\n')).split(' ').filter(n => /^t/.test(n)).join(' '), 'temp_alloc text thread time tls total true type_info type_of');
    main.change('to\n', 'str.from\n');
    check('names of a module', await names(main, 'str.from|'), 'append_f64 append_fixed find find_byte find_from find_last free_builder from_c from_f64 from_int from_u64 to_f64');
    main.change('    str.from\n', '');
    await marks_become('no error', main, '');

    // A change of one file gives errors in the other one.
    shapes.change('area :: (s: Shape)', 'area :: (s: Shape, scale: s64)');
    await marks_become('an error in the other file', main, 'main.joy:7:25-29 E0520 \'area\' takes 2 arguments, got 1');
    shapes.change(', scale: s64', '');
    await marks_become('no error in the other file', main, '');

    // Layout: only the lines that are different change.
    main.change('    print("%\\n", text);', '  print( "%\\n",text ) ;');
    const edits = await providers.format.provideDocumentFormattingEdits(main, {}, token);
    check('format', edits.map(e => place_text(main.uri, e.range) + ' ' + e.newText).join('; '), 'main.joy:10:1-23     print("%\\n", text)');
    main.change('  print( "%\\n",text ) ;', '    print("%\\n", text);');
    check('format of a file that is laid out', (await providers.format.provideDocumentFormattingEdits(main, {}, token)).length, 0);

    // Saved: the text on the disk counts.
    main.change('return 0;', 'return nix;');
    main.save();
    await marks_become('an error in a saved file', main, 'main.joy:11:12-15 E0401 unknown name \'nix\'');
    main.close();
    shapes.close();
    await marks_become('no marks when nothing is open', main, '');
}

async function other_programs() {
    const two = new Document('lone/part/two.joy');
    check('a file that another one loads', await references(two, 'LIM|IT', true), 'one.joy:3:34-39 two.joy:1:1-6');
    two.close();
    const run = new Document('lone/run.joy');
    await marks_become('a #run that fails', run, 'run.joy:2:9-10 E0805 this #run stopped: division by zero');
    check('a definition where a #run fails', await definition(run, 'ten|th(10)'), 'run.joy:1:1-6');
    check('members where a #run fails', await names(run, 'room.|count'), 'count data');
    run.close();
    const no_module = new Document('lone/no_module.joy');
    check('a definition beside an import that cannot be read', await definition(no_module, 'ha|lf(4)'), 'no_module.joy:6:1-5');
    check('hover beside such an import', await hover(no_module, 'ha|lf(4)'), '```joy~half :: (n: s64) -> s64~```~~~');
    check('members of such an import', await names(no_module, 'nix.|twice'), '');
    check('outline beside such an import', (await providers.symbols.provideDocumentSymbols(no_module, token)).map(s => s.name).join(' '), 'nix half main');
    no_module.close();
    const second = new Document('module/second.joy');
    check('a module without a main', await definition(second, 'p.|a'), 'first.joy:1:18-19');
    second.change('p.b', 'p.c');
    await marks_become('an error in a module', second, 'second.joy:1:42-43 E0512 struct \'Pair\' has no member \'c\'');
    second.close();
    // A program, a file of it, and the test of that file, which loads it too.
    const view = new Document('tested/view.joy');
    const test = new Document('tested/size_test.joy');
    test.change('twice(str', 'twice(to + str');
    await marks_become('an error in a test', test, 'size_test.joy:4:39-41 E0401 unknown name \'to\'');
    check('no marks in the program beside a test', marks(view), '');
    test.close();
    const size = new Document('tested/size.joy');
    check('the program comes before the test', await references(size, 'twi|ce', false), 'view.joy:5:28-33');
    size.close();
    view.close();
    const linux = new Document('module/system_linux.joy');
    const windows = new Document('module/system_windows.joy');
    linux.change('4096', 'page');
    windows.change('65536', 'pages');
    await marks_become('a file for Linux', linux, 'system_linux.joy:1:33-37 E0401 unknown name \'page\'');
    await marks_become('a file for Windows', windows, 'system_windows.joy:1:33-38 E0401 unknown name \'pages\'');
    linux.close();
    windows.close();

    // Code of a #run that calls C, without and with the setting.
    const with_c = new Document('lone/with_c.joy');
    const library = process.platform === 'win32' ? 'msvcrt' : 'c';
    await marks_become('a #run that may not call C', with_c, 'with_c.joy:5:10-11 E0801 this #run calls \'abs\' (' + library + '): compile-time code may call C only with --allow-c, for a program that you trust');
    allow_c = true;
    listeners.configuration({ affectsConfiguration: name => name === 'joy.allowC' });
    await marks_become('a #run that calls C', with_c, 'with_c.joy:5:10-11 E0805 this #run stopped: division by zero');
    with_c.close();
}

async function calls() {
    const d = new Document('lone/calls.joy');
    const add = 'add :: (a: s64, <b: s64 = 2>, scale: s64 = 1) -> s64';
    check('the first parameter', await call(d, 'add('), 'add :: (<a: s64>, b: s64 = 2, scale: s64 = 1) -> s64');
    check('the second parameter', await call(d, 'x := 1 + add(1, '), add);
    check('commas that are not between arguments', await call(d, 'add(add(1, 2, 3) + ",(".count /* , */ + max(1, 2), '), add);
    check('a value in brackets', await call(d, 'add(1, (2 + '), add);
    check('a list in a call', await call(d, 'add(1, list[4, '), add);
    check('a word that is no procedure', await call(d, 'add(1, cast('), add);
    check('an argument by name', await call(d, 'add(1, scale = '), 'add :: (a: s64, b: s64 = 2, <scale: s64 = 1>) -> s64');
    check('a comparison', await call(d, 'add(1, a == '), add);
    check('too many arguments', await call(d, 'add(1, 2, 3, '), 'add :: (a: s64, b: s64 = 2, scale: s64 = 1) -> s64');
    check('after the call', await call(d, 'add(1, 2)'), 'null');
    check('after a call with no end', await call(d, 'add(1, 2; x := '), 'null');
    check('a condition', await call(d, 'if ('), 'null');
    check('a declaration of more lines', await call(d, 'pick(a, "b", '), 'pick :: (first: []s64, text: string = "é,(b", <use: (s64, string) -> s64>) -> s64');
    check('any number of arguments', await call(d, 'print("%, %", 1, 2, '), 'print :: (format: string, <args: ..Any>)');
    check('a procedure of a module', await call(d, 'map.get('), 'get :: (<m: *Map($K, $V)>, key: K) -> V, bool #must_use');
    check('a type', await call(d, 'p: Pair(s64, '), 'Pair :: struct (A: Type, <B: Type>)');
    check('a value that is a procedure', await call(d, 'h.run(null, '), 'run: (*u8, <s64>) -> s64');
    d.change('/* here */', 'add(/* here */');
    const h = await providers.signature.provideSignatureHelp(d, d.at('add(|/* here */'), token);
    check('the comment', h.signatures[0].documentation.value, 'Adds \\*two\\* numbers.\n');
    d.close();
}

// The names of kind (0: all) in the list for text, put into d: the first ones, as VS Code sorts them.
async function first_names(d, text, count) {
    d.change('/* here */', text + '/* here */');
    const list = await providers.completion.provideCompletionItems(d, d.at(text + '|/* here */'), token);
    d.change(text + '/* here */', '/* here */');
    return list.sort((a, b) => a.sortText < b.sortText ? -1 : 1).slice(0, count).map(i => i.label).join(' ');
}

// What else changes when name is taken from the list at a.
async function taken(d, a, name) {
    const list = await providers.completion.provideCompletionItems(d, d.at(a), token);
    const item = list.find(i => i.label === name);
    if (!item) { return 'not in the list'; }
    return (item.additionalTextEdits || []).map(e => place_text(d.uri, e.range) + ' ' + JSON.stringify(e.newText)).join('; ');
}

async function literals_and_imports() {
    const d = new Document('lone/plain.joy');
    check('members of a literal', await first_names(d, 'o := Options{', 4), 'minutes port wait o');
    check('members of a literal at a letter', await first_names(d, 'o := Options{port = 1, mi', 1), 'minutes');
    check('a member before =', await first_names(d, 'o := Options{port = 1}; show(.{', 3), 'minutes port wait');
    check('a literal in a literal', await first_names(d, 'o := Options{wait = .{', 2), 'minutes o');
    check('a literal with a type before', await first_names(d, 'o: Options = .{port = 1, w', 1), 'wait');
    check('a block is no literal', await first_names(d, 'if port == 1 { p', 1), 'port');

    const line = 'str :: #import \\"std/str\\";\\n';
    d.change('/* here */', 'st');
    check('a module that nobody imports', await taken(d, 'st|\n', 'str'), 'plain.joy:3:1-1 "' + line + '\\n"');
    check('a word that needs no import', await taken(d, 'st|\n', 'struct'), '');
    d.change('    st\n', '    str.from\n');
    check('a name of such a module', await taken(d, 'str.from|', 'from_int'), 'plain.joy:3:1-1 "' + line + '\\n"');
    d.change('Options ::', 'fmt :: #import "std/fmt";\ntime :: #import "std/time";\n\nOptions ::');
    check('an import between others', await taken(d, 'str.from|', 'from_int'), 'plain.joy:4:1-1 "' + line + '"');
    d.change('time :: #import "std/time";\n', '');
    check('an import after others', await taken(d, 'str.from|', 'from_int'), 'plain.joy:4:1-1 "' + line + '"');
    d.change('fmt :: #import "std/fmt";\n', 'str :: #import "std/str";\n');
    check('a module that is imported', await taken(d, 'str.from|', 'from_int'), '');
    d.change('str.from\n', 'str.zz\n');
    check('a name that no module has', (await names(d, 'str.zz|')), '');
    d.change('str.zz\n', 'nix.\n');
    check('a module that is not there', (await names(d, 'nix.|\n')), '');
    d.change('// A program', '// jso A program');
    check('a comment', (await names(d, 'jso|')), '');
    d.close();
    const other = new Document('lone/other.joy');
    check('a text with CR LF and no header', await taken(other, 'p|rint', 'pkg'), 'not in the list');
    check('its import', await taken(other, '{ |print', 'json'), 'other.joy:1:1-1 "json :: #import \\"std/json\\";\\r\\n\\r\\n"');
    other.close();
}

// The server itself, without the extension: what a wrong or a late message gives.
function protocol() {
    const p = child_process.spawn(joy, ['lsp']);
    const send = m => {
        const text = typeof m === 'string' ? m : JSON.stringify(m);
        p.stdin.write('Content-Length: ' + Buffer.byteLength(text) + '\r\nContent-Type: x\r\n\r\n' + text);
    };
    let out = '';
    p.stdout.on('data', d => { out += d; });
    send({ jsonrpc: '2.0', id: 1, method: 'initialize', params: {} });
    send('{"id": 2, ');
    send({ jsonrpc: '2.0', id: 'x', method: 'textDocument/rename', params: {} });
    send({ jsonrpc: '2.0', method: '$/setTrace', params: {} });
    send({ jsonrpc: '2.0', id: 4, method: 'textDocument/hover', params: { textDocument: { uri: 'file:///none.joy' }, position: { line: 0, character: 0 } } });
    send({ jsonrpc: '2.0', id: 5, method: 'shutdown' });
    send({ jsonrpc: '2.0', id: 6, method: 'textDocument/hover', params: {} });
    send({ jsonrpc: '2.0', method: 'exit' });
    return new Promise(resolve => p.on('exit', code => {
        const answers = out.split(/Content-Length: \d+\r\n\r\n/).slice(1).map(t => JSON.parse(t));
        check('answers', answers.map(a => a.id + ' ' + (a.error ? a.error.code : a.result && a.result.serverInfo ? a.result.serverInfo.name : a.result)).join('; '),
            '1 joy; null -32700; x -32601; 4 null; 5 null; 6 -32600');
        check('exit code', code, 0);
        resolve();
    }));
}

async function main() {
    const extension = require(path.resolve(extension_path));
    const context = { subscriptions: [] };
    extension.activate(context);
    await project();
    await other_programs();
    await calls();
    await literals_and_imports();
    extension.deactivate();
    await protocol();

    // A joyc that is not there: a message, and no answer that never comes.
    joy_setting = path.join(folder, 'no-such-joyc');
    listeners.configuration({ affectsConfiguration: () => true });
    const one = new Document('lone/one.joy');
    check('no joyc', await definition(one, 'twi|ce'), 'null');
    check('its message', messages.length, 1);

    console.log((failed ? 'FAIL ' : '') + (passed + failed) + ' checks, ' + failed + ' failed');
    process.exit(failed ? 1 : 0);
}

main().catch(e => { console.log('FAIL ' + e.stack); process.exit(1); });
