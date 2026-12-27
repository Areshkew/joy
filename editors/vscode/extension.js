// The part of the extension that runs: it starts "joyc lsp", the language server
// (lib/lsp), tells it what happens in the Joy files that are open, and hands its
// answers to VS Code. It needs no npm package.
'use strict';

const vscode = require('vscode');
const child_process = require('child_process');

const FILES = { language: 'joy', scheme: 'file' };
const MAX_STARTS = 5;           // in three minutes; then something is wrong with joyc

let server = null;              // the process, or null
let starts = [];                // when it was started, in ms
let ready = null;               // resolves when the server has answered "initialize"
let next_id = 1;
let waiting = new Map();        // the id of each request -> { resolve, reject }
let input = Buffer.alloc(0);    // bytes of the server that are not a whole message yet
let errors;                     // the marks of joyc in the Problems panel
let output;                     // the "Joy" list of the Output panel

function activate(context) {
    errors = vscode.languages.createDiagnosticCollection('joy');
    output = vscode.window.createOutputChannel('Joy');
    context.subscriptions.push(errors, output, { dispose: stop });

    const on = (event, action) => context.subscriptions.push(event(action));
    on(vscode.workspace.onDidOpenTextDocument, opened);
    on(vscode.workspace.onDidChangeTextDocument, changed);
    on(vscode.workspace.onDidSaveTextDocument, d => tell(d, 'textDocument/didSave', { textDocument: name_of(d) }));
    on(vscode.workspace.onDidCloseTextDocument, d => {
        tell(d, 'textDocument/didClose', { textDocument: name_of(d) });
    });
    on(vscode.workspace.onDidChangeConfiguration, e => {
        if (!e.affectsConfiguration('joy.path') && !e.affectsConfiguration('joy.allowC')) { return; }
        starts = [];
        stop();
        start();
    });

    const languages = vscode.languages;
    context.subscriptions.push(
        languages.registerDefinitionProvider(FILES, { provideDefinition: definition }),
        languages.registerHoverProvider(FILES, { provideHover: hover }),
        languages.registerReferenceProvider(FILES, { provideReferences: references }),
        languages.registerCompletionItemProvider(FILES, { provideCompletionItems: completion }, '.'),
        languages.registerSignatureHelpProvider(FILES, { provideSignatureHelp: signature }, '(', ','),
        languages.registerDocumentSymbolProvider(FILES, { provideDocumentSymbols: symbols }),
        languages.registerDocumentFormattingEditProvider(FILES, { provideDocumentFormattingEdits: format }));

    // joyc runs the #run code of a program when it checks it, so only in a folder that
    // the user trusts.
    if (vscode.workspace.isTrusted) { start(); } else { on(vscode.workspace.onDidGrantWorkspaceTrust, start); }
}

function deactivate() { stop(); }

// --- The process ---

function start() {
    const now = Date.now();
    starts = starts.filter(t => now - t < 180000);
    if (starts.length >= MAX_STARTS) {
        vscode.window.showErrorMessage('Joy: "joyc lsp" ended ' + MAX_STARTS + ' times. The Output panel has more.');
        return;
    }
    starts.push(now);
    const settings = vscode.workspace.getConfiguration('joy');
    const joy = settings.get('path') || 'joyc';
    const words = settings.get('allowC') ? ['lsp', '--allow-c'] : ['lsp'];
    const p = child_process.spawn(joy, words, { windowsHide: true });
    server = p;
    input = Buffer.alloc(0);
    p.on('error', () => {
        if (server !== p) { return; }
        forget();
        vscode.window.showErrorMessage('Joy: cannot start "' + joy + '". Put joyc on the PATH, or set "joy.path" to its place.');
    });
    p.stdout.on('data', data => { if (server === p) { received(data); } });
    p.stderr.on('data', data => output.append(data.toString()));
    p.stdin.on('error', () => { });     // the end of the process says it
    p.on('exit', code => {
        if (server !== p) { return; }
        output.appendLine('joyc lsp ended with exit code ' + code);
        forget();
        start();
    });
    ready = request('initialize', { processId: process.pid, rootUri: null, capabilities: {} }).then(() => {
        notify('initialized', {});
        vscode.workspace.textDocuments.forEach(opened);
    });
    ready.catch(() => { });
}

function stop() {
    const p = server;
    if (p === null) { return; }
    request('shutdown', null).catch(() => { });
    notify('exit', null);
    forget();
    setTimeout(() => p.kill(), 2000).unref();
}

// The server is gone, and with it the answers that did not come.
function forget() {
    server = null;
    for (const w of waiting.values()) { w.reject(new Error('joyc lsp ended')); }
    waiting.clear();
    errors.clear();
}

// --- Messages ---

function send(message) {
    if (server === null) { return; }
    message.jsonrpc = '2.0';
    const text = JSON.stringify(message);
    server.stdin.write('Content-Length: ' + Buffer.byteLength(text) + '\r\n\r\n' + text);
}

function notify(method, params) { send({ method, params }); }

