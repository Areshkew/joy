#!/usr/bin/env python3
# Independent Python implementation of the markut port, written from spec.md.
import os
import sys
import hashlib
import collections

# ----------------------------- Locations ---------------------------------

class Loc:
    __slots__ = ('file', 'row', 'col')
    def __init__(self, file, row, col):
        self.file = file
        self.row = row
        self.col = col

def locstr(loc):
    return "%s:%d:%d" % (loc.file, loc.row + 1, loc.col + 1)

class Token:
    __slots__ = ('kind', 'loc', 'text', 'value')
    def __init__(self, kind, loc, text='', value=0):
        self.kind = kind          # printed kind name
        self.loc = loc
        self.text = text
        self.value = value
    def copy(self):
        return Token(self.kind, self.loc, self.text, self.value)

class LexError(Exception):
    pass

# ----------------------------- Formatting --------------------------------

def format_int(n, minimum=1, padding='0'):
    s = str(n)
    if len(s) < minimum:
        s = padding * (minimum - len(s)) + s
    return s

def ts(m):
    if m < 0:
        sign = '-'
        a = -m
    else:
        sign = ''
        a = m
    hours = a // 3600000
    minutes = (a // 60000) % 60
    seconds = (a // 1000) % 60
    ms = a % 1000
    return "%s%s:%s:%s.%s" % (
        sign,
        format_int(hours, 2, '0'),
        format_int(minutes, 2, '0'),
        format_int(seconds, 2, '0'),
        format_int(ms, 3, '0'),
    )

def youtube_ts(m):
    if m < 0:
        sign = '-'
        a = -m
    else:
        sign = ''
        a = m
    hours = a // 3600000
    minutes = (a // 60000) % 60
    seconds = (a // 1000) % 60
    return "%s%s:%s:%s" % (
        sign,
        format_int(hours, 2, '0'),
        format_int(minutes, 2, '0'),
        format_int(seconds, 2, '0'),
    )

def ffmpeg_secs(m):
    if m >= 0:
        q = m // 1000
        rem = m - q * 1000
        return "%d.%s" % (q, format_int(rem, 3, '0'))
    else:
        q = -((-m) // 1000)
        rem = m - q * 1000
        sign = '-' if rem < 0 else ''
        return "%d.%s%s" % (q, sign, format_int(abs(rem), 3, '0'))

# ----------------------------- Lexer -------------------------------------

ASCII_WS = set([9, 10, 11, 12, 13, 32])
HEX_DIGITS = b'0123456789abcdefABCDEF'
LITERAL_TOKENS = {
    ord('['): ('open bracket', 1),
    ord(']'): ('close bracket', 1),
    ord('{'): ('open curly', 1),
    ord('}'): ('close curly', 1),
    ord('('): ('open paren', 1),
    ord(')'): ('close paren', 1),
    ord('*'): ('asterisk', 1),
    ord('-'): ('dash', 1),
    ord('+'): ('plus', 1),
}

def is_digit(ch):
    return '0' <= ch <= '9'

def is_nonempty_digits(s):
    if not s:
        return False
    for c in s:
        if not is_digit(c):
            return False
    return True
class Lexer:
    def __init__(self, data, filename):
        self.data = data
        self.n = len(data)
        self.file = filename
        self.pos = 0
        self.row = 0
        self.bol = 0

    def loc_now(self):
        return Loc(self.file, self.row, self.pos - self.bol)

    def skip_ws_comments(self):
        d = self.data
        n = self.n
        while True:
            while self.pos < n and d[self.pos] in ASCII_WS:
                if d[self.pos] == 10:
                    self.pos += 1
                    self.row += 1
                    self.bol = self.pos
                else:
                    self.pos += 1
            if self.pos + 1 < n and d[self.pos] == 47 and d[self.pos + 1] == 47:
                self.pos += 2
                while self.pos < n:
                    if d[self.pos] == 10:
                        self.pos += 1
                        self.row += 1
                        self.bol = self.pos
                        break
                    self.pos += 1
                continue
            if self.pos + 1 < n and d[self.pos] == 47 and d[self.pos + 1] == 42:
                self.pos += 2
                while self.pos < n:
                    if self.pos + 1 < n and d[self.pos] == 42 and d[self.pos + 1] == 47:
                        self.pos += 2
                        break
                    if d[self.pos] == 10:
                        self.pos += 1
                        self.row += 1
                        self.bol = self.pos
                    else:
                        self.pos += 1
                continue
            break

    def _decode(self, arr):
        return bytes(arr).decode('utf-8', errors='surrogateescape')

    def _lex_string(self, start_loc):
        d = self.data
        n = self.n
        quote = d[self.pos]
        self.pos += 1
        begin = self.pos  # first byte after opening quote (absolute offset)
        out = []
        while True:
            if self.pos >= n:
                loc = Loc(self.file, self.row, begin)
                q = chr(quote)
                raise LexError("%s: ERROR: Expected '%s' at the end of this string literal" % (
                    locstr(loc), q))
            b = d[self.pos]
            if b == quote:
                self.pos += 1
                return Token('string literal', start_loc, text=self._decode(out))
            if b == 92:  # backslash
                self.pos += 1
                if self.pos >= n:
                    raise LexError("%s: ERROR: Unfinished escape sequence" % locstr(self.loc_now()))
                esc = d[self.pos]
                if esc == ord('0'):
                    out.append(0)
                    self.pos += 1
                elif esc == ord('n'):
                    out.append(10)
                    self.pos += 1
                elif esc == ord('r'):
                    out.append(13)
                    self.pos += 1
                elif esc == ord('\\'):
                    out.append(92)
                    self.pos += 1
                elif esc == ord('x'):
                    self.pos += 1  # consume x
                    val = 0
                    for i in range(2):
                        if self.pos >= n:
                            raise LexError(
                                "%s: ERROR: Unfinished hexadecimal value of a byte. Expected 2 hex digits, but got %d." % (
                                    locstr(self.loc_now()), i))
                        c = d[self.pos]
                        if c in HEX_DIGITS:
                            if 48 <= c <= 57:
                                hv = c - 48
                            elif 65 <= c <= 70:
                                hv = c - 65 + 10
                            else:
                                hv = c - 97 + 10
                            val = val * 16 + hv
                            self.pos += 1
                        else:
                            loc = self.loc_now()
                            raise LexError("%s: ERROR: Expected hex digit, but got `%s`" % (
                                locstr(loc), chr(c)))
                    out.append(val & 0xff)
                elif esc == quote:
                    out.append(quote)
                    self.pos += 1
                else:
                    loc = self.loc_now()
                    raise LexError("%s: ERROR: Unknown escape sequence starting with %s" % (
                        locstr(loc), chr(esc)))
            else:
                if b == 10:
                    self.pos += 1
                    self.row += 1
                    self.bol = self.pos
                    out.append(10)
                else:
                    self.pos += 1
                    out.append(b)

    def next_token(self):
        self.skip_ws_comments()
        start_loc = self.loc_now()
        d = self.data
        n = self.n
        if self.pos >= n:
            return Token('end of file', start_loc)
        b = d[self.pos]
        if 48 <= b <= 57:
            s = self.pos
            while self.pos < n and (48 <= d[self.pos] <= 57 or d[self.pos] == 58 or d[self.pos] == 46):
                self.pos += 1
            lexeme = d[s:self.pos].decode('ascii')
            value = parse_timestamp(lexeme, start_loc)
            return Token('timestamp', start_loc, text=lexeme, value=value)
        if (65 <= b <= 90) or (97 <= b <= 122) or b == 95:
            s = self.pos
            while self.pos < n:
                c = d[self.pos]
                if (65 <= c <= 90) or (97 <= c <= 122) or (48 <= c <= 57) or c == 95:
                    self.pos += 1
                else:
                    break
            text = d[s:self.pos].decode('ascii')
            return Token('symbol', start_loc, text=text)
        if b == 34 or b == 39:
            return self._lex_string(start_loc)
        if b == 46 and self.pos + 2 < n and d[self.pos:self.pos+3] == b'...':
            self.pos += 3
            return Token('ellipsis', start_loc)
        if b in LITERAL_TOKENS:
            kind, length = LITERAL_TOKENS[b]
            self.pos += length
            return Token(kind, start_loc)
        raise LexError("%s: ERROR: Invalid token" % locstr(start_loc))

def parse_timestamp(T, L):
    Ls = locstr(L)
    fields = T.split(':')
    if len(fields) == 3:
        hours_s = fields[0]
        minutes_s = fields[1]
        secpart = fields[2]
    elif len(fields) == 2:
        hours_s = None
        minutes_s = fields[0]
        secpart = fields[1]
    elif len(fields) == 1:
        hours_s = None
        minutes_s = None
        secpart = fields[0]
    else:
        raise LexError('%s: ERROR: Unexpected amount of components in the timestamp (%d): "%s"' % (
            Ls, len(fields), T))
    if hours_s is not None:
        if not is_nonempty_digits(hours_s):
            raise LexError('%s: ERROR: invalid hours "%s"' % (Ls, hours_s))
        hours = int(hours_s)
    else:
        hours = 0
    if minutes_s is not None:
        if not is_nonempty_digits(minutes_s):
            raise LexError('%s: ERROR: invalid minutes "%s"' % (Ls, minutes_s))
        minutes = int(minutes_s)
    else:
        minutes = 0
    sparts = secpart.split('.')
    if len(sparts) == 2:
        sec_s = sparts[0]
        ms_s = sparts[1]
        if not is_nonempty_digits(sec_s):
            raise LexError('%s: ERROR: invalid seconds "%s"' % (Ls, sec_s))
        milliseconds = 0
        place = 100
        for i in range(3):
            if i < len(ms_s):
                c = ms_s[i]
                if not is_digit(c):
                    raise LexError('%s: ERROR: invalid milliseconds "%s"' % (Ls, ms_s))
                milliseconds += int(c) * place
            place //= 10
        seconds = int(sec_s)
    elif len(sparts) == 1:
        sec_s = sparts[0]
        if not is_nonempty_digits(sec_s):
            raise LexError('%s: ERROR: invalid seconds "%s"' % (Ls, sec_s))
        seconds = int(sec_s)
        milliseconds = 0
    else:
        raise LexError('%s: ERROR: Unexpected amount of components in the seconds (%d): "%s"' % (
            Ls, len(sparts), secpart))
    return hours * 3600000 + minutes * 60000 + seconds * 1000 + milliseconds
# ----------------------------- State -------------------------------------

class PendingChapter:
    __slots__ = ('loc', 'timestamp', 'label')
    def __init__(self, loc, timestamp, label):
        self.loc = loc
        self.timestamp = timestamp
        self.label = label

class Chapter:
    __slots__ = ('loc', 'timestamp', 'label')
    def __init__(self, loc, timestamp, label):
        self.loc = loc
        self.timestamp = timestamp
        self.label = label

class Chunk:
    __slots__ = ('loc', 'start', 'end', 'input_path', 'chat_log', 'blur', 'unfinished', 'extra_out_flags')
    def __init__(self, loc, start, end, input_path, chat_log, blur=False, unfinished=False):
        self.loc = loc
        self.start = start
        self.end = end
        self.input_path = input_path
        self.chat_log = chat_log
        self.blur = blur
        self.unfinished = unfinished
        self.extra_out_flags = []

class Cut:
    __slots__ = ('start_loc', 'start_offset', 'start_chunk', 'end_loc', 'end_offset', 'end_chunk', 'closed')
    def __init__(self, start_loc, start_offset, start_chunk, end_loc, end_offset, end_chunk, closed):
        self.start_loc = start_loc
        self.start_offset = start_offset
        self.start_chunk = start_chunk
        self.end_loc = end_loc
        self.end_offset = end_offset
        self.end_chunk = end_chunk
        self.closed = closed

class Context:
    def __init__(self):
        self.stack = []
        self.pending = []
        self.input_path = ""
        self.input_path_log = []
        self.output_path = "output.mp4"
        self.chat_log = []
        self.chat_offset = 0
        self.chats_loaded = 0
        self.chunks = []
        self.chunks_defined_for_current_input = 0
        self.chapters = []
        self.cuts = []
        self.chap_offset = 0
        self.video_codec = None
        self.video_bitrate = None
        self.audio_codec = None
        self.audio_bitrate = None
        self.extra_out_flags = []
        self.extra_in_flags = []
        self.diags = []

def enc(s):
    return s.encode('utf-8', errors='surrogateescape')

# ----------------------------- Chat slicing -------------------------------

class Group:
    __slots__ = ('time_offset', 'messages')
    def __init__(self, time_offset, messages):
        self.time_offset = time_offset
        self.messages = messages

class Message:
    __slots__ = ('nickname', 'color', 'text')
    def __init__(self, nickname, color, text):
        self.nickname = nickname
        self.color = color
        self.text = text

def clone_groups(groups):
    out = []
    for g in groups:
        msgs = [Message(m.nickname, m.color, m.text) for m in g.messages]
        out.append(Group(g.time_offset, msgs))
    return out

def slice_chat_log(chat_log, start, end):
    count = len(chat_log)
    lower = 0
    while lower < count and chat_log[lower].time_offset < start:
        lower += 1
    upper = lower
    while upper < count and chat_log[upper].time_offset <= end:
        upper += 1
    if lower < count:
        return chat_log[lower:upper]
    return []

# ----------------------------- CSV loader --------------------------------

def parse_csv_time_prefix(s):
    n = len(s)
    i = 0
    if i < n and (s[i] == '+' or s[i] == '-'):
        i += 1
    dstart = i
    while i < n and '0' <= s[i] <= '9':
        i += 1
    if i == dstart:
        return None
    try:
        return int(s[:i])
    except ValueError:
        return None

def load_csv(path):
    try:
        with open(path, 'rb') as f:
            data = f.read()
    except OSError:
        return (False, [], None)
    text = data.decode('utf-8')
    text = text.replace('\r\n', '\n')
    lines = text.split('\n')
    groups = []
    i = 0
    nlines = len(lines)
    while i < nlines:
        line = lines[i]
        if i == 0 and line == 'time,user_name,user_color,message':
            i += 1
            continue
        if len(line) == 0:
            break
        parts = line.split(',', 3)
        time_field = parts[0]
        nickname = parts[1] if len(parts) > 1 else ''
        color = parts[2] if len(parts) > 2 else ''
        mtext = parts[3] if len(parts) > 3 else ''
        secs = parse_csv_time_prefix(time_field)
        if secs is None:
            return (False, [], "%s:%d: invalid timestamp" % (path, i))
        time_offset = secs * 1000
        if len(mtext) >= 2 and mtext[0] == '"' and mtext[-1] == '"':
            mtext = mtext[1:-1]
        groups.append(Group(time_offset, [Message(nickname, color, mtext)]))
        i += 1
    groups.sort(key=lambda g: g.time_offset)
    result = []
    for g in groups:
        if result and result[-1].time_offset == g.time_offset:
            result[-1].messages.extend(g.messages)
        else:
            result.append(g)
    return (True, result, None)

# ----------------------------- Interpreter -------------------------------

def read_file(path):
    try:
        with open(path, 'rb') as f:
            return f.read()
    except OSError:
        return None

def type_check(ctx, func_loc, expected, fail_msg):
    N = len(expected)
    if len(ctx.stack) < N:
        ctx.diags.append("%s: ERROR: Expected %d arguments but got %d" % (
            locstr(func_loc), N, len(ctx.stack)))
        if fail_msg:
            ctx.diags.append("%s: ERROR: %s" % (locstr(func_loc), fail_msg))
        return None
    popped = []
    for kind in expected:
        tok = ctx.stack.pop()
        if tok.kind != kind:
            ctx.diags.append("%s: ERROR: Expected %s but got %s" % (
                locstr(tok.loc), kind, tok.kind))
            if fail_msg:
                ctx.diags.append("%s: ERROR: %s" % (locstr(func_loc), fail_msg))
            return None
        popped.append(tok)
    return popped

def evaluate_bytes(ctx, data, filename):
    lexer = Lexer(data, filename)
    while True:
        try:
            tok = lexer.next_token()
        except LexError as e:
            ctx.diags.append(str(e))
            return False
        if tok.kind == 'end of file':
            return True
        if tok.kind == 'dash':
            if not op_arith(ctx, tok, True):
                return False
        elif tok.kind == 'plus':
            if not op_arith(ctx, tok, False):
                return False
        elif tok.kind in ('string literal', 'timestamp'):
            ctx.stack.append(tok)
        elif tok.kind == 'symbol':
            fn = FUNCTIONS.get(tok.text)
            if fn is None:
                ctx.diags.append("%s: ERROR: Unknown command %s" % (locstr(tok.loc), tok.text))
                return False
            if not fn(ctx, tok):
                return False
        else:
            ctx.diags.append("%s: ERROR: Unexpected token %s" % (locstr(tok.loc), tok.kind))
            return False

def op_arith(ctx, tok, is_sub):
    fail_msg = 'type check failed for subtraction' if is_sub else 'type check failed for addition'
    args = type_check(ctx, tok.loc, ['timestamp', 'timestamp'], fail_msg)
    if args is None:
        return False
    a = args[0]  # top
    b = args[1]  # below
    val = (b.value - a.value) if is_sub else (b.value + a.value)
    ctx.stack.append(Token('timestamp', tok.loc, text='', value=val))
    return True
# ----------------------------- Functions ---------------------------------

def fn_home(ctx, ftok):
    try:
        home = os.path.expanduser('~')
    except Exception:
        home = ''
    if not home:
        ctx.diags.append("%s: ERROR: could not get home folder" % locstr(ftok.loc))
        return False
    ctx.stack.append(Token('string literal', ftok.loc, text=home))
    return True

def fn_concat(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal', 'string literal'],
                      'type check failed for concat')
    if args is None:
        return False
    top = args[0]
    below = args[1]
    ctx.stack.append(Token('string literal', ftok.loc, text=below.text + top.text))
    return True

def fn_include_if_exists(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'],
                      'type check failed for include_if_exists')
    if args is None:
        return False
    path_tok = args[0]
    path = path_tok.text
    data = read_file(path)
    if data is None:
        ctx.diags.append('%s: WARNING: could not read file "%s"' % (locstr(path_tok.loc), path))
        return True
    return evaluate_bytes(ctx, data, path)

def fn_video_bitrate(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'],
                      'type check failed for video_bitrate')
    if args is None:
        return False
    ctx.video_bitrate = args[0]
    return True

def fn_outf(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'], 'type check failed for outf')
    if args is None:
        return False
    ctx.extra_out_flags.append(args[0])
    return True

def fn_input(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'], 'type check failed for input')
    if args is None:
        return False
    tok = args[0]
    if tok.text == '':
        ctx.diags.append("%s: ERROR: cannot set empty input path" % locstr(tok.loc))
        return False
    ctx.input_path = tok.text
    ctx.input_path_log.append(tok)
    ctx.chunks_defined_for_current_input = 0
    return True

def fn_dup(ctx, ftok):
    if len(ctx.stack) < 1:
        ctx.diags.append("%s: Expected 1 arguments but got %d" % (locstr(ftok.loc), len(ctx.stack)))
        return False
    ctx.stack.append(ctx.stack[-1].copy())
    return True

def fn_chapter(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal', 'timestamp'],
                      'type check failed for chapter')
    if args is None:
        return False
    title = args[0]
    tstok = args[1]
    ctx.pending.append(PendingChapter(tstok.loc, tstok.value, title.text))
    return True

def fn_chunk(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['timestamp', 'timestamp'],
                      'type check failed for chunk')
    if args is None:
        return False
    endt = args[0]
    startt = args[1]
    start = startt.value
    end = endt.value
    if start < 0:
        ctx.diags.append("%s: ERROR: the start of the chunk is negative %s" % (
            locstr(startt.loc), ts(start)))
        return False
    if end < 0:
        ctx.diags.append("%s: ERROR: the end of the chunk is negative %s" % (
            locstr(endt.loc), ts(end)))
        return False
    if start > end:
        ctx.diags.append("%s: ERROR: the end of the chunk %s is earlier than its start %s" % (
            locstr(endt.loc), ts(end), ts(start)))
        ctx.diags.append("%s: NOTE: the start is located here" % locstr(startt.loc))
        return False
    chat_copy = clone_groups(slice_chat_log(ctx.chat_log, start, end))
    chunk = Chunk(ftok.loc, start, end, ctx.input_path, chat_copy)
    ctx.chunks.append(chunk)
    for pend in ctx.pending:
        if pend.timestamp < start or end < pend.timestamp:
            ctx.diags.append('%s: ERROR: the timestamp %s of chapter "%s" is outside of the the current chunk' % (
                locstr(pend.loc), ts(pend.timestamp), pend.label))
            ctx.diags.append("%s: NOTE: which starts at %s" % (locstr(startt.loc), ts(start)))
            ctx.diags.append("%s: NOTE: and ends at %s" % (locstr(endt.loc), ts(end)))
            return False
        ctx.chapters.append(Chapter(pend.loc, pend.timestamp - start + ctx.chap_offset, pend.label))
    ctx.chap_offset += end - start
    ctx.pending.clear()
    ctx.chunks_defined_for_current_input += 1
    return True

def fn_chat(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'], 'type check failed for chat')
    if args is None:
        return False
    path = args[0].text
    ok, groups, diag = load_csv(path)
    if diag is not None:
        ctx.diags.append(diag)
    if not ok:
        return False
    ctx.chat_log = groups
    ctx.chat_offset = 0
    ctx.chats_loaded += 1
    return True

def fn_chat_pin(ctx, ftok):
    L = locstr(ftok.loc)
    if ctx.chats_loaded == 0:
        ctx.diags.append("%s: ERROR: chat pins should be applied after a `chat` command. Otherwise they are applied to nothing." % L)
        return False
    if ctx.chunks_defined_for_current_input > 0:
        ctx.diags.append("%s: ERROR: chat pins should be applied before any `chunk` commands within a single `input`. This is due to `chunk` commands making copies of the chat slices that are not affected by the consequent chat pins" % L)
        return False
    args = type_check(ctx, ftok.loc, ['timestamp', 'timestamp'],
                      'type check failed for chat_pin')
    if args is None:
        return False
    chat = args[0]   # top
    video = args[1]  # below
    if video.value < 0:
        ctx.diags.append("%s: ERROR: the video timestamp of the chat pin is negative %s" % (
            locstr(video.loc), ts(video.value)))
        return False
    if chat.value < 0:
        ctx.diags.append("%s: ERROR: the chat timestamp of the chat pin is negative %s" % (
            locstr(chat.loc), ts(chat.value)))
        return False
    if ctx.chat_log:
        last = ctx.chat_log[-1].time_offset
        chat_t = chat.value - ctx.chat_offset
        delta = chat_t - video.value
        before = slice_chat_log(ctx.chat_log, 0, video.value)
        after = slice_chat_log(ctx.chat_log, chat_t, last)
        new_before = clone_groups(before)
        new_after = clone_groups(after)
        for g in new_after:
            g.time_offset -= delta
        ctx.chat_offset += delta
        ctx.chat_log = new_before + new_after
    return True
def fn_no_chat(ctx, ftok):
    ctx.chat_log = []
    ctx.chat_offset = 0
    return True

def fn_cut(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['timestamp'], 'type check failed for cut')
    if args is None:
        return False
    off = args[0].value
    ctx.cuts.append(Cut(ftok.loc, off, len(ctx.chunks) - 1,
                        ftok.loc, off, len(ctx.chunks), True))
    return True

def fn_unfinished(ctx, ftok):
    if not ctx.chunks:
        ctx.diags.append("%s: ERROR: no chunks defined for marking as unfinished" % locstr(ftok.loc))
        return False
    ctx.chunks[-1].unfinished = True
    return True

def fn_blur(ctx, ftok):
    if not ctx.chunks:
        ctx.diags.append("%s: ERROR: no chunks defined for a blur" % locstr(ftok.loc))
        return False
    ctx.chunks[-1].blur = True
    return True

def fn_drop_chapter(ctx, ftok):
    if ctx.pending:
        ctx.pending.pop()
        return True
    if ctx.chapters:
        ctx.chapters.pop()
        return True
    ctx.diags.append("%s: ERROR: no chapters defined for removal" % locstr(ftok.loc))
    return False

def fn_drop_chunk(ctx, ftok):
    if not ctx.chunks:
        ctx.diags.append("%s: ERROR: no chunks defined for removal" % locstr(ftok.loc))
        return False
    ctx.chunks.pop()
    return True

def fn_video_codec(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'], 'type check failed for video_codec')
    if args is None:
        return False
    ctx.video_codec = args[0]
    return True

def fn_audio_codec(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'], 'type check failed for audio_codec')
    if args is None:
        return False
    ctx.audio_codec = args[0]
    return True

def fn_audio_bitrate(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'], 'type check failed for audio_bitrate')
    if args is None:
        return False
    ctx.audio_bitrate = args[0]
    return True

def fn_chunk_outf(ctx, ftok):
    if not ctx.chunks:
        ctx.diags.append("%s: ERROR: no chunks defined to add extra output flag to" % locstr(ftok.loc))
        return False
    args = type_check(ctx, ftok.loc, ['string literal'], 'type check failed for chunk_outf')
    if args is None:
        return False
    ctx.chunks[-1].extra_out_flags.append(args[0])
    return True

def fn_inf(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'], 'type check failed for inf')
    if args is None:
        return False
    ctx.extra_in_flags.append(args[0])
    return True

def fn_over(ctx, ftok):
    if len(ctx.stack) < 2:
        ctx.diags.append("%s: Expected 2 arguments but got %d" % (locstr(ftok.loc), len(ctx.stack)))
        return False
    ctx.stack.append(ctx.stack[-2].copy())
    return True

def fn_swap(ctx, ftok):
    if len(ctx.stack) < 2:
        ctx.diags.append("%s: Expected 2 arguments but got %d" % (locstr(ftok.loc), len(ctx.stack)))
        return False
    ctx.stack[-1], ctx.stack[-2] = ctx.stack[-2], ctx.stack[-1]
    return True

def fn_drop(ctx, ftok):
    if len(ctx.stack) < 1:
        ctx.diags.append("%s: Expected 1 arguments but got %d" % (locstr(ftok.loc), len(ctx.stack)))
        return False
    ctx.stack.pop()
    return True

def fn_cut_end(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['timestamp'], 'type check failed for cut_end')
    if args is None:
        return False
    endv = args[0].value
    if not ctx.cuts:
        ctx.diags.append("%s: ERROR: no cuts to close" % locstr(ftok.loc))
        return False
    prev = ctx.cuts[-1]
    if prev.closed:
        ctx.diags.append("%s: ERROR: no cuts to close" % locstr(ftok.loc))
        ctx.diags.append("%s: NOTE: previous cut was closed here" % locstr(prev.end_loc))
        return False
    prev.closed = True
    prev.end_loc = ftok.loc
    prev.end_chunk = len(ctx.chunks)
    prev.end_offset = endv
    return True

def fn_cut_start(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['timestamp'], 'type check failed for cut_start')
    if args is None:
        return False
    startv = args[0].value
    if ctx.cuts and not ctx.cuts[-1].closed:
        prev = ctx.cuts[-1]
        ctx.diags.append("%s: ERROR: you are starting a new cut before closing the previous one" % locstr(ftok.loc))
        ctx.diags.append("%s: NOTE: the previous cut is started here" % locstr(prev.start_loc))
        return False
    ctx.cuts.append(Cut(ftok.loc, startv, len(ctx.chunks) - 1,
                        Loc('', 0, 0), 0, 0, False))
    return True

def fn_include(ctx, ftok):
    args = type_check(ctx, ftok.loc, ['string literal'], 'type check failed for include')
    if args is None:
        return False
    path_tok = args[0]
    path = path_tok.text
    data = read_file(path)
    if data is None:
        ctx.diags.append('%s: ERROR: could not read file "%s"' % (locstr(path_tok.loc), path))
        return False
    return evaluate_bytes(ctx, data, path)

FUNCTIONS = {
    'home': fn_home,
    'concat': fn_concat,
    'include_if_exists': fn_include_if_exists,
    'video_bitrate': fn_video_bitrate,
    'outf': fn_outf,
    'input': fn_input,
    'dup': fn_dup,
    'chapter': fn_chapter,
    'chunk': fn_chunk,
    'chat': fn_chat,
    'chat_pin': fn_chat_pin,
    'no_chat': fn_no_chat,
    'cut': fn_cut,
    'unfinished': fn_unfinished,
    'blur': fn_blur,
    'drop_chapter': fn_drop_chapter,
    'drop_chunk': fn_drop_chunk,
    'video_codec': fn_video_codec,
    'audio_codec': fn_audio_codec,
    'audio_bitrate': fn_audio_bitrate,
    'chunk_outf': fn_chunk_outf,
    'inf': fn_inf,
    'over': fn_over,
    'swap': fn_swap,
    'drop': fn_drop,
    'cut_end': fn_cut_end,
    'cut_start': fn_cut_start,
    'include': fn_include,
}
# ----------------------------- Finish checks -----------------------------

def finish_checks(ctx):
    failed = False
    nchap = len(ctx.chapters)
    for i in range(nchap - 1):
        a = ctx.chapters[i]
        b = ctx.chapters[i + 1]
        duration = b.timestamp - a.timestamp
        if duration < 10000:
            ctx.diags.append(
                '%s: ERROR: the chapter "%s" has duration %s which is shorter than the minimal allowed YouTube chapter duration which is %s (See https://support.google.com/youtube/answer/9884579)' % (
                    locstr(a.loc), a.label, ts(duration), ts(10000)))
            ctx.diags.append("%s: NOTE: the chapter ends here" % locstr(b.loc))
            failed = True
    if nchap >= 1 and ctx.chapters[0].timestamp > 0:
        ch = ctx.chapters[0]
        ctx.diags.append(
            "%s: ERROR: first chapter must start at 0:00:00 of the output video. But this one starts at %s (See https://support.google.com/youtube/answer/9884579)" % (
                locstr(ch.loc), ts(ch.timestamp)))
        failed = True
    if ctx.stack or ctx.pending:
        for tok in ctx.stack:
            ctx.diags.append("%s: ERROR: unused argument" % locstr(tok.loc))
            failed = True
        for pend in ctx.pending:
            ctx.diags.append("%s: ERROR: unused chapter" % locstr(pend.loc))
            failed = True
    for cut in ctx.cuts:
        if not cut.closed:
            ctx.diags.append("%s: ERROR: unclosed cut" % locstr(cut.start_loc))
            failed = True
    return not failed

# ----------------------------- Summary -----------------------------------

def chunk_hash(ctx, chunk):
    args = []
    args.append('-ss')
    args.append(ffmpeg_secs(chunk.start))
    for tok in ctx.extra_in_flags:
        args.append(tok.text)
    args.append('-i')
    args.append(chunk.input_path)
    args.append('-c:v')
    args.append(ctx.video_codec.text if ctx.video_codec is not None else 'libx264')
    args.append('-vb')
    args.append(ctx.video_bitrate.text if ctx.video_bitrate is not None else '4000k')
    args.append('-c:a')
    args.append(ctx.audio_codec.text if ctx.audio_codec is not None else 'aac')
    args.append('-ab')
    args.append(ctx.audio_bitrate.text if ctx.audio_bitrate is not None else '300k')
    args.append('-t')
    args.append(ffmpeg_secs(chunk.end - chunk.start))
    if chunk.blur:
        args.append('-vf')
        args.append('boxblur=50:5')
    for tok in ctx.extra_out_flags:
        args.append(tok.text)
    for tok in chunk.extra_out_flags:
        args.append(tok.text)
    joined = '\n'.join(args)
    return hashlib.sha1(enc(joined)).hexdigest()

def pad_end(s, w):
    if len(s) >= w:
        return s
    return s + ' ' * (w - len(s))

def padloc(loc, width):
    return pad_end(locstr(loc) + ':', width)

def extract_video_id(s):
    n = len(s)
    i = 0
    while i < n and '0' <= s[i] <= '9':
        i += 1
    vid = s[:i]
    if i >= n or s[i] != '-':
        return ''
    i += 1
    while i < n and (('0' <= s[i] <= '9') or ('a' <= s[i] <= 'f') or s[i] == '-'):
        i += 1
    if s[i:] != '.mp4':
        return ''
    return vid

def build_summary(ctx):
    lines = []
    lines.append('>>> Main Output Parameters:')
    def opt_line(label, tok, default):
        if tok is not None:
            return '%s%s (Defined at %s)' % (label, tok.text, locstr(tok.loc))
        return '%s%s (Default)' % (label, default)
    lines.append(opt_line('Video Codec:   ', ctx.video_codec, 'libx264'))
    lines.append(opt_line('Video Bitrate: ', ctx.video_bitrate, '4000k'))
    lines.append(opt_line('Audio Codec:   ', ctx.audio_codec, 'aac'))
    lines.append(opt_line('Audio Bitrate: ', ctx.audio_bitrate, '300k'))
    lines.append('')
    if ctx.extra_in_flags:
        lines.append('>>> Extra Input Parameters:')
        width = max(len(locstr(t.loc)) + 1 for t in ctx.extra_in_flags)
        for t in ctx.extra_in_flags:
            lines.append('%s %s' % (padloc(t.loc, width), t.text))
        lines.append('')
    if ctx.extra_out_flags:
        lines.append('>>> Extra Output Parameters:')
        width = max(len(locstr(t.loc)) + 1 for t in ctx.extra_out_flags)
        for t in ctx.extra_out_flags:
            lines.append('%s %s' % (padloc(t.loc, width), t.text))
        lines.append('')
    lines.append(r'>>> Twitch Chat Logs (Detected by regex `^([0-9]+)-[0-9a-f\-]+\.mp4$`)')
    if ctx.input_path_log:
        width = max(len(locstr(t.loc)) + 1 for t in ctx.input_path_log)
        for t in ctx.input_path_log:
            vid = extract_video_id(t.text)
            if vid:
                lines.append('%s https://www.twitchchatdownloader.com/video/%s' % (
                    padloc(t.loc, width), vid))
            else:
                lines.append('%s NO MATCH' % padloc(t.loc, width))
    lines.append('')
    chunks = ctx.chunks
    lines.append('>>> Cuts (%d):' % max(len(chunks) - 1, 0))
    if chunks:
        width = max(len(locstr(c.loc)) + 1 for c in chunks)
        cumulative = 0
        for i in range(len(chunks) - 1):
            ch = chunks[i]
            cumulative += ch.end - ch.start
            lines.append('%s Cut %s - %s' % (
                padloc(ch.loc, width),
                format_int(i, 2, ' '),
                ts(cumulative)))
    lines.append('')
    lines.append('>>> Chunks (%d):' % len(chunks))
    if chunks:
        width = max(len(locstr(c.loc)) + 1 for c in chunks)
        for i, ch in enumerate(chunks):
            h = chunk_hash(ctx, ch)[:11]
            lines.append('%s [ ] %s Chunk %s - %s -> %s (Duration: %s)' % (
                padloc(ch.loc, width), h, format_int(i, 2, ' '),
                ts(ch.start), ts(ch.end), ts(ch.end - ch.start)))
    lines.append('')
    lines.append('>>> YouTube Chapters (%d):' % len(ctx.chapters))
    if ctx.chapters:
        width = max(len(locstr(c.loc)) + 1 for c in ctx.chapters)
        for ch in ctx.chapters:
            lines.append('%s - %s - %s' % (
                padloc(ch.loc, width), youtube_ts(ch.timestamp), ch.label))
    lines.append('')
    lines.append('>>> Length:')
    full = sum(c.end - c.start for c in chunks)
    finished = sum(c.end - c.start for c in chunks if not c.unfinished)
    rendered = 0
    lines.append('Rendered Length: %s' % ts(rendered))
    lines.append('Finished Length: %s' % ts(finished))
    lines.append('Full Length:     %s' % ts(full))
    return '\n'.join(lines) + '\n'
# ----------------------------- Subtitles / XML ---------------------------

def parse_hex_color(hexstr):
    if hexstr == '':
        return (0, 0, 0, 0)
    s = hexstr
    if s and s[0] == '#':
        s = s[1:]
    chars = []
    for c in s:
        if 'a' <= c <= 'z':
            chars.append(chr(ord(c) - 32))
        else:
            chars.append(c)
    s = ''.join(chars)
    def hd(c):
        if '0' <= c <= '9':
            return ord(c) - 48
        if 'A' <= c <= 'F':
            return ord(c) - 65 + 10
        return 0
    L = len(s)
    if L == 3:
        r = hd(s[0]) * 17
        g = hd(s[1]) * 17
        b = hd(s[2]) * 17
        a = 254
    elif L == 4:
        r = hd(s[0]) * 17
        g = hd(s[1]) * 17
        b = hd(s[2]) * 17
        a = hd(s[3]) * 17
    elif L == 6:
        r = hd(s[0]) * 16 + hd(s[1])
        g = hd(s[2]) * 16 + hd(s[3])
        b = hd(s[4]) * 16 + hd(s[5])
        a = 254
    elif L == 8:
        r = hd(s[0]) * 16 + hd(s[1])
        g = hd(s[2]) * 16 + hd(s[3])
        b = hd(s[4]) * 16 + hd(s[5])
        a = hd(s[6]) * 16 + hd(s[7])
    else:
        r = g = b = a = 0
    return (r % 256, g % 256, b % 256, a % 256)

def to_hex_string(color):
    r, g, b, a = color
    res = '#%02X%02X%02X' % (r, g, b)
    if a != 254:
        res += '%02X' % a
    return res

def wrap_message(username, separator, message, max_width=25):
    lines = []
    available = max_width
    if len(username) > max_width:
        username = username[:max_width]
        lines.append('')
    else:
        available -= len(username)
    if len(separator) > available:
        separator = separator[:available]
    lines.append(separator)
    available -= len(separator)
    words = message.split()
    first_word = True
    for word in words:
        big = False
        while len(word) > max_width:
            big = True
            if available < 2:
                available = max_width
                lines.append(word[:available])
                first_word = False
            else:
                if not first_word:
                    lines[-1] += ' '
                    available -= 1
                lines[-1] += word[:available]
                first_word = False
            word = word[available:]
            available = 0
        if big:
            lines.append(word)
            available = max_width - len(word)
            first_word = False
            continue
        if len(word) < available:
            if not first_word:
                lines[-1] += ' '
                available -= 1
            lines[-1] += word
            available -= len(word)
        else:
            lines.append(word)
            available = max_width - len(word)
        first_word = False
    return username, lines

class Batch:
    __slots__ = ('time', 'lines')
    def __init__(self, time, lines):
        self.time = time
        self.lines = lines

def generate_batches(messages, max_width=25, separator=': ', max_lines=13):
    ring = collections.deque(maxlen=max_lines)
    batches = []
    for time, user_name, color, message in messages:
        uname, wrapped = wrap_message(user_name, separator, message, max_width)
        if len(wrapped) == 0:
            continue
        ring.append(((uname, color), wrapped[0]))
        for i in range(1, len(wrapped)):
            ring.append((None, wrapped[i]))
        if batches and batches[-1].time == time:
            continue
        batches.append(Batch(time, list(ring)))
    return batches

class Elem:
    __slots__ = ('name', 'attrs', 'children')
    def __init__(self, name, attrs=None, children=None):
        self.name = name
        self.attrs = attrs if attrs is not None else []
        self.children = children if children is not None else []

XML_ESCAPE = {
    '"': '&quot;',
    '&': '&amp;',
    "'": '&apos;',
    '<': '&lt;',
    '>': '&gt;',
}

def xml_escape(s):
    return ''.join(XML_ESCAPE.get(c, c) for c in s)

def xml_serialize(node):
    if not isinstance(node, Elem):
        return xml_escape(node)
    attrs = sorted(node.attrs, key=lambda kv: kv[0].encode('utf-8'))
    attr_str = ''.join(' %s="%s"' % (name, xml_escape(val)) for name, val in attrs)
    if len(node.children) == 0:
        return '<%s%s/>' % (node.name, attr_str)
    inner = ''.join(xml_serialize(ch) for ch in node.children)
    return '<%s%s>%s</%s>' % (node.name, attr_str, inner, node.name)
# Default subtitle parameters
DEFAULT_BOLD = False
DEFAULT_ITALIC = False
DEFAULT_UNDERLINE = False
DEFAULT_FG = (254, 254, 254, 254)
DEFAULT_BG = (254, 254, 254, 0)
DEFAULT_EDGE = (0, 0, 0, 254)
DEFAULT_EDGE_TYPE = 4
DEFAULT_FONT_STYLE = 3
DEFAULT_FONT_SIZE_PERCENT = 0
DEFAULT_TEXT_ALIGNMENT = 0
DEFAULT_HMARGIN = 71
DEFAULT_VSPACING = -1

def generate_xml(batches):
    fg = DEFAULT_FG
    bg = DEFAULT_BG
    edge = DEFAULT_EDGE
    colors = [fg]
    for batch in batches:
        for user, text in batch.lines:
            if user is not None:
                c = user[1]
                if c not in colors:
                    colors.append(c)
    colors.sort(key=lambda c: to_hex_string(c).encode('utf-8'))
    head = Elem('head')
    body = Elem('body')
    root = Elem('timedtext', [('format', '3')], [head, body])
    pen_ids = {}
    for pen_index, color in enumerate(colors):
        attrs = [
            ('id', str(pen_index)),
            ('b', '1' if DEFAULT_BOLD else '0'),
            ('i', '1' if DEFAULT_ITALIC else '0'),
            ('u', '1' if DEFAULT_UNDERLINE else '0'),
            ('fc', to_hex_string(color)),
            ('fo', str(fg[3])),
            ('bc', to_hex_string(bg)),
            ('bo', str(bg[3])),
            ('ec', to_hex_string(edge)),
            ('et', str(DEFAULT_EDGE_TYPE)),
            ('fs', str(DEFAULT_FONT_STYLE)),
            ('sz', str(DEFAULT_FONT_SIZE_PERCENT)),
        ]
        head.children.append(Elem('pen', attrs, []))
        pen_ids[color] = str(pen_index)
    head.children.append(Elem('ws', [
        ('id', '1'),
        ('ju', str(DEFAULT_TEXT_ALIGNMENT)),
    ], []))
    for i in range(13):
        head.children.append(Elem('wp', [
            ('id', str(i)),
            ('ap', '0'),
            ('ah', str(DEFAULT_HMARGIN)),
            ('av', str(i * DEFAULT_VSPACING)),
        ], []))
    default_pen = pen_ids[fg]
    ZWSP = '\u200b'
    last_batch = len(batches) - 1
    for bi in range(last_batch):
        batch = batches[bi]
        nxt = batches[bi + 1]
        duration = nxt.time - batch.time
        if DEFAULT_VSPACING == -1:
            p = Elem('p', [
                ('t', str(batch.time)),
                ('d', str(duration)),
                ('wp', '0'),
                ('ws', '1'),
                ('p', default_pen),
            ], [])
            p.children.append('')
            for user, text in batch.lines:
                if user is not None:
                    uname, color = user
                    p.children.append(Elem('s', [('p', pen_ids[color])], [uname]))
                    p.children.append(ZWSP)
                p.children.append(Elem('s', [('p', default_pen)], [text]))
                p.children.append('\n')
            body.children.append(p)
        else:
            for idx, (user, text) in enumerate(batch.lines):
                p = Elem('p', [
                    ('t', str(batch.time)),
                    ('d', str(duration)),
                    ('wp', str(idx)),
                    ('ws', '1'),
                    ('p', default_pen),
                ], [])
                p.children.append('')
                if user is not None:
                    uname, color = user
                    p.children.append(Elem('s', [('p', pen_ids[color])], [uname]))
                    p.children.append(ZWSP)
                p.children.append(Elem('s', [('p', default_pen)], [text]))
                p.children.append('')
                body.children.append(p)
    return xml_serialize(root)
# ----------------------------- XML parser --------------------------------

ENTITIES = {
    '&quot;': '"',
    '&amp;': '&',
    '&apos;': "'",
    '&lt;': '<',
    '&gt;': '>',
}

def decode_entities(s):
    out = []
    i = 0
    n = len(s)
    while i < n:
        if s[i] == '&':
            matched = False
            for ent, ch in ENTITIES.items():
                if s.startswith(ent, i):
                    out.append(ch)
                    i += len(ent)
                    matched = True
                    break
            if matched:
                continue
            out.append('&')
            i += 1
        else:
            out.append(s[i])
            i += 1
    return ''.join(out)

def parse_xml(text):
    pos = 0
    n = len(text)

    def is_name_char(c):
        return not (c in ' \t\r\n' or c in '/>="\'')

    def parse_element():
        nonlocal pos
        pos += 1  # consume '<'
        start = pos
        while pos < n and is_name_char(text[pos]):
            pos += 1
        name = text[start:pos]
        attrs = []
        while True:
            while pos < n and text[pos] in ' \t\r\n':
                pos += 1
            c = text[pos]
            if c == '/':
                pos += 1
                if pos < n and text[pos] == '>':
                    pos += 1
                return Elem(name, attrs, [])
            if c == '>':
                pos += 1
                break
            astart = pos
            while pos < n and is_name_char(text[pos]):
                pos += 1
            aname = text[astart:pos]
            if pos < n and text[pos] == '=':
                pos += 1
            if pos < n and text[pos] == '"':
                pos += 1
            vstart = pos
            while pos < n and text[pos] != '"':
                pos += 1
            raw = text[vstart:pos]
            if pos < n and text[pos] == '"':
                pos += 1
            attrs.append((aname, decode_entities(raw)))
        children = []
        while True:
            if text.startswith('</', pos):
                pos += 2
                cstart = pos
                while pos < n and text[pos] != '>':
                    pos += 1
                cname = text[cstart:pos]
                if pos < n:
                    pos += 1
                if cname != name:
                    raise ValueError('mismatched tag')
                return Elem(name, attrs, children)
            elif pos < n and text[pos] == '<':
                children.append(parse_element())
            else:
                tstart = pos
                while pos < n and text[pos] != '<':
                    pos += 1
                raw = text[tstart:pos]
                if len(raw) > 0:
                    children.append(decode_entities(raw))
                elif pos >= n:
                    raise ValueError('unexpected EOF')

    if pos < n and text[pos] == '<':
        return parse_element()
    raise ValueError('no root element')

def xml_stats(root):
    elements = 0
    attributes = 0
    text_nodes = 0
    text_chars = 0
    order = []
    counts = {}

    def visit(elem):
        nonlocal elements, attributes, text_nodes, text_chars
        elements += 1
        attributes += len(elem.attrs)
        if elem.name not in counts:
            counts[elem.name] = 0
            order.append(elem.name)
        counts[elem.name] += 1
        for ch in elem.children:
            if isinstance(ch, Elem):
                visit(ch)
            else:
                text_nodes += 1
                text_chars += len(ch)

    visit(root)
    counts_str = ','.join('%s:%d' % (name, counts[name]) for name in order)
    return elements, attributes, text_nodes, text_chars, counts_str

def root_repr(root):
    s = root.name
    for name, val in root.attrs:
        s += ' %s="%s"' % (name, val)
    return s
# ----------------------------- Main program ------------------------------

def escape_chat_text(s):
    out = []
    for c in s:
        if c == '\\':
            out.append('\\\\')
        elif c == '"':
            out.append('\\"')
        elif c == '\n':
            out.append('\\n')
        elif c == '\r':
            out.append('\\r')
        elif c == '\t':
            out.append('\\t')
        else:
            out.append(c)
    return ''.join(out)

def evaluate_input(name):
    ctx = Context()
    path = 'inputs/' + name
    data = read_file(path)
    if data is None:
        ctx.diags.append('ERROR: could not read file "%s"' % path)
        return ctx, False
    ok = evaluate_bytes(ctx, data, path)
    if ok:
        ok = finish_checks(ctx)
    return ctx, ok

def main():
    out = []  # list of str chunks; encode at end with surrogateescape

    out.append('=== inputs ===\n')
    input_dir = 'inputs'
    names = []
    for name in os.listdir(input_dir):
        if name.endswith('.markut'):
            names.append(name)
    names.sort(key=lambda s: s.encode('utf-8'))
    for name in names:
        out.append('=== inputs/%s ===\n' % name)
        ctx, ok = evaluate_input(name)
        result = ''
        for d in ctx.diags:
            result += d
            if not d.endswith('\n'):
                result += '\n'
        if ok:
            result += build_summary(ctx)
        if not result.endswith('\n'):
            result += '\n'
        out.append(result)
        out.append('\n')

    # Parse copied chat-test.ytt
    with open('chat-test.ytt', 'rb') as f:
        ytt_bytes = f.read()
    ytt_text = ytt_bytes.decode('utf-8').replace('\r\n', '\n')
    root = parse_xml(ytt_text)
    elements, attributes, text_nodes, text_chars, counts_str = xml_stats(root)
    canonical = xml_serialize(root)
    canonical_bytes = canonical.encode('utf-8')
    canonical_sha1 = hashlib.sha1(canonical_bytes).hexdigest()
    out.append('=== chat-test.ytt ===\n')
    out.append('root=%s\n' % root_repr(root))
    out.append('elements=%d attributes=%d text_nodes=%d text_chars=%d\n' % (
        elements, attributes, text_nodes, text_chars))
    out.append('counts=%s\n' % counts_str)
    out.append('canonical_sha1=%s\n' % canonical_sha1)

    # Generate from CSV
    ok, groups, diag = load_csv('twitch-2846972015.csv')
    if not ok:
        out.append('=== generated from CSV ===\n')
        if diag is not None:
            out.append(diag + '\n')
        out.append('xml_bytes=0 xml_sha1= matches_chat_test=no\n')
    else:
        messages = []
        for g in groups:
            for m in g.messages:
                messages.append((g.time_offset, m.nickname, parse_hex_color(m.color), m.text))
        batches = generate_batches(messages)
        gen_xml = generate_xml(batches)
        gen_bytes = gen_xml.encode('utf-8')
        gen_sha1 = hashlib.sha1(gen_bytes).hexdigest()
        matches = 'yes' if gen_bytes == canonical_bytes else 'no'
        out.append('=== generated from CSV ===\n')
        out.append('xml_bytes=%d xml_sha1=%s matches_chat_test=%s\n' % (
            len(gen_bytes), gen_sha1, matches))

    # Chat section
    out.append('=== twitch CSV ===\n')
    if not ok:
        if diag is not None:
            out.append(diag + '\n')
    else:
        total_msgs = sum(len(g.messages) for g in groups)
        if groups:
            first_time = groups[0].time_offset
            last_time = groups[-1].time_offset
        else:
            first_time = 0
            last_time = 0
        out.append('csv_groups=%d csv_messages=%d first_time=%d last_time=%d\n' % (
            len(groups), total_msgs, first_time, last_time))
        ranges = [(8000, 75000), (387000, 403000), (10433000, 10434000), (1000, 7000)]
        for start, end in ranges:
            sl = slice_chat_log(groups, start, end)
            gcount = len(sl)
            mcount = sum(len(g.messages) for g in sl)
            out.append('slice %d %d\n' % (start, end))
            out.append('groups=%d messages=%d\n' % (gcount, mcount))
            for g in sl:
                out.append('  group time=%d messages=%d\n' % (g.time_offset, len(g.messages)))
                for m in g.messages:
                    out.append('    message nick=%s color=%s text="%s"\n' % (
                        m.nickname, m.color, escape_chat_text(m.text)))

    full = ''.join(out)
    sys.stdout.buffer.write(enc(full))
    sys.stdout.buffer.flush()

if __name__ == '__main__':
    main()