function request(method, params) {
    if (server === null) { return Promise.reject(new Error('joyc lsp does not run')); }
    const id = next_id++;
    return new Promise((resolve, reject) => {
        waiting.set(id, { resolve, reject });
        send({ id, method, params });
    });
}

function received(data) {
    input = Buffer.concat([input, data]);
    while (true) {
        const end = input.indexOf('\r\n\r\n');
        if (end < 0) { return; }
        const size = Number(/content-length: *(\d+)/i.exec(input.toString('latin1', 0, end))[1]);
        if (input.length < end + 4 + size) { return; }
        const message = JSON.parse(input.toString('utf8', end + 4, end + 4 + size));
        input = input.subarray(end + 4 + size);
        if (message.method === 'textDocument/publishDiagnostics') { show(message.params); }
        const w = waiting.get(message.id);
        if (message.method !== undefined || w === undefined) { continue; }
        waiting.delete(message.id);
        if (message.error) { w.reject(new Error(message.error.message)); } else { w.resolve(message.result); }
    }
}

// --- Files ---

function is_joy(d) { return d.languageId === FILES.language && d.uri.scheme === FILES.scheme; }
function name_of(d) { return { uri: d.uri.toString(), version: d.version }; }

function tell(d, method, params) {
    if (is_joy(d) && ready !== null) { ready.then(() => notify(method, params), () => { }); }
}

function opened(d) {
    tell(d, 'textDocument/didOpen', { textDocument: { ...name_of(d), languageId: FILES.language, text: d.getText() } });
}

function changed(e) {
    if (e.contentChanges.length === 0) { return; }
    // JSON of a range of VS Code is a list; the protocol wants its two names.
    const contentChanges = e.contentChanges.map(c => ({ range: { start: c.range.start, end: c.range.end }, text: c.text }));
    tell(e.document, 'textDocument/didChange', { textDocument: name_of(e.document), contentChanges });
}

function show(params) {
    errors.set(vscode.Uri.parse(params.uri), params.diagnostics.map(d => {
        const mark = new vscode.Diagnostic(range_of(d.range), d.message, vscode.DiagnosticSeverity.Error);
        mark.source = d.source;
        mark.code = { value: d.code, target: vscode.Uri.parse(d.codeDescription.href) };
        return mark;
    }));
}

// --- Answers ---

function range_of(r) { return new vscode.Range(r.start.line, r.start.character, r.end.line, r.end.character); }
function edit_of(e) { return new vscode.TextEdit(range_of(e.range), e.newText); }
function location_of(l) { return new vscode.Location(vscode.Uri.parse(l.uri), range_of(l.range)); }

// Asks the server about document d; the answer, or null when there is none.
async function ask(method, d, params, token) {
    let id;
    try {
        await ready;
        id = next_id;
        const answer = request(method, { textDocument: { uri: d.uri.toString() }, ...params });
        token.onCancellationRequested(() => notify('$/cancelRequest', { id }));
        return await answer;
    } catch {
        return null;
    }
}

async function definition(d, position, token) {
    const l = await ask('textDocument/definition', d, { position }, token);
    return l && location_of(l);
}

async function hover(d, position, token) {
    const h = await ask('textDocument/hover', d, { position }, token);
    return h && new vscode.Hover(new vscode.MarkdownString(h.contents.value));
}

async function references(d, position, context, token) {
    const list = await ask('textDocument/references', d, { position, context }, token);
    return list && list.map(location_of);
}

async function completion(d, position, token) {
    const list = await ask('textDocument/completion', d, { position }, token);
    return list && list.map(i => {
        const item = new vscode.CompletionItem(i.label, i.kind - 1);    // VS Code counts from 0
        item.detail = i.detail;
        item.sortText = i.sortText;
        if (i.additionalTextEdits) { item.additionalTextEdits = i.additionalTextEdits.map(edit_of); }
        return item;
    });
}

async function signature(d, position, token) {
    const h = await ask('textDocument/signatureHelp', d, { position }, token);
    if (h === null) { return null; }
    const help = new vscode.SignatureHelp();
    help.signatures = h.signatures.map(s => {
        const one = new vscode.SignatureInformation(s.label, new vscode.MarkdownString(s.documentation.value));
        one.parameters = s.parameters.map(p => new vscode.ParameterInformation(p.label));
        return one;
    });
    help.activeSignature = h.activeSignature;
    help.activeParameter = h.activeParameter;
    return help;
}

function symbol_of(s) {
    const symbol = new vscode.DocumentSymbol(s.name, '', s.kind - 1, range_of(s.range), range_of(s.selectionRange));
    symbol.children = (s.children || []).map(symbol_of);
    return symbol;
}

async function symbols(d, token) {
    const list = await ask('textDocument/documentSymbol', d, {}, token);
    return list && list.map(symbol_of);
}

async function format(d, options, token) {
    const list = await ask('textDocument/formatting', d, { options }, token);
    return list && list.map(edit_of);
}

module.exports = { activate, deactivate };
