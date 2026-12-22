# joy0i.py: the Joy-0 reference interpreter.
#
# It reads Joy-0 source files, checks the whole program, then runs main.
# The rules come from docs/language/joy0.md. "Section N" in a comment
# means a section of that file.
#
# Usage (section 9):
#     py joy0i.py [--tokens] <input.joy> [<input.joy> ...] [-- <program arguments>]
#
# Exit codes: main's return value modulo 2^32, 1 for a compile error,
# 124 for a runtime error (undefined behaviour), 2 when a file cannot be read.
#
# The file has five parts, in this order:
#     1. Lexer: bytes to tokens (section 2).
#     2. Parser: tokens to a syntax tree, with Pratt parsing (section 3).
#     3. Checker: names, types and layout (sections 4 to 7).
#     4. Interpreter: walks the checked tree; memory is one byte array (section 9).
#     5. Command line.
#
# Only the Python standard library is used.

import fnmatch
import operator
import os
import struct
import sys
import threading


# ===========================================================================
# Errors and positions
# ===========================================================================

# A position is a tuple (file name, line, column). Lines and columns start at 1.


# Formats a position as "file:line:column".
def format_pos(pos):
    return f"{pos[0]}:{pos[1]}:{pos[2]}"


# A lexical, syntax or type error. The program does not run. Exit code 1.
class CompileError(Exception):
    def __init__(self, pos, message):
        super().__init__(message)
        self.pos = pos
        self.message = message


# Undefined behaviour found while the program runs. Exit code 124.
class JoyRuntimeError(Exception):
    def __init__(self, pos, message):
        super().__init__(message)
        self.pos = pos
        self.message = message


# The program called ExitProcess. It carries the exit code.
class ProgramExit(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


# ===========================================================================
# 1. Lexer (section 1 and 2)
# ===========================================================================

KEYWORDS = {
    "if", "else", "while", "break", "continue", "return", "struct",
    "cast", "size_of", "true", "false", "null",
}
DIRECTIVES = {"foreign", "library", "char"}
TWO_CHAR_PUNCT = {"::", ":=", "->", "==", "!=", "<=", ">=", "<<", ">>", "&&", "||", ".*"}
ONE_CHAR_PUNCT = set(":;,.(){}[]=<>+-*/%&|^~!")

NAME_START = set(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_")
NAME_CHARS = NAME_START | set(b"0123456789")
DIGITS = set(b"0123456789")
HEX_DIGITS = set(b"0123456789abcdefABCDEF")

# Escape letter -> byte value, for escapes inside a STRING.
ESCAPES = {
    ord("n"): 10, ord("t"): 9, ord("r"): 13, ord("0"): 0,
    ord("\\"): ord("\\"), ord('"'): ord('"'),
}

LF = 10
CR = 13


# One token. kind is NAME, KEYWORD, INT, STRING, DIRECTIVE, PUNCT, EOF or ERROR.
# text is the token exactly as written. value is the number of an INT,
# the bytes of a STRING, or the CompileError of an ERROR token.
class Token:
    def __init__(self, kind, text, pos, value=None):
        self.kind = kind
        self.text = text
        self.pos = pos
        self.value = value


# Returns True if byte b may appear in a Joy-0 source file (section 1).
def is_allowed_byte(b):
    return b == 9 or b == LF or b == CR or 32 <= b <= 126


# Returns the index of the first byte that Joy-0 does not allow, or len(data).
def first_bad_byte(data):
    for index, b in enumerate(data):
        if not is_allowed_byte(b):
            return index
    return len(data)


# Splits the bytes of one source file into tokens.
# On a lexical error the token list ends with an ERROR token instead of EOF,
# so the parser can report errors in source order.
class Lexer:
    def __init__(self, path, data):
        self.path = path
        self.data = data
        self.i = 0              # index of the next byte
        self.line = 1
        self.line_start = 0     # index of the first byte of the current line
        self.bad = first_bad_byte(data)

    # Returns the position of byte index i. It must be on the current line.
    def pos_at(self, i):
        return (self.path, self.line, i - self.line_start + 1)

    # Stops lexing with an error at byte index i.
    def fail(self, i, message):
        raise CompileError(self.pos_at(i), message)

    # Stops with an error for the disallowed byte at index i.
    def fail_bad_byte(self, i):
        self.fail(i, f"byte {self.data[i]} is not allowed in Joy-0 source")

    # Returns all tokens of the file, ending with EOF or ERROR.
    def tokens(self):
        result = []
        try:
            while True:
                self.skip_space_and_comments()
                if self.i >= len(self.data):
                    result.append(Token("EOF", "", self.pos_at(self.i)))
                    return result
                result.append(self.next_token())
        except CompileError as error:
            result.append(Token("ERROR", "", error.pos, error))
            return result

    # Skips spaces, tabs, line ends and // comments.
    # A carriage return counts as a space outside a STRING (section 1).
    def skip_space_and_comments(self):
        data = self.data
        n = len(data)
        while self.i < n:
            if self.i == self.bad:
                self.fail_bad_byte(self.i)
            c = data[self.i]
            if c == LF:
                self.i += 1
                self.line += 1
                self.line_start = self.i
            elif c == 32 or c == 9 or c == CR:
                self.i += 1
            elif c == ord("/") and self.i + 1 < n and data[self.i + 1] == ord("/"):
                while self.i < n and data[self.i] != LF:
                    if self.i == self.bad:
                        self.fail_bad_byte(self.i)
                    self.i += 1
            else:
                return

    # Reads one token that starts at self.i.
    def next_token(self):
        start = self.i
        c = self.data[start]
        if c in NAME_START:
            return self.lex_name()
        if c in DIGITS:
            return self.lex_number()
        if c == ord('"'):
            return self.lex_string()
        if c == ord("#"):
            return self.lex_directive()
        return self.lex_punct()

    # Makes a token from the bytes start..self.i.
    def make(self, kind, start, value=None):
        text = self.data[start:self.i].decode("ascii")
        return Token(kind, text, self.pos_at(start), value)

    # Reads a NAME or a KEYWORD.
    def lex_name(self):
        start = self.i
        while self.i < len(self.data) and self.data[self.i] in NAME_CHARS:
            self.i += 1
        token = self.make("NAME", start)
        if token.text in KEYWORDS:
            token.kind = "KEYWORD"
        return token

    # Reads an INT: decimal digits, or 0x and hex digits.
    # A letter, digit or _ right after the number is an error (section 2).
    def lex_number(self):
        data = self.data
        n = len(data)
        start = self.i
        if data[start] == ord("0") and start + 1 < n and data[start + 1] == ord("x"):
            self.i = start + 2
            while self.i < n and data[self.i] in HEX_DIGITS:
                self.i += 1
            if self.i == start + 2:
                self.fail(start, "0x must be followed by hex digits")
            value = int(data[start + 2:self.i], 16)
        else:
            while self.i < n and data[self.i] in DIGITS:
                self.i += 1
            if self.i - start > 1 and data[start] == ord("0"):
                self.fail(start, "a decimal number may not start with 0")
            value = int(data[start:self.i])
        if self.i < n and data[self.i] in NAME_CHARS:
            self.fail(start, "a number must not be followed directly by a letter, digit or _")
        if value >= 1 << 64:
            self.fail(start, "the number does not fit in 64 bits")
        return self.make("INT", start, value)

    # Reads a STRING and decodes its escapes into bytes.
    def lex_string(self):
        data = self.data
        n = len(data)
        start = self.i
        j = start + 1
        value = bytearray()
        while True:
            if j < n and j == self.bad:
                self.fail_bad_byte(j)
            if j >= n or data[j] == LF or data[j] == CR:
                self.fail(start, "the string is not closed before the line end")
            c = data[j]
            if c == ord('"'):
                j += 1
                break
            if c == ord("\\"):
                j = self.lex_escape(j, value)
                continue
            value.append(c)
            j += 1
        self.i = j
        return self.make("STRING", start, bytes(value))

    # Decodes the escape that starts with the backslash at index j.
    # Appends its byte to value and returns the index after the escape.
    def lex_escape(self, j, value):
        data = self.data
        letter = data[j + 1] if j + 1 < len(data) else None
        if letter == ord("x"):
            digits = data[j + 2:j + 4]
            if len(digits) == 2 and digits[0] in HEX_DIGITS and digits[1] in HEX_DIGITS:
                value.append(int(digits, 16))
                return j + 4
            self.fail(j, "\\x must be followed by exactly two hex digits")
        if letter in ESCAPES:
            value.append(ESCAPES[letter])
            return j + 2
        self.fail(j, "unknown escape in string")

    # Reads a DIRECTIVE: # followed directly by foreign, library or char.
    def lex_directive(self):
        start = self.i
        self.i += 1
        while self.i < len(self.data) and self.data[self.i] in NAME_CHARS:
            self.i += 1
        word = self.data[start + 1:self.i].decode("ascii")
        if word not in DIRECTIVES:
            self.fail(start, "unknown directive; expected #foreign, #library or #char")
        return self.make("DIRECTIVE", start)

    # Reads a PUNCT token, taking the longest match.
    def lex_punct(self):
        start = self.i
        two = self.data[start:start + 2].decode("ascii", errors="replace")
        if two in TWO_CHAR_PUNCT:
            self.i += 2
            return self.make("PUNCT", start)
        one = chr(self.data[start])
        if one in ONE_CHAR_PUNCT:
            self.i += 1
            return self.make("PUNCT", start)
        self.fail(start, f"unexpected character '{one}'")


# ===========================================================================
# 2. Syntax tree and parser (section 3)
# ===========================================================================

# Base class of all syntax tree nodes. pos is the position of the main token.
class Node:
    def __init__(self, pos):
        self.pos = pos


# --- Type syntax ---

# A type written as a name: s64, u8, bool, or a struct name.
class TypeName(Node):
    def __init__(self, pos, name):
        super().__init__(pos)
        self.name = name


# A pointer type: *T.
class TypePointer(Node):
    def __init__(self, pos, target):
        super().__init__(pos)
        self.target = target


# A fixed array type: [N]T.
class TypeArray(Node):
    def __init__(self, pos, size, element):
        super().__init__(pos)
        self.size = size
        self.element = element


# --- Expressions ---
# The checker adds .ty (the type) to every expression node.

# An INT literal.
class IntLit(Node):
    def __init__(self, pos, value):
        super().__init__(pos)
        self.value = value


# A #char literal. value is the byte.
class CharLit(Node):
    def __init__(self, pos, value):
        super().__init__(pos)
        self.value = value


# A STRING literal. data is the decoded bytes, without the final 0 byte.
class StringLit(Node):
    def __init__(self, pos, data):
        super().__init__(pos)
        self.data = data
        self.address = 0


# true or false. value is 1 or 0.
class BoolLit(Node):
    def __init__(self, pos, value):
        super().__init__(pos)
        self.value = value


# The null pointer.
class NullLit(Node):
    pass


# A use of a name. The checker sets .kind to "local" or "global".
# A constant name is folded instead (Checker.check_constant).
class NameRef(Node):
    def __init__(self, pos, name):
        super().__init__(pos)
        self.name = name
        self.kind = None


# A prefix operator: - ~ ! or * (address of).
class Unary(Node):
    def __init__(self, pos, op, operand):
        super().__init__(pos)
        self.op = op
        self.operand = operand


# A binary operator. pos is the operator's position.
class Binary(Node):
    def __init__(self, pos, op, left, right):
        super().__init__(pos)
        self.op = op
        self.left = left
        self.right = right


# A call f(a, b).
class Call(Node):
    def __init__(self, pos, callee, args):
        super().__init__(pos)
        self.callee = callee
        self.args = args


# An index a[i].
class Index(Node):
    def __init__(self, pos, base, index):
        super().__init__(pos)
        self.base = base
        self.index = index


# A field access a.b.
class Field(Node):
    def __init__(self, pos, base, name):
        super().__init__(pos)
        self.base = base
        self.name = name


# A dereference p.*.
class Deref(Node):
    def __init__(self, pos, base):
        super().__init__(pos)
        self.base = base


# cast(T) x.
class Cast(Node):
    def __init__(self, pos, type_node, operand):
        super().__init__(pos)
        self.type_node = type_node
        self.operand = operand


# size_of(T).
class SizeOf(Node):
    def __init__(self, pos, type_node):
        super().__init__(pos)
        self.type_node = type_node


# --- Statements ---

# A local variable: "x: T;", "x: T = e;" or "x := e;".
class LocalVar(Node):
    def __init__(self, pos, name, type_node, init):
        super().__init__(pos)
        self.name = name
        self.type_node = type_node
        self.init = init


# An assignment target = value.
class Assign(Node):
    def __init__(self, pos, target, value):
        super().__init__(pos)
        self.target = target
        self.value = value


# An expression statement. It must be a call.
class ExprStmt(Node):
    def __init__(self, pos, expr):
        super().__init__(pos)
        self.expr = expr


# if cond { ... } else ... ; else_part is a Block, an If or None.
class If(Node):
    def __init__(self, pos, cond, then_block, else_part):
        super().__init__(pos)
        self.cond = cond
        self.then_block = then_block
        self.else_part = else_part


# while cond { ... }
class While(Node):
    def __init__(self, pos, cond, body):
        super().__init__(pos)
        self.cond = cond
        self.body = body


# break;
class Break(Node):
    pass


# continue;
class Continue(Node):
    pass


# return; or return value;
class Return(Node):
    def __init__(self, pos, value):
        super().__init__(pos)
        self.value = value


# { statements }. end_pos is the position of the closing brace.
class Block(Node):
    def __init__(self, pos, stmts, end_pos):
        super().__init__(pos)
        self.stmts = stmts
        self.end_pos = end_pos


# --- Top-level declarations ---

# A parameter "name: type" of a procedure.
class Param(Node):
    def __init__(self, pos, name, type_node):
        super().__init__(pos)
        self.name = name
        self.type_node = type_node


# A procedure. body is None for a #foreign procedure.
class ProcDecl(Node):
    def __init__(self, pos, name, params, return_type_node, body):
        super().__init__(pos)
        self.name = name
        self.params = params
        self.return_type_node = return_type_node
        self.body = body
        self.foreign_lib = None       # library name, for #foreign
        self.foreign_lib_pos = None
        self.foreign_name = None      # name in the DLL, for #foreign


# A struct member "name: type;".
class Member(Node):
    def __init__(self, pos, name, type_node):
        super().__init__(pos)
        self.name = name
        self.type_node = type_node


# name :: struct { members }
class StructDecl(Node):
    def __init__(self, pos, name, members):
        super().__init__(pos)
        self.name = name
        self.members = members


# name :: #library "file.dll";
class LibraryDecl(Node):
    def __init__(self, pos, name, path):
        super().__init__(pos)
        self.name = name
        self.path = path


# name :: const_expr;
class ConstDecl(Node):
    def __init__(self, pos, name, expr):
        super().__init__(pos)
        self.name = name
        self.expr = expr
        self.state = "new"     # "new", "busy" while computing, "done"
        self.value = 0


# A global variable "name: type [= init];" or "name := init;".
class GlobalDecl(Node):
    def __init__(self, pos, name, type_node, init):
        super().__init__(pos)
        self.name = name
        self.type_node = type_node
        self.init = init
        self.ty = None
        self.init_value = 0
        self.init_string = None
        self.address = 0


# Binding power of each binary operator (section 3). Higher binds tighter.
BINARY_LEVELS = {
    "||": 1,
    "&&": 2,
    "==": 3, "!=": 3, "<": 3, "<=": 3, ">": 3, ">=": 3,
    "|": 5, "^": 5,
    "&": 6,
    "<<": 7, ">>": 7,
    "+": 8, "-": 8,
    "*": 9, "/": 9, "%": 9,
}
COMPARISON_OPS = {"==", "!=", "<", "<=", ">", ">="}
LOGIC_OPS = {"&&", "||"}
SHIFT_OPS = {"<<", ">>"}
ARITHMETIC_OPS = {"+", "-", "*", "/", "%", "&", "|", "^"}
PREFIX_OPS = {"-", "~", "!", "*"}


# Returns True if tok is the PUNCT text.
def is_punct(tok, text):
    return tok.kind == "PUNCT" and tok.text == text


# Returns True if tok is the KEYWORD text.
def is_keyword(tok, text):
    return tok.kind == "KEYWORD" and tok.text == text


# Describes a token for an error message.
def describe(tok):
    if tok.kind == "EOF":
        return "end of file"
    return f"'{tok.text}'"


# Builds the syntax tree of one file from its tokens.
class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    # Returns the token k places ahead without using it.
    # Reaching an ERROR token raises its lexical error.
    def peek(self, k=0):
        index = min(self.i + k, len(self.tokens) - 1)
        tok = self.tokens[index]
        if tok.kind == "ERROR":
            raise tok.value
        return tok

    # Uses the next token and returns it.
    def next(self):
        tok = self.peek()
        if tok.kind != "EOF":
            self.i += 1
        return tok

    # Uses the next token if it is the PUNCT text, else reports an error.
    def expect_punct(self, text):
        tok = self.peek()
        if not is_punct(tok, text):
            raise CompileError(tok.pos, f"expected '{text}', found {describe(tok)}")
        return self.next()

    # Uses the next token if it has the given kind, else reports an error.
    def expect_kind(self, kind, what):
        tok = self.peek()
        if tok.kind != kind:
            raise CompileError(tok.pos, f"expected {what}, found {describe(tok)}")
        return self.next()

    # file = { top_level } ;
    def parse_file(self):
        decls = []
        while self.peek().kind != "EOF":
            decls.append(self.parse_top_level())
        return decls

    # top_level = NAME "::" top_value | NAME ":" type ["=" const_init] ";" | NAME ":=" const_init ";"
    def parse_top_level(self):
        name_tok = self.expect_kind("NAME", "a declaration")
        tok = self.peek()
        if is_punct(tok, "::"):
            self.next()
            return self.parse_top_value(name_tok)
        if is_punct(tok, ":"):
            self.next()
            type_node = self.parse_type()
            init = None
            if is_punct(self.peek(), "="):
                self.next()
                init = self.parse_expression()
            self.expect_punct(";")
            return GlobalDecl(name_tok.pos, name_tok.text, type_node, init)
        if is_punct(tok, ":="):
            self.next()
            init = self.parse_expression()
            self.expect_punct(";")
            return GlobalDecl(name_tok.pos, name_tok.text, None, init)
        raise CompileError(tok.pos, f"expected '::', ':' or ':=', found {describe(tok)}")

    # top_value = procedure | struct | #library | const_expr ";"
    def parse_top_value(self, name_tok):
        tok = self.peek()
        if is_punct(tok, "(") and self.starts_procedure():
            return self.parse_procedure(name_tok)
        if is_keyword(tok, "struct"):
            return self.parse_struct(name_tok)
        if tok.kind == "DIRECTIVE" and tok.text == "#library":
            self.next()
            path = self.expect_kind("STRING", "a library file name")
            self.expect_punct(";")
            return LibraryDecl(name_tok.pos, name_tok.text, path.value)
        expr = self.parse_expression()
        self.expect_punct(";")
        return ConstDecl(name_tok.pos, name_tok.text, expr)

    # Returns True if the "(" ahead starts a parameter list, not a
    # parenthesized constant: "()" or "(NAME :".
    def starts_procedure(self):
        if is_punct(self.peek(1), ")"):
            return True
        return self.peek(1).kind == "NAME" and is_punct(self.peek(2), ":")

    # procedure = "(" [param {"," param}] ")" ["->" type] (block | "#foreign" NAME [STRING] ";")
    def parse_procedure(self, name_tok):
        self.expect_punct("(")
        params = []
        if not is_punct(self.peek(), ")"):
            while True:
                param_tok = self.expect_kind("NAME", "a parameter name")
                self.expect_punct(":")
                params.append(Param(param_tok.pos, param_tok.text, self.parse_type()))
                if not is_punct(self.peek(), ","):
                    break
                self.next()
        self.expect_punct(")")
        return_type_node = None
        if is_punct(self.peek(), "->"):
            self.next()
            return_type_node = self.parse_type()
        tok = self.peek()
        if tok.kind == "DIRECTIVE" and tok.text == "#foreign":
            self.next()
            proc = ProcDecl(name_tok.pos, name_tok.text, params, return_type_node, None)
            lib_tok = self.expect_kind("NAME", "a library name after #foreign")
            proc.foreign_lib = lib_tok.text
            proc.foreign_lib_pos = lib_tok.pos
            proc.foreign_name = name_tok.text
            if self.peek().kind == "STRING":
                proc.foreign_name = self.next().value.decode("ascii")
            self.expect_punct(";")
            return proc
        body = self.parse_block()
        return ProcDecl(name_tok.pos, name_tok.text, params, return_type_node, body)

    # "struct" "{" { NAME ":" type ";" } "}"
    def parse_struct(self, name_tok):
        self.next()
        self.expect_punct("{")
        members = []
        while not is_punct(self.peek(), "}"):
            member_tok = self.expect_kind("NAME", "a member name or '}'")
            self.expect_punct(":")
            type_node = self.parse_type()
            self.expect_punct(";")
            members.append(Member(member_tok.pos, member_tok.text, type_node))
        self.next()
        return StructDecl(name_tok.pos, name_tok.text, members)

    # type = NAME | "*" type | "[" const_expr "]" type
    def parse_type(self):
        tok = self.peek()
        if is_punct(tok, "*"):
            self.next()
            return TypePointer(tok.pos, self.parse_type())
        if is_punct(tok, "["):
            self.next()
            size = self.parse_expression()
            self.expect_punct("]")
            return TypeArray(tok.pos, size, self.parse_type())
        if tok.kind == "NAME":
            self.next()
            return TypeName(tok.pos, tok.text)
        raise CompileError(tok.pos, f"expected a type, found {describe(tok)}")

    # block = "{" { statement } "}"
    def parse_block(self):
        open_tok = self.expect_punct("{")
        stmts = []
        while not is_punct(self.peek(), "}"):
            if self.peek().kind == "EOF":
                raise CompileError(self.peek().pos, "expected '}', found end of file")
            stmts.append(self.parse_statement())
        close_tok = self.next()
        return Block(open_tok.pos, stmts, close_tok.pos)

    # Parses one statement (section 3, "statement").
    def parse_statement(self):
        tok = self.peek()
        if tok.kind == "NAME" and is_punct(self.peek(1), ":"):
            self.next()
            self.next()
            type_node = self.parse_type()
            init = None
            if is_punct(self.peek(), "="):
                self.next()
                init = self.parse_expression()
            self.expect_punct(";")
            return LocalVar(tok.pos, tok.text, type_node, init)
        if tok.kind == "NAME" and is_punct(self.peek(1), ":="):
            self.next()
            self.next()
            init = self.parse_expression()
            self.expect_punct(";")
            return LocalVar(tok.pos, tok.text, None, init)
        if is_keyword(tok, "if"):
            return self.parse_if()
        if is_keyword(tok, "while"):
            self.next()
            cond = self.parse_expression()
            return While(tok.pos, cond, self.parse_block())
        if is_keyword(tok, "break"):
            self.next()
            self.expect_punct(";")
            return Break(tok.pos)
        if is_keyword(tok, "continue"):
            self.next()
            self.expect_punct(";")
            return Continue(tok.pos)
        if is_keyword(tok, "return"):
            self.next()
            value = None
            if not is_punct(self.peek(), ";"):
                value = self.parse_expression()
            self.expect_punct(";")
            return Return(tok.pos, value)
        if is_punct(tok, "{"):
            return self.parse_block()
        expr = self.parse_expression()
        if is_punct(self.peek(), "="):
            eq_tok = self.next()
            value = self.parse_expression()
            self.expect_punct(";")
            return Assign(eq_tok.pos, expr, value)
        self.expect_punct(";")
        return ExprStmt(tok.pos, expr)

    # if_stmt = "if" expr block [ "else" ( block | if_stmt ) ]
    def parse_if(self):
        if_tok = self.next()
        cond = self.parse_expression()
        then_block = self.parse_block()
        else_part = None
        if is_keyword(self.peek(), "else"):
            self.next()
            if is_keyword(self.peek(), "if"):
                else_part = self.parse_if()
            else:
                else_part = self.parse_block()
        return If(if_tok.pos, cond, then_block, else_part)

    # Pratt parser for binary operators. Parses operators of level min_level
    # and higher. All binary operators group to the left.
    def parse_expression(self, min_level=1):
        left = self.parse_unary()
        left_is_comparison = False
        while True:
            tok = self.peek()
            level = BINARY_LEVELS.get(tok.text) if tok.kind == "PUNCT" else None
            if level is None or level < min_level:
                return left
            if tok.text in COMPARISON_OPS and left_is_comparison:
                raise CompileError(tok.pos, "comparisons do not chain; use && or parentheses")
            self.next()
            right = self.parse_expression(level + 1)
            left = Binary(tok.pos, tok.text, left, right)
            left_is_comparison = tok.text in COMPARISON_OPS

    # Parses prefix operators (level 10), cast, and then a postfix expression.
    def parse_unary(self):
        tok = self.peek()
        if tok.kind == "PUNCT" and tok.text in PREFIX_OPS:
            self.next()
            return Unary(tok.pos, tok.text, self.parse_unary())
        if is_keyword(tok, "cast"):
            self.next()
            self.expect_punct("(")
            type_node = self.parse_type()
            self.expect_punct(")")
            return Cast(tok.pos, type_node, self.parse_unary())
        return self.parse_postfix(self.parse_primary())

    # Parses postfix operators (level 11): call, index, field, dereference.
    def parse_postfix(self, expr):
        while True:
            tok = self.peek()
            if is_punct(tok, "("):
                self.next()
                args = []
                if not is_punct(self.peek(), ")"):
                    while True:
                        args.append(self.parse_expression())
                        if not is_punct(self.peek(), ","):
                            break
                        self.next()
                self.expect_punct(")")
                expr = Call(expr.pos, expr, args)
            elif is_punct(tok, "["):
                self.next()
                index = self.parse_expression()
                self.expect_punct("]")
                expr = Index(tok.pos, expr, index)
            elif is_punct(tok, "."):
                self.next()
                name_tok = self.expect_kind("NAME", "a field name after '.'")
                expr = Field(name_tok.pos, expr, name_tok.text)
            elif is_punct(tok, ".*"):
                self.next()
                expr = Deref(tok.pos, expr)
            else:
                return expr

    # Parses a primary expression (section 3, "Primary expressions").
    def parse_primary(self):
        tok = self.peek()
        if tok.kind == "NAME":
            self.next()
            return NameRef(tok.pos, tok.text)
        if tok.kind == "INT":
            self.next()
            return IntLit(tok.pos, tok.value)
        if tok.kind == "STRING":
            self.next()
            return StringLit(tok.pos, tok.value)
        if tok.kind == "DIRECTIVE" and tok.text == "#char":
            self.next()
            text_tok = self.expect_kind("STRING", "a string after #char")
            if len(text_tok.value) != 1:
                raise CompileError(text_tok.pos, "#char needs exactly one character or one escape")
            return CharLit(tok.pos, text_tok.value[0])
        if is_keyword(tok, "true") or is_keyword(tok, "false"):
            self.next()
            return BoolLit(tok.pos, 1 if tok.text == "true" else 0)
        if is_keyword(tok, "null"):
            self.next()
            return NullLit(tok.pos)
        if is_keyword(tok, "size_of"):
            self.next()
            self.expect_punct("(")
            type_node = self.parse_type()
            self.expect_punct(")")
            return SizeOf(tok.pos, type_node)
        if is_punct(tok, "("):
            self.next()
            expr = self.parse_expression()
            self.expect_punct(")")
            return expr
        raise CompileError(tok.pos, f"expected an expression, found {describe(tok)}")


# ===========================================================================
# 3. Types and checker (sections 4 to 7)
# ===========================================================================

MASK64 = (1 << 64) - 1
MAX_FRAME = 4096    # bytes of locals in one procedure (section 6)
MAX_TYPE = 0x7FFFFFFF   # bytes of one type, and elements of one array (section 5)
TOO_BIG = "the type is too big: more than 2147483647 bytes"


# An integer type: s64, s32, u32 or u8.
class IntType:
    def __init__(self, name, size, signed, codec_letter):
        self.name = name
        self.size = size
        self.align = size
        self.signed = signed
        self.bits = size * 8
        self.mask = (1 << self.bits) - 1
        self.min = -(1 << (self.bits - 1)) if signed else 0
        self.max = (1 << (self.bits - 1)) - 1 if signed else self.mask
        self.codec = struct.Struct("<" + codec_letter)

    # Wraps any Python integer into this type's range (two's complement).
    def wrap(self, value):
        value &= self.mask
        if self.signed and value > self.max:
            value -= 1 << self.bits
        return value

    def __str__(self):
        return self.name


# The bool type. Its values are 0 and 1.
class BoolType:
    name = "bool"
    size = 1
    align = 1
    codec = struct.Struct("<B")

    # Turns any value into 0 or 1.
    def wrap(self, value):
        return 1 if value else 0

    def __str__(self):
        return "bool"


# A pointer type *T. Its value is an address from 0 to 2^64-1.
class PointerType:
    size = 8
    align = 8
    codec = struct.Struct("<Q")

    def __init__(self, target):
        self.target = target

    # Wraps a value into the 64-bit address range.
    def wrap(self, value):
        return value & MASK64

    def __eq__(self, other):
        return isinstance(other, PointerType) and self.target == other.target

    def __hash__(self):
        return hash(("pointer", self.target))

    def __str__(self):
        return "*" + str(self.target)


# A fixed array type [N]T. size and align are known when it is made.
class ArrayType:
    def __init__(self, element, count, size, align):
        self.element = element
        self.count = count
        self.size = size
        self.align = align

    def __eq__(self, other):
        return (isinstance(other, ArrayType) and self.element == other.element
                and self.count == other.count)

    def __hash__(self):
        return hash(("array", self.element, self.count))

    def __str__(self):
        return f"[{self.count}]{self.element}"


# A struct type. Its layout (fields, size, align) is computed on first use.
# fields maps a member name to (type, offset).
class StructType:
    def __init__(self, name, decl):
        self.name = name
        self.decl = decl
        self.state = "new"     # "new", "busy" while laying out, "done"
        self.fields = {}
        self.size = 0
        self.align = 1

    def __str__(self):
        return self.name


S64 = IntType("s64", 8, True, "q")
S32 = IntType("s32", 4, True, "i")
U32 = IntType("u32", 4, False, "I")
U8 = IntType("u8", 1, False, "B")
BOOL = BoolType()
PTR_U8 = PointerType(U8)
BUILTIN_TYPES = {"s64": S64, "s32": S32, "u32": U32, "u8": U8, "bool": BOOL}


# Reports an error if a declaration uses a reserved type name (section 5).
def check_not_reserved(name, pos):
    if name in BUILTIN_TYPES:
        raise CompileError(pos, f"'{name}' is a reserved type name")


# Returns True for types that can be assigned, passed and returned:
# integers, bool and pointers (section 5).
def is_value_type(t):
    return isinstance(t, (IntType, BoolType, PointerType))


# Rounds n up to a multiple of align.
def round_up(n, align):
    return (n + align - 1) // align * align


# Divides and rounds toward zero (section 5). Python's // rounds down instead.
def divide_toward_zero(a, b):
    quotient = abs(a) // abs(b)
    return -quotient if (a < 0) != (b < 0) else quotient


# Returns the remainder with the sign of the left operand (section 5).
def remainder_toward_zero(a, b):
    return a - b * divide_toward_zero(a, b)


# Checks names and types of the whole program, and computes the layout of
# structs, frames and globals. Adds results to the syntax tree nodes.
class Checker:
    def __init__(self, decls, first_pos):
        self.decls = decls
        self.first_pos = first_pos     # where to report a missing main
        self.top = {}                  # top-level name -> declaration node
        self.strings = []              # every StringLit node, in check order
        # State for the procedure being checked.
        self.procedure = None
        self.scopes = []               # list of dicts: name -> LocalVar or Param
        self.loop_depth = 0
        self.locals_base = 0
        self.locals_end = 0
        self.expr_checkers = {
            StringLit: self.check_string_lit,
            BoolLit: self.check_bool_lit,
            NullLit: self.check_null_lit,
            NameRef: self.check_name_ref,
            Unary: self.check_unary,
            Binary: self.check_binary,
            Call: self.check_call,
            Index: self.check_index,
            Field: self.check_field,
            Deref: self.check_deref,
            Cast: self.check_cast,
        }

    # Checks the whole program. Raises CompileError at the first error.
    def check_program(self):
        self.collect_names()
        for decl in self.decls:
            self.check_declaration(decl)
        for decl in self.decls:
            if isinstance(decl, ProcDecl) and decl.body is not None:
                self.check_procedure_body(decl)
        self.check_main()

    # --- Top level ---

    # Puts every top-level name in self.top. Names may be used before they
    # are declared (section 4), so this runs before anything else.
    def collect_names(self):
        for decl in self.decls:
            check_not_reserved(decl.name, decl.pos)
            if decl.name in self.top:
                earlier = format_pos(self.top[decl.name].pos)
                raise CompileError(decl.pos, f"'{decl.name}' is already declared at {earlier}")
            if isinstance(decl, StructDecl):
                decl.struct_type = StructType(decl.name, decl)
            self.top[decl.name] = decl

    # Checks one top-level declaration, but not a procedure body.
    def check_declaration(self, decl):
        if isinstance(decl, StructDecl):
            self.complete_struct(decl.struct_type, decl.pos)
        elif isinstance(decl, ConstDecl):
            self.const_value(decl, decl.pos)
        elif isinstance(decl, GlobalDecl):
            self.check_global(decl)
        elif isinstance(decl, ProcDecl):
            self.check_signature(decl)

    # Checks that main exists and is "main :: () -> s64" (section 4).
    # A missing main is reported at line 1, column 1 of the first file (section 8).
    def check_main(self):
        decl = self.top.get("main")
        if decl is None:
            raise CompileError(self.first_pos, "the program has no 'main :: () -> s64'")
        if (not isinstance(decl, ProcDecl) or decl.body is None or decl.params
                or decl.return_type is not S64):
            raise CompileError(decl.pos, "main must be declared as 'main :: () -> s64'")

    # Computes the layout of a struct: C layout (section 5).
    # use_pos is where the struct is needed, for the error on a cycle.
    def complete_struct(self, st, use_pos):
        if st.state == "done":
            return
        if st.state == "busy":
            raise CompileError(use_pos, f"struct '{st.name}' contains itself")
        st.state = "busy"
        offset = 0
        align = 1
        if not st.decl.members:
            raise CompileError(st.decl.pos, f"struct '{st.name}' needs at least one member")
        for member in st.decl.members:
            check_not_reserved(member.name, member.pos)
            if member.name in st.fields:
                raise CompileError(member.pos, f"struct '{st.name}' already has a member '{member.name}'")
            t = self.resolve_type(member.type_node)
            member_align = self.align_of(t, member.pos)
            member_size = self.size_of(t, member.pos)
            offset = round_up(offset, member_align)
            st.fields[member.name] = (t, offset)
            offset += member_size
            if offset > MAX_TYPE:
                raise CompileError(member.pos, TOO_BIG)
            align = max(align, member_align)
        st.size = round_up(offset, align)
        if st.size > MAX_TYPE:
            raise CompileError(st.decl.pos, TOO_BIG)
        st.align = align
        st.state = "done"

    # Returns the size of type t in bytes. Lays out a struct if needed.
    def size_of(self, t, pos):
        if isinstance(t, StructType):
            self.complete_struct(t, pos)
        return t.size

    # Returns the alignment of type t in bytes.
    def align_of(self, t, pos):
        if isinstance(t, StructType):
            self.complete_struct(t, pos)
        return t.align

    # Turns type syntax into a type.
    def resolve_type(self, node):
        if isinstance(node, TypeName):
            builtin = BUILTIN_TYPES.get(node.name)
            if builtin is not None:
                return builtin
            decl = self.top.get(node.name)
            if decl is None:
                raise CompileError(node.pos, f"unknown type '{node.name}'")
            if not isinstance(decl, StructDecl):
                raise CompileError(node.pos, f"'{node.name}' is not a type")
            return decl.struct_type
        if isinstance(node, TypePointer):
            return PointerType(self.resolve_type(node.target))
        count = self.fold_constant(node.size)
        if count <= 0 or count > MAX_TYPE:
            raise CompileError(node.size.pos, "an array size must be a positive constant")
        element = self.resolve_type(node.element)
        size = count * self.size_of(element, node.pos)
        if size > MAX_TYPE:
            raise CompileError(node.pos, TOO_BIG)
        return ArrayType(element, count, size, self.align_of(element, node.pos))

    # Returns the value of an integer constant declaration, computing it once.
    def const_value(self, decl, use_pos):
        if decl.state == "done":
            return decl.value
        if decl.state == "busy":
            raise CompileError(use_pos, f"constant '{decl.name}' depends on itself")
        decl.state = "busy"
        decl.value = self.fold_constant(decl.expr)
        decl.state = "done"
        return decl.value

    # Returns True if e is an integer constant (section 5, "Constants"):
    # INT, #char, a constant name, size_of, or the const_expr operators
    # (levels 5 to 9, unary - and ~) applied to constants only.
    def is_constant(self, e):
        cls = e.__class__
        if cls is IntLit or cls is CharLit or cls is SizeOf:
            return True
        if cls is NameRef:
            return isinstance(self.lookup(e.name), ConstDecl)
        if cls is Unary:
            return e.op in ("-", "~") and self.is_constant(e.operand)
        if cls is Binary:
            return ((e.op in ARITHMETIC_OPS or e.op in SHIFT_OPS)
                    and self.is_constant(e.left) and self.is_constant(e.right))
        return False

    # Computes a constant with exact integers, with no wrapping (section 5,
    # "Constants"). / truncates toward zero, % has the sign of the left
    # operand, >> is arithmetic. A result outside -2^63 to 2^64-1 is an error.
    def fold_constant(self, e):
        if isinstance(e, (IntLit, CharLit)):
            return e.value
        if isinstance(e, NameRef):
            decl = self.lookup(e.name)
            if not isinstance(decl, ConstDecl):
                raise CompileError(e.pos, f"'{e.name}' is not an integer constant")
            return self.const_value(decl, e.pos)
        if isinstance(e, SizeOf):
            return self.size_of(self.resolve_type(e.type_node), e.pos)
        if isinstance(e, Unary) and e.op in ("-", "~"):
            value = self.fold_constant(e.operand)
            return self.check_constant_range(-value if e.op == "-" else ~value, e.pos)
        if isinstance(e, Binary) and (e.op in ARITHMETIC_OPS or e.op in SHIFT_OPS):
            a = self.fold_constant(e.left)
            b = self.fold_constant(e.right)
            return self.check_constant_range(self.fold_binary(e, a, b), e.pos)
        raise CompileError(e.pos, "not a constant expression")

    # Applies a binary operator to two exact constant values.
    def fold_binary(self, e, a, b):
        op = e.op
        if op in ("/", "%"):
            if b == 0:
                raise CompileError(e.pos, "division by zero in a constant")
            return divide_toward_zero(a, b) if op == "/" else remainder_toward_zero(a, b)
        if op in SHIFT_OPS:
            if b < 0:
                raise CompileError(e.pos, "negative shift count in a constant")
            if op == ">>":
                return a >> b
            if a != 0 and b >= 128:     # the result is out of range anyway
                raise CompileError(e.pos, "the constant is outside -2^63 to 2^64-1")
            return a << b
        return {
            "+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b,
            "&": lambda: a & b, "|": lambda: a | b, "^": lambda: a ^ b,
        }[op]()

    # Returns value, or reports an error if it is outside -2^63 to 2^64-1.
    def check_constant_range(self, value, pos):
        if not -(1 << 63) <= value <= MASK64:
            raise CompileError(pos, "the constant is outside -2^63 to 2^64-1")
        return value

    # Reports an error if value does not fit in integer type t (section 5).
    def check_fit(self, value, t, pos):
        if not t.min <= value <= t.max:
            raise CompileError(pos, f"{value} does not fit in {t}")

    # Checks a global variable and its const_init (section 7).
    def check_global(self, decl):
        t = self.resolve_type(decl.type_node) if decl.type_node is not None else None
        init = decl.init
        if init is None:
            self.size_of(t, decl.pos)
            decl.ty = t
            return
        if t is not None and not is_value_type(t):
            raise CompileError(init.pos, "a struct or array global cannot have an initial value")
        if isinstance(init, StringLit):
            # A STRING may only appear where *u8 is expected (section 5).
            # "g := "text";" has no expected type, so it is an error.
            if t != PTR_U8:
                raise CompileError(init.pos, "a string can only initialize a global declared as *u8")
            self.strings.append(init)
            decl.init_string = init
        elif isinstance(init, NullLit):
            if not isinstance(t, PointerType):
                raise CompileError(init.pos, "null needs a global declared with a pointer type")
        elif isinstance(init, BoolLit):
            if t is None:
                t = BOOL
            if t is not BOOL:
                raise CompileError(init.pos, f"expected {t}, got bool")
            decl.init_value = init.value
        else:
            value = self.fold_constant(init)
            if t is None:
                t = S64
            if not isinstance(t, IntType):
                raise CompileError(init.pos, f"expected {t}, got an integer constant")
            self.check_fit(value, t, init.pos)
            decl.init_value = t.wrap(value)
        decl.ty = t

    # Checks a procedure's parameter and return types (section 5 and 6).
    def check_signature(self, decl):
        names = set()
        decl.param_types = []
        for param in decl.params:
            check_not_reserved(param.name, param.pos)
            if param.name in names:
                raise CompileError(param.pos, f"two parameters are named '{param.name}'")
            names.add(param.name)
            t = self.resolve_type(param.type_node)
            if not is_value_type(t):
                raise CompileError(param.type_node.pos, "a parameter must be an integer, bool or pointer")
            param.ty = t
            decl.param_types.append(t)
        decl.return_type = None
        if decl.return_type_node is not None:
            t = self.resolve_type(decl.return_type_node)
            if not is_value_type(t):
                raise CompileError(decl.return_type_node.pos, "a return type must be an integer, bool or pointer")
            decl.return_type = t
        if decl.body is None:
            lib = self.top.get(decl.foreign_lib)
            if not isinstance(lib, LibraryDecl):
                raise CompileError(decl.foreign_lib_pos, f"'{decl.foreign_lib}' is not a #library")

    # --- Procedure bodies ---

    # Checks a procedure body and computes its frame layout.
    # Frame: parameters first, then locals in C layout. Only locals count
    # toward the 4096-byte limit (section 6 says "the locals").
    def check_procedure_body(self, decl):
        self.procedure = decl
        self.scopes = [{}]
        self.loop_depth = 0
        offset = 0
        for param in decl.params:
            # The no-shadowing rule applies to parameters of procedures with
            # a body. Parameter names of #foreign procedures are never visible.
            if param.name in self.top:
                raise CompileError(param.pos, f"'{param.name}' is already declared; Joy-0 has no shadowing")
            offset = round_up(offset, param.ty.align)
            param.offset = offset
            offset += param.ty.size
            self.scopes[0][param.name] = param
        self.locals_base = round_up(offset, 16)
        self.locals_end = 0
        self.check_block(decl.body)
        if decl.return_type is not None:
            stmts = decl.body.stmts
            if not stmts or not isinstance(stmts[-1], Return):
                raise CompileError(decl.body.end_pos,
                                   f"'{decl.name}' must end with a return statement")
        decl.frame_size = self.locals_base + round_up(self.locals_end, 16)

    # Finds a name: locals and parameters first, then top-level names.
    def lookup(self, name):
        for scope in reversed(self.scopes):
            found = scope.get(name)
            if found is not None:
                return found
        return self.top.get(name)

    # Adds a local variable to the current scope and gives it a frame offset.
    def declare_local(self, stmt, t):
        check_not_reserved(stmt.name, stmt.pos)
        if self.lookup(stmt.name) is not None:
            raise CompileError(stmt.pos, f"'{stmt.name}' is already declared; Joy-0 has no shadowing")
        size = self.size_of(t, stmt.pos)
        start = round_up(self.locals_end, self.align_of(t, stmt.pos))
        if start + size > MAX_FRAME:
            raise CompileError(stmt.pos, f"the locals of '{self.procedure.name}' use more than {MAX_FRAME} bytes")
        self.locals_end = start + size
        stmt.ty = t
        stmt.size = size
        stmt.offset = self.locals_base + start
        self.scopes[-1][stmt.name] = stmt

    # Checks a block in a new scope.
    def check_block(self, block):
        self.scopes.append({})
        for stmt in block.stmts:
            self.check_statement(stmt)
        self.scopes.pop()

    # Checks one statement.
    def check_statement(self, s):
        if isinstance(s, LocalVar):
            self.check_local_var(s)
        elif isinstance(s, Assign):
            self.check_assign(s)
        elif isinstance(s, ExprStmt):
            if not isinstance(s.expr, Call):
                raise CompileError(s.pos, "an expression statement must be a call")
            s.expr.ty = self.check_call(s.expr, None)
        elif isinstance(s, If):
            self.expect(s.cond, BOOL)
            self.check_block(s.then_block)
            if isinstance(s.else_part, Block):
                self.check_block(s.else_part)
            elif s.else_part is not None:
                self.check_statement(s.else_part)
        elif isinstance(s, While):
            self.expect(s.cond, BOOL)
            self.loop_depth += 1
            self.check_block(s.body)
            self.loop_depth -= 1
        elif isinstance(s, (Break, Continue)):
            if self.loop_depth == 0:
                word = "break" if isinstance(s, Break) else "continue"
                raise CompileError(s.pos, f"'{word}' is not inside a while loop")
        elif isinstance(s, Return):
            self.check_return(s)
        elif isinstance(s, Block):
            self.check_block(s)

    # Checks a local variable declaration. The initial value is checked
    # before the name becomes visible.
    def check_local_var(self, s):
        if s.type_node is not None:
            t = self.resolve_type(s.type_node)
            if s.init is not None:
                if not is_value_type(t):
                    raise CompileError(s.init.pos, "a struct or array variable cannot have an initial value in Joy-0")
                self.expect(s.init, t)
        else:
            t = self.check_expr(s.init, None)
            if not is_value_type(t):
                raise CompileError(s.init.pos, "a whole struct or array cannot be copied in Joy-0")
        self.declare_local(s, t)

    # Checks an assignment (section 5, "Assignment").
    def check_assign(self, s):
        target = s.target
        if not isinstance(target, (NameRef, Field, Index, Deref)):
            raise CompileError(target.pos, "the left side of '=' must be a variable, field, array element or dereference")
        if self.is_constant(target):
            raise CompileError(target.pos, f"'{target.name}' is a constant; it cannot be assigned")
        t = self.check_expr(target, None)
        if not is_value_type(t):
            raise CompileError(s.pos, "a whole struct or array cannot be assigned in Joy-0")
        self.expect(s.value, t)

    # Checks a return statement against the procedure's return type.
    def check_return(self, s):
        return_type = self.procedure.return_type
        if return_type is None:
            if s.value is not None:
                raise CompileError(s.pos, f"'{self.procedure.name}' has no return type, so return takes no value")
        else:
            if s.value is None:
                raise CompileError(s.pos, f"return needs a value of type {return_type}")
            self.expect(s.value, return_type)

    # --- Expressions ---

    # Checks expression e. expected is the type the context wants, or None.
    # Returns the type of e and stores it in e.ty.
    def check_expr(self, e, expected):
        if self.is_constant(e):
            t = self.check_constant(e, expected)
        else:
            t = self.expr_checkers[e.__class__](e, expected)
        if t is None:
            raise CompileError(e.pos, f"'{e.callee.name}' returns no value")
        e.ty = t
        return t

    # Checks e against type t and reports an error if the types differ.
    def expect(self, e, t):
        got = self.check_expr(e, t)
        if got != t:
            raise CompileError(e.pos, f"expected {t}, got {got}")

    # A constant takes the expected integer type, or s64 when no integer
    # type is expected (bidirectional typing, section 5). It is folded to
    # one value, which must fit that type. The interpreter then uses
    # e.const_value and never looks inside e.
    def check_constant(self, e, expected):
        value = self.fold_constant(e)
        t = expected if isinstance(expected, IntType) else S64
        self.check_fit(value, t, e.pos)
        e.folded = True
        e.const_value = value
        return t

    # Returns True if e takes its type from the other side of a binary
    # operator: a constant or null.
    def takes_type_from_context(self, e):
        return isinstance(e, NullLit) or self.is_constant(e)

    # STRING: allowed only where *u8 is expected (section 5).
    def check_string_lit(self, e, expected):
        if expected != PTR_U8:
            raise CompileError(e.pos, "a string can only be used where *u8 is expected")
        self.strings.append(e)
        return PTR_U8

    # true or false.
    def check_bool_lit(self, e, expected):
        return BOOL

    # null takes the expected pointer type.
    def check_null_lit(self, e, expected):
        if not isinstance(expected, PointerType):
            raise CompileError(e.pos, "null needs a pointer type from the context")
        return expected

    # A name used as a value: a local, parameter, global or constant.
    def check_name_ref(self, e, expected):
        decl = self.lookup(e.name)
        if decl is None:
            raise CompileError(e.pos, f"unknown name '{e.name}'")
        if isinstance(decl, (LocalVar, Param)):
            e.kind = "local"
            e.offset = decl.offset
            return decl.ty
        if isinstance(decl, GlobalDecl):
            e.kind = "global"
            e.decl = decl
            return decl.ty
        if isinstance(decl, ProcDecl):
            raise CompileError(e.pos, f"procedure '{e.name}' can only be called")
        if isinstance(decl, StructDecl):
            raise CompileError(e.pos, f"'{e.name}' is a type, not a value")
        raise CompileError(e.pos, f"'{e.name}' is a library, not a value")

    # Prefix operators: - ~ on integers, ! on bool, * (address of).
    def check_unary(self, e, expected):
        if e.op in ("-", "~"):
            t = self.check_expr(e.operand, expected)
            if not isinstance(t, IntType):
                raise CompileError(e.pos, f"'{e.op}' needs an integer, got {t}")
            return t
        if e.op == "!":
            self.expect(e.operand, BOOL)
            return BOOL
        operand = e.operand
        if not isinstance(operand, (NameRef, Field, Index, Deref)):
            raise CompileError(e.pos, "'*' can only take the address of a variable, field, element or dereference")
        if self.is_constant(operand):
            raise CompileError(e.pos, f"'{operand.name}' is a constant; it has no address")
        return PointerType(self.check_expr(operand, None))

    # Binary operators (section 3 table).
    def check_binary(self, e, expected):
        op = e.op
        if op in LOGIC_OPS:
            self.expect(e.left, BOOL)
            self.expect(e.right, BOOL)
            return BOOL
        if op in COMPARISON_OPS:
            t = self.check_pair(e.left, e.right, None)
            if isinstance(t, IntType):
                return BOOL
            if op in ("==", "!=") and (t is BOOL or isinstance(t, PointerType)):
                return BOOL
            raise CompileError(e.pos, f"'{op}' cannot compare {t}")
        if op in SHIFT_OPS:
            # The two sides of a shift may have different types, so a
            # constant side does not take the other side's type. A constant
            # left side takes the expected type, like any constant.
            left = self.check_expr(e.left, expected)
            right = self.check_expr(e.right, None)
            if not isinstance(left, IntType) or not isinstance(right, IntType):
                raise CompileError(e.pos, f"'{op}' needs integers")
            return left
        t = self.check_pair(e.left, e.right, expected)
        if not isinstance(t, IntType):
            raise CompileError(e.pos, f"'{op}' needs integers, got {t}")
        return t

    # Checks two operands that must have the same type and returns it.
    # A constant or null side takes its type from the other side. If both
    # are constants or null they take the expected integer type, else s64.
    def check_pair(self, left, right, expected):
        left_flexible = self.takes_type_from_context(left)
        if left_flexible and not self.takes_type_from_context(right):
            t = self.check_expr(right, None)
            self.expect(left, t)
        elif not left_flexible:
            t = self.check_expr(left, None)
            self.expect(right, t)
        else:
            t = expected if isinstance(expected, IntType) else S64
            self.expect(left, t)
            self.expect(right, t)
        return t

    # A call. Returns the return type, or None for a procedure without one.
    def check_call(self, e, expected):
        callee = e.callee
        if not isinstance(callee, NameRef):
            raise CompileError(e.pos, "only a procedure name can be called")
        decl = self.lookup(callee.name)
        if decl is None:
            raise CompileError(callee.pos, f"unknown name '{callee.name}'")
        if not isinstance(decl, ProcDecl):
            raise CompileError(callee.pos, f"'{callee.name}' is not a procedure")
        if len(e.args) != len(decl.param_types):
            raise CompileError(e.pos, f"'{decl.name}' takes {len(decl.param_types)} arguments, got {len(e.args)}")
        for arg, t in zip(e.args, decl.param_types):
            self.expect(arg, t)
        e.proc = decl
        return decl.return_type

    # a[i] on a fixed array or a pointer (section 5).
    def check_index(self, e, expected):
        base = self.check_expr(e.base, None)
        index = self.check_expr(e.index, None)
        if not isinstance(index, IntType):
            raise CompileError(e.index.pos, f"an index must be an integer, got {index}")
        if isinstance(base, ArrayType):
            e.is_array = True
            e.count = base.count
            element = base.element
        elif isinstance(base, PointerType):
            e.is_array = False
            element = base.target
        else:
            raise CompileError(e.pos, f"cannot index a value of type {base}")
        e.elem_size = self.size_of(element, e.pos)
        return element

    # a.b on a struct, or on a pointer to a struct (one level).
    def check_field(self, e, expected):
        base = self.check_expr(e.base, None)
        if isinstance(base, PointerType) and isinstance(base.target, StructType):
            e.via_pointer = True
            st = base.target
        elif isinstance(base, StructType):
            e.via_pointer = False
            st = base
        else:
            raise CompileError(e.pos, f"'.{e.name}' needs a struct or a pointer to a struct, got {base}")
        self.complete_struct(st, e.pos)
        if e.name not in st.fields:
            raise CompileError(e.pos, f"struct '{st.name}' has no member '{e.name}'")
        t, e.offset = st.fields[e.name]
        return t

    # p.* on a pointer.
    def check_deref(self, e, expected):
        base = self.check_expr(e.base, None)
        if not isinstance(base, PointerType):
            raise CompileError(e.pos, f"'.*' needs a pointer, got {base}")
        self.size_of(base.target, e.pos)
        return base.target

    # cast(T) x with the conversions of section 5.
    def check_cast(self, e, expected):
        target = self.resolve_type(e.type_node)
        source = self.check_expr(e.operand, None)
        allowed = (
            (isinstance(source, IntType) and isinstance(target, IntType))
            or (isinstance(source, PointerType) and isinstance(target, PointerType))
            or (isinstance(source, PointerType) and target is S64)
            or (source is S64 and isinstance(target, PointerType))
            or (source is BOOL and isinstance(target, IntType))
        )
        if not allowed:
            raise CompileError(e.pos, f"cannot cast {source} to {target}")
        return target


# ===========================================================================
# 4. Interpreter (section 9)
# ===========================================================================

PAGE = 4096
PAGE_SHIFT = 12
STACK_SIZE = 16 * 1024 * 1024
MAX_CALL_DEPTH = 50000

# Status of a statement: how control leaves it.
NORMAL, BREAK, CONTINUE, RETURN = 0, 1, 2, 3

# Fake handle values. Any value other than 0 and -1 works.
STDIN_HANDLE = 0x50
STDOUT_HANDLE = 0x54
STDERR_HANDLE = 0x58
FIRST_FILE_HANDLE = 0x1000

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
CREATE_ALWAYS = 2
OPEN_EXISTING = 3
FILE_ATTRIBUTE_DIRECTORY = 0x10
FIND_DATA_SIZE = 320      # WIN32_FIND_DATAA
FIND_DATA_NAME = 44       # offset of cFileName, 260 bytes


# Python functions for the binary operators that share an evaluate method.
WRAPPING_FUNCTIONS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
BITWISE_FUNCTIONS = {"&": operator.and_, "|": operator.or_, "^": operator.xor}
COMPARE_FUNCTIONS = {
    "==": operator.eq, "!=": operator.ne, "<": operator.lt,
    "<=": operator.le, ">": operator.gt, ">=": operator.ge,
}


# Flat byte memory. Addresses are indexes into self.data.
# Memory is made of blocks of whole pages. Each block is followed by an
# invalid guard page, and page 0 is never valid, so null and many
# out-of-bounds accesses are caught.
class Memory:
    def __init__(self):
        self.data = bytearray(PAGE)
        self.valid = bytearray(1)      # one flag per page
        self.blocks = {}               # start -> page count, for VirtualAlloc blocks
        self.read_only_start = 0       # string bytes (section 5)
        self.read_only_end = 0

    # Adds a block of at least size zero bytes and returns its address.
    def add_block(self, size):
        pages = max(1, (size + PAGE - 1) // PAGE)
        start = len(self.data)
        self.data.extend(bytes((pages + 1) * PAGE))
        self.valid.extend(b"\x01" * pages + b"\x00")
        return start, pages

    # Marks the pages of a block as invalid.
    def free_block(self, start, pages):
        first = start >> PAGE_SHIFT
        for page in range(first, first + pages):
            self.valid[page] = 0

    # Returns True if all bytes addr .. addr+size-1 can be used.
    def is_valid(self, addr, size):
        if addr < PAGE or addr + size > len(self.data):
            return False
        last = (addr + size - 1) >> PAGE_SHIFT
        for page in range(addr >> PAGE_SHIFT, last + 1):
            if not self.valid[page]:
                return False
        return True


# An open handle: standard input, output, error, or a file.
class OpenHandle:
    def __init__(self, kind, file=None, writable=False):
        self.kind = kind        # "stdin", "stdout", "stderr" or "file"
        self.file = file
        self.writable = writable


# Runs a checked program by walking its syntax tree.
class Interpreter:
    def __init__(self, checker, program_args):
        self.checker = checker
        self.program_args = program_args
        self.mem = Memory()
        self.data = self.mem.data      # the same bytearray; it only grows in place
        self.place_static_data()
        stack_start, _ = self.mem.add_block(STACK_SIZE)
        self.stack_end = stack_start + STACK_SIZE
        self.fp = stack_start          # frame pointer of the running procedure
        self.sp = stack_start          # first free stack byte
        self.depth = 0
        self.return_value = None
        self.out = sys.stdout.buffer
        self.handles = {
            STDIN_HANDLE: OpenHandle("stdin"),
            STDOUT_HANDLE: OpenHandle("stdout"),
            STDERR_HANDLE: OpenHandle("stderr"),
        }
        self.next_file_handle = FIRST_FILE_HANDLE
        self.command_line_address = 0
        self.kernel32 = {
            "GetStdHandle": (self.k32_get_std_handle, 1),
            "WriteFile": (self.k32_write_file, 5),
            "ReadFile": (self.k32_read_file, 5),
            "CreateFileA": (self.k32_create_file, 7),
            "CloseHandle": (self.k32_close_handle, 1),
            "GetFileSizeEx": (self.k32_get_file_size, 2),
            "VirtualAlloc": (self.k32_virtual_alloc, 4),
            "VirtualFree": (self.k32_virtual_free, 3),
            "GetCommandLineA": (self.k32_get_command_line, 0),
            "ExitProcess": (self.k32_exit_process, 1),
            "GetFullPathNameA": (self.k32_get_full_path_name, 4),
            "FindFirstFileA": (self.k32_find_first_file, 2),
            "FindNextFileA": (self.k32_find_next_file, 2),
            "FindClose": (self.k32_find_close, 1),
        }
        self.finds = {}                # handle -> [list of (name, is folder, size), next index]
        self.prepare()

    # Places string literals and globals in one block.
    # Each distinct string is stored once, followed by a 0 byte. String
    # bytes are read-only. Globals start as zero or as their const_init.
    def place_static_data(self):
        string_offsets = {}
        offset = 0
        for node in self.checker.strings:
            if node.data not in string_offsets:
                string_offsets[node.data] = offset
                offset += len(node.data) + 1
        strings_size = offset
        globals_list = [d for d in self.checker.decls if isinstance(d, GlobalDecl)]
        global_offsets = []
        for decl in globals_list:
            offset = round_up(offset, decl.ty.align)
            global_offsets.append(offset)
            offset += decl.ty.size
        start, _ = self.mem.add_block(offset)
        for data, string_offset in string_offsets.items():
            address = start + string_offset
            self.data[address:address + len(data)] = data
        self.mem.read_only_start = start
        self.mem.read_only_end = start + strings_size
        for node in self.checker.strings:
            node.address = start + string_offsets[node.data]
        for decl, global_offset in zip(globals_list, global_offsets):
            decl.address = start + global_offset
            if decl.init_string is not None:
                PTR_U8.codec.pack_into(self.data, decl.address, decl.init_string.address)
            elif is_value_type(decl.ty):
                decl.ty.codec.pack_into(self.data, decl.address, decl.init_value)

    # Runs main and returns its value.
    def run_main(self):
        main = self.checker.top["main"]
        return self.call_procedure(main, [], main.pos)

    # Writes buffered standard output.
    def flush(self):
        try:
            self.out.flush()
        except OSError:
            pass

    # --- Memory access ---

    # Stops the program with a runtime error.
    def fail(self, pos, message):
        raise JoyRuntimeError(pos, message)

    # Reports a bad access at addr.
    def fail_access(self, addr, pos):
        if addr < PAGE:
            self.fail(pos, f"null pointer dereference (address 0x{addr:X})")
        self.fail(pos, f"invalid memory access at address 0x{addr:X}")

    # Checks that size bytes at addr can be used. write=True also refuses string bytes.
    def check_range(self, addr, size, pos, write=False):
        if size == 0:
            return
        if not self.mem.is_valid(addr, size):
            self.fail_access(addr, pos)
        if write and addr < self.mem.read_only_end and addr + size > self.mem.read_only_start:
            self.fail(pos, "write to the bytes of a string literal")

    # Reads a value of type t at addr. The value has at most 8 bytes, so it
    # touches at most two pages: checking the first and last page is enough.
    # This runs very often, so the check is written out here.
    def load(self, t, addr, pos):
        last = addr + t.size - 1
        valid = self.mem.valid
        if (addr < PAGE or last >= len(self.data)
                or not valid[addr >> PAGE_SHIFT] or not valid[last >> PAGE_SHIFT]):
            self.fail_access(addr, pos)
        return t.codec.unpack_from(self.data, addr)[0]

    # Writes a value of type t at addr. String bytes are read-only.
    def store(self, t, addr, value, pos):
        last = addr + t.size - 1
        valid = self.mem.valid
        if (addr < PAGE or last >= len(self.data)
                or not valid[addr >> PAGE_SHIFT] or not valid[last >> PAGE_SHIFT]):
            self.fail_access(addr, pos)
        if addr < self.mem.read_only_end and last >= self.mem.read_only_start:
            self.fail(pos, "write to the bytes of a string literal")
        t.codec.pack_into(self.data, addr, value)

    # Reads a 0-terminated string at addr.
    def read_c_string(self, addr, pos):
        end = self.data.find(0, addr) if addr >= PAGE else -1
        if end < 0:
            self.fail_access(addr, pos)
        self.check_range(addr, end - addr + 1, pos)
        return bytes(self.data[addr:end])

    # --- Preparation ---
    # Before the run, every expression node gets an .evaluate attribute and
    # every statement node a .run attribute: the method that handles it.
    # Choosing the method once is much faster than choosing it at each step.
    # The tree is then walked with calls like e.evaluate(e) and s.run(s).

    # Prepares the bodies of all procedures.
    def prepare(self):
        for decl in self.checker.decls:
            if isinstance(decl, ProcDecl) and decl.body is not None:
                self.prepare_statement(decl.body)

    # Sets .run on a statement and prepares the nodes inside it.
    def prepare_statement(self, s):
        cls = s.__class__
        if cls is Block:
            s.run = self.run_block
            for stmt in s.stmts:
                self.prepare_statement(stmt)
        elif cls is LocalVar:
            s.run = self.run_local_var
            if s.init is not None:
                self.prepare_expr(s.init)
        elif cls is Assign:
            target = s.target
            is_local = target.__class__ is NameRef and target.kind == "local"
            s.run = self.run_assign_local if is_local else self.run_assign
            self.prepare_expr(target)
            self.prepare_expr(s.value)
        elif cls is ExprStmt:
            s.run = self.run_expr_stmt
            self.prepare_expr(s.expr)
        elif cls is If:
            s.run = self.run_if
            self.prepare_expr(s.cond)
            self.prepare_statement(s.then_block)
            if s.else_part is not None:
                self.prepare_statement(s.else_part)
        elif cls is While:
            s.run = self.run_while
            self.prepare_expr(s.cond)
            self.prepare_statement(s.body)
        elif cls is Break:
            s.run = self.run_break
        elif cls is Continue:
            s.run = self.run_continue
        elif cls is Return:
            s.run = self.run_return
            if s.value is not None:
                self.prepare_expr(s.value)

    # Sets .evaluate on an expression and prepares its operands.
    def prepare_expr(self, e):
        cls = e.__class__
        if getattr(e, "folded", False):
            e.evaluate = self.eval_constant
        elif cls is Binary:
            self.prepare_binary(e)
            self.prepare_expr(e.left)
            self.prepare_expr(e.right)
        elif cls is NameRef:
            e.evaluate = self.eval_local if e.kind == "local" else self.eval_global
        elif cls is Unary:
            e.evaluate = {"-": self.eval_negate, "~": self.eval_complement,
                          "!": self.eval_not, "*": self.eval_address}[e.op]
            self.prepare_expr(e.operand)
        elif cls is Call:
            e.evaluate = self.eval_call
            for arg in e.args:
                self.prepare_expr(arg)
        elif cls is Index:
            e.evaluate = self.eval_place
            self.prepare_expr(e.base)
            self.prepare_expr(e.index)
        elif cls is Field or cls is Deref:
            e.evaluate = self.eval_place
            self.prepare_expr(e.base)
        elif cls is Cast:
            e.evaluate = self.eval_cast
            self.prepare_expr(e.operand)
        elif cls is StringLit:
            e.evaluate = self.eval_string
        elif cls is BoolLit:
            e.evaluate = self.eval_bool
        elif cls is NullLit:
            e.evaluate = self.eval_null


    # Chooses the method for a binary operator. Some methods share code and
    # take the Python function to apply from e.function.
    def prepare_binary(self, e):
        op = e.op
        if op in WRAPPING_FUNCTIONS:
            e.function = WRAPPING_FUNCTIONS[op]
            e.evaluate = self.eval_wrapping
        elif op in BITWISE_FUNCTIONS:
            e.function = BITWISE_FUNCTIONS[op]
            e.evaluate = self.eval_bitwise
        elif op in COMPARE_FUNCTIONS:
            e.function = COMPARE_FUNCTIONS[op]
            e.evaluate = self.eval_compare
        else:
            e.evaluate = {
                "&&": self.eval_and, "||": self.eval_or,
                "/": self.eval_divide, "%": self.eval_remainder,
                "<<": self.eval_shift_left, ">>": self.eval_shift_right,
            }[op]

    # --- Expressions ---
    # Values: integers are Python ints in the range of their type; pointers
    # are 0 to 2^64-1; bool is 0 or 1 (a comparison gives a Python bool,
    # which is the int 0 or 1).

    # Returns the value of expression e.
    def eval(self, e):
        return e.evaluate(e)

    # A literal, constant or size_of: the checker already knows the value.
    def eval_constant(self, e):
        return e.const_value

    # A string literal: the address of its bytes.
    def eval_string(self, e):
        return e.address

    # true or false.
    def eval_bool(self, e):
        return e.value

    # null.
    def eval_null(self, e):
        return 0

    # A local variable or parameter, read from the current frame.
    def eval_local(self, e):
        return e.ty.codec.unpack_from(self.data, self.fp + e.offset)[0]

    # A global variable.
    def eval_global(self, e):
        return e.ty.codec.unpack_from(self.data, e.decl.address)[0]

    # A field, array element or dereference: read it from memory.
    def eval_place(self, e):
        return self.load(e.ty, self.address_of(e), e.pos)

    # Returns the memory address of a variable, field, element or dereference.
    def address_of(self, e):
        cls = e.__class__
        if cls is NameRef:
            return self.fp + e.offset if e.kind == "local" else e.decl.address
        if cls is Field:
            if e.via_pointer:
                pointer = self.eval(e.base)
                if pointer == 0:
                    self.fail(e.pos, "null pointer dereference")
                return (pointer + e.offset) & MASK64
            return self.address_of(e.base) + e.offset
        if cls is Index:
            if e.is_array:
                base = self.address_of(e.base)
                i = self.eval(e.index)
                if not 0 <= i < e.count:
                    self.fail(e.pos, f"index {i} is out of range 0 to {e.count - 1}")
                return base + i * e.elem_size
            pointer = self.eval(e.base)
            i = self.eval(e.index)
            if pointer == 0:
                self.fail(e.pos, "null pointer dereference")
            return (pointer + i * e.elem_size) & MASK64
        pointer = self.eval(e.base)     # Deref
        if pointer == 0:
            self.fail(e.pos, "null pointer dereference")
        return pointer

    # -x, wrapped to the type. The minimum value stays the minimum value.
    def eval_negate(self, e):
        operand = e.operand
        return e.ty.wrap(-operand.evaluate(operand))

    # ~x, wrapped to the type.
    def eval_complement(self, e):
        operand = e.operand
        return e.ty.wrap(~operand.evaluate(operand))

    # !x on a bool.
    def eval_not(self, e):
        operand = e.operand
        return 0 if operand.evaluate(operand) else 1

    # *x: the address of a variable, field or array element.
    def eval_address(self, e):
        return self.address_of(e.operand)

    # + - *: computes the exact result, then wraps it to the type's width.
    def eval_wrapping(self, e):
        left, right = e.left, e.right
        return e.ty.wrap(e.function(left.evaluate(left), right.evaluate(right)))

    # & | ^: two values in the range of a type give a value in that range.
    def eval_bitwise(self, e):
        left, right = e.left, e.right
        return e.function(left.evaluate(left), right.evaluate(right))

    # == != < <= > >=. Values keep their sign, so Python's comparison is
    # right for signed and unsigned types.
    def eval_compare(self, e):
        left, right = e.left, e.right
        return e.function(left.evaluate(left), right.evaluate(right))

    # &&: the right side runs only if the left is true.
    def eval_and(self, e):
        left, right = e.left, e.right
        return right.evaluate(right) if left.evaluate(left) else 0

    # ||: the right side runs only if the left is false.
    def eval_or(self, e):
        left, right = e.left, e.right
        return 1 if left.evaluate(left) else right.evaluate(right)

    # Evaluates both operands of e, left first, and returns them.
    def operands(self, e):
        left, right = e.left, e.right
        return left.evaluate(left), right.evaluate(right)

    # / rounds toward zero. Division by zero is a runtime error.
    def eval_divide(self, e):
        a, b = self.operands(e)
        if b == 0:
            self.fail(e.pos, "division by zero")
        return e.ty.wrap(divide_toward_zero(a, b))

    # % has the sign of the left operand. % by zero is a runtime error.
    def eval_remainder(self, e):
        a, b = self.operands(e)
        if b == 0:
            self.fail(e.pos, "division by zero")
        return e.ty.wrap(remainder_toward_zero(a, b))

    # Stops if a shift count is outside 0 to width-1 (section 5).
    def check_shift_count(self, e, count):
        if not 0 <= count < e.ty.bits:
            self.fail(e.pos, f"shift count {count} is out of range 0 to {e.ty.bits - 1}")

    # <<, wrapped to the type.
    def eval_shift_left(self, e):
        a, b = self.operands(e)
        self.check_shift_count(e, b)
        return e.ty.wrap(a << b)

    # >>. Values keep their sign, so Python's >> is arithmetic for s64 and
    # s32 and logical for u32 and u8 (section 5).
    def eval_shift_right(self, e):
        a, b = self.operands(e)
        self.check_shift_count(e, b)
        return a >> b

    # cast(T) x. Every allowed cast is a wrap into the target type: the
    # source value already has its sign, so wrapping sign-extends a signed
    # source, zero-extends an unsigned one, and keeps the low bytes when
    # the target is narrower.
    def eval_cast(self, e):
        operand = e.operand
        return e.ty.wrap(operand.evaluate(operand))

    # A call. Arguments are evaluated left to right.
    def eval_call(self, e):
        args = [arg.evaluate(arg) for arg in e.args]
        proc = e.proc
        if proc.body is None:
            return self.call_foreign(proc, args, e.pos)
        return self.call_procedure(proc, args, e.pos)

    # Runs a Joy procedure in a new stack frame and returns its value.
    def call_procedure(self, proc, args, pos):
        fp = (self.sp + 15) & ~15
        sp = fp + proc.frame_size
        if sp > self.stack_end or self.depth >= MAX_CALL_DEPTH:
            self.fail(pos, "stack overflow")
        data = self.data
        for param, value in zip(proc.params, args):
            param.ty.codec.pack_into(data, fp + param.offset, value)
        saved_fp, saved_sp = self.fp, self.sp
        self.fp, self.sp = fp, sp
        self.depth += 1
        status = self.run_block(proc.body)
        self.depth -= 1
        self.fp, self.sp = saved_fp, saved_sp
        if status == RETURN:
            value = self.return_value
            self.return_value = None
            return value
        return None

    # --- Statements ---
    # Each run method returns NORMAL, BREAK, CONTINUE or RETURN.

    # Runs the statements of a block until one leaves it.
    def run_block(self, block):
        for stmt in block.stmts:
            status = stmt.run(stmt)
            if status:
                return status
        return NORMAL

    # A local variable starts as zero, or as its initial value.
    # It is zeroed again each time the declaration runs (in a loop, for example).
    def run_local_var(self, s):
        addr = self.fp + s.offset
        init = s.init
        if init is not None:
            s.ty.codec.pack_into(self.data, addr, init.evaluate(init))
        else:
            self.data[addr:addr + s.size] = bytes(s.size)
        return NORMAL

    # An assignment. The target's address is computed before the value (section 5).
    def run_assign(self, s):
        addr = self.address_of(s.target)
        value = s.value
        self.store(s.target.ty, addr, value.evaluate(value), s.pos)
        return NORMAL

    # An assignment to a local variable or parameter: no check is needed.
    def run_assign_local(self, s):
        target, value = s.target, s.value
        target.ty.codec.pack_into(self.data, self.fp + target.offset, value.evaluate(value))
        return NORMAL

    # A call statement. A returned value is dropped.
    def run_expr_stmt(self, s):
        expr = s.expr
        expr.evaluate(expr)
        return NORMAL

    # if / else.
    def run_if(self, s):
        cond = s.cond
        if cond.evaluate(cond):
            return self.run_block(s.then_block)
        else_part = s.else_part
        if else_part is not None:
            return else_part.run(else_part)
        return NORMAL

    # while loop.
    def run_while(self, s):
        cond, body = s.cond, s.body
        while cond.evaluate(cond):
            status = self.run_block(body)
            if status == BREAK:
                break
            if status == RETURN:
                return RETURN
        return NORMAL

    # break;
    def run_break(self, s):
        return BREAK

    # continue;
    def run_continue(self, s):
        return CONTINUE

    # return; or return value;
    def run_return(self, s):
        value = s.value
        self.return_value = value.evaluate(value) if value is not None else None
        return RETURN

    # --- Foreign procedures (section 9 table) ---

    # Calls an emulated kernel32.dll procedure. Any other foreign procedure
    # is a runtime error.
    def call_foreign(self, proc, args, pos):
        library = self.checker.top[proc.foreign_lib].path
        if library.lower() not in (b"kernel32.dll", b"kernel32"):
            self.fail(pos, f"joy0i does not emulate library '{library.decode('ascii')}'")
        entry = self.kernel32.get(proc.foreign_name)
        if entry is None:
            self.fail(pos, f"joy0i does not emulate the foreign procedure '{proc.foreign_name}'")
        emulate, arg_count = entry
        if len(args) != arg_count:
            self.fail(pos, f"'{proc.foreign_name}' takes {arg_count} arguments, but it is declared with {len(args)}")
        result = emulate(pos, *args)
        if proc.return_type is None:
            return None
        return proc.return_type.wrap(result)

    # Writes a u32 to *done, when done is not null.
    def set_done(self, done, value, pos):
        if done != 0:
            self.store(U32, done, value, pos)

    # GetStdHandle(n): -10, -11, -12 give standard input, output, error.
    def k32_get_std_handle(self, pos, which):
        which = S32.wrap(which)
        handle = {-10: STDIN_HANDLE, -11: STDOUT_HANDLE, -12: STDERR_HANDLE}.get(which)
        return -1 if handle is None else handle

    # WriteFile(h, buf, n, done, ov): writes n bytes. Returns 1, or 0 on a bad handle.
    def k32_write_file(self, pos, h, buf, n, done, ov):
        n &= 0xFFFFFFFF
        handle = self.handles.get(h)
        if handle is None or handle.kind == "stdin" or (handle.kind == "file" and not handle.writable):
            self.set_done(done, 0, pos)
            return 0
        self.check_range(buf, n, pos)
        chunk = bytes(self.data[buf:buf + n])
        if handle.kind == "stdout":
            self.out.write(chunk)
        elif handle.kind == "stderr":
            self.flush()
            sys.stderr.buffer.write(chunk)
            sys.stderr.buffer.flush()
        else:
            handle.file.write(chunk)
        self.set_done(done, n, pos)
        return 1

    # ReadFile(h, buf, n, done, ov): reads up to n bytes; *done is 0 at end of file.
    def k32_read_file(self, pos, h, buf, n, done, ov):
        n &= 0xFFFFFFFF
        handle = self.handles.get(h)
        if handle is None or handle.kind in ("stdout", "stderr") or (handle.kind == "file" and handle.writable):
            self.set_done(done, 0, pos)
            return 0
        self.check_range(buf, n, pos, write=True)
        if handle.kind == "stdin":
            chunk = self.read_stdin(n)
        else:
            chunk = handle.file.read(n)
        self.data[buf:buf + len(chunk)] = chunk
        self.set_done(done, len(chunk), pos)
        return 1

    # Reads up to n bytes from standard input; b"" at end of file.
    def read_stdin(self, n):
        if n == 0 or sys.stdin is None:
            return b""
        self.flush()
        try:
            return sys.stdin.buffer.read1(n)
        except (OSError, ValueError):
            return b""

    # CreateFileA: opens a file for reading or creates one for writing.
    # Returns a handle, or -1 on failure. Other modes are not emulated.
    def k32_create_file(self, pos, path, access, share, sec, disposition, flags, template):
        name = self.read_c_string(path, pos).decode("utf-8", errors="replace")
        access &= 0xFFFFFFFF
        disposition &= 0xFFFFFFFF
        reading = bool(access & GENERIC_READ)
        writing = bool(access & GENERIC_WRITE)
        if reading and not writing and disposition == OPEN_EXISTING:
            mode = "rb"
        elif writing and not reading and disposition == CREATE_ALWAYS:
            mode = "wb"
        else:
            self.fail(pos, "joy0i emulates CreateFileA only with GENERIC_READ and OPEN_EXISTING, "
                           "or GENERIC_WRITE and CREATE_ALWAYS")
        try:
            file = open(name, mode)
        except OSError:
            return -1
        handle = self.next_file_handle
        self.next_file_handle += 4
        self.handles[handle] = OpenHandle("file", file, writable=(mode == "wb"))
        return handle

    # CloseHandle(h): closes a file. Returns 1, or 0 for an unknown handle.
    def k32_close_handle(self, pos, h):
        handle = self.handles.get(h)
        if handle is None:
            return 0
        if handle.kind == "file":
            handle.file.close()
            del self.handles[h]
        return 1

    # GetFileSizeEx(h, size): writes the file size as an s64 at size.
    def k32_get_file_size(self, pos, h, size):
        handle = self.handles.get(h)
        if handle is None or handle.kind != "file":
            return 0
        handle.file.flush()
        self.store(S64, size, os.fstat(handle.file.fileno()).st_size, pos)
        return 1

    # VirtualAlloc(addr, size, type, protect): zeroed memory, aligned to 4096.
    def k32_virtual_alloc(self, pos, addr, size, kind, protect):
        if addr != 0:
            self.fail(pos, "joy0i needs the addr argument of VirtualAlloc to be null")
        if size == 0:
            return 0
        start, pages = self.mem.add_block(size)
        self.mem.blocks[start] = pages
        return start

    # VirtualFree(addr, size, type): frees a whole VirtualAlloc block.
    def k32_virtual_free(self, pos, addr, size, kind):
        pages = self.mem.blocks.pop(addr, None)
        if pages is None:
            self.fail(pos, f"VirtualFree of address 0x{addr:X}, which VirtualAlloc did not return")
        self.mem.free_block(addr, pages)
        return 1

    # GetCommandLineA(): "joy0i" and each program argument in double quotes.
    # Quotes inside an argument are not escaped; joy0.md does not say how.
    def k32_get_command_line(self, pos):
        if self.command_line_address == 0:
            text = "joy0i" + "".join(f' "{arg}"' for arg in self.program_args)
            data = text.encode("utf-8") + b"\x00"
            start, _ = self.mem.add_block(len(data))
            self.data[start:start + len(data)] = data
            self.command_line_address = start
        return self.command_line_address

    # GetFullPathNameA(path, size, full, part): the full path, as Windows
    # makes it from the current folder (os.path.abspath calls the same
    # Windows procedure). Returns its length, or the size it needs with its
    # 0 byte when size is too small. part must be null.
    def k32_get_full_path_name(self, pos, path, size, full, part):
        if part != 0:
            self.fail(pos, "joy0i needs the part argument of GetFullPathNameA to be null")
        size &= 0xFFFFFFFF
        name = self.read_c_string(path, pos).decode("utf-8", errors="replace")
        data = os.path.abspath(name).encode("utf-8")
        if len(data) + 1 > size:
            return len(data) + 1
        self.check_range(full, len(data) + 1, pos, write=True)
        self.data[full:full + len(data)] = data
        self.data[full + len(data)] = 0
        return len(data)

    # FindFirstFileA(pattern, found): the entries of a folder whose names
    # match the pattern's last part ("*" and "?"; case is ignored, as on
    # Windows), in name order. Writes the first to found as a
    # WIN32_FIND_DATAA (attributes, size and name; times 0). Returns a
    # handle, or -1 when nothing matches or the folder cannot be read.
    # Windows also matches 8.3 short names; the interpreter does not.
    def k32_find_first_file(self, pos, pattern, found):
        text = self.read_c_string(pattern, pos).decode("utf-8", errors="replace")
        folder, mask = os.path.split(text)
        try:
            names = sorted(os.listdir(folder or "."))
        except OSError:
            return -1
        entries = []
        for name in names:
            if fnmatch.fnmatch(name.lower(), mask.lower()):
                full = os.path.join(folder, name)
                is_folder = os.path.isdir(full)
                entries.append((name, is_folder, 0 if is_folder else os.path.getsize(full)))
        if not entries:
            return -1
        handle = self.next_file_handle
        self.next_file_handle += 4
        self.finds[handle] = [entries, 1]
        self.write_find_data(found, entries[0], pos)
        return handle

    # FindNextFileA(h, found): writes the next entry. Returns 1, or 0 when
    # there are no more.
    def k32_find_next_file(self, pos, h, found):
        search = self.finds.get(h)
        if search is None or search[1] >= len(search[0]):
            return 0
        self.write_find_data(found, search[0][search[1]], pos)
        search[1] += 1
        return 1

    # FindClose(h): ends a search. Returns 1, or 0 for an unknown handle.
    def k32_find_close(self, pos, h):
        return 1 if self.finds.pop(h, None) is not None else 0

    # Writes one folder entry as a WIN32_FIND_DATAA.
    def write_find_data(self, found, entry, pos):
        name, is_folder, size = entry
        data = bytearray(FIND_DATA_SIZE)
        struct.pack_into("<I", data, 0, FILE_ATTRIBUTE_DIRECTORY if is_folder else 0x80)
        struct.pack_into("<II", data, 28, size >> 32, size & 0xFFFFFFFF)
        encoded = name.encode("utf-8")[:259]
        data[FIND_DATA_NAME:FIND_DATA_NAME + len(encoded)] = encoded
        self.check_range(found, FIND_DATA_SIZE, pos, write=True)
        self.data[found:found + FIND_DATA_SIZE] = data

    # ExitProcess(code): ends the program with that exit code.
    def k32_exit_process(self, pos, code):
        raise ProgramExit(code & 0xFFFFFFFF)


# ===========================================================================
# 5. Command line (section 9)
# ===========================================================================

USAGE = "usage: py joy0i.py [--tokens] <input.joy> [<input.joy> ...] [-- <program arguments>]"


# Prints the token list of each file (section 2 format). Returns the exit code.
def print_tokens(sources):
    out = sys.stdout.buffer
    for path, data in sources:
        for tok in Lexer(path, data).tokens():
            if tok.kind == "ERROR":
                out.flush()
                print(f"{format_pos(tok.pos)}: error: {tok.value.message}", file=sys.stderr)
                return 1
            line, column = tok.pos[1], tok.pos[2]
            if tok.kind == "EOF":
                out.write(f"{line}:{column} EOF\n".encode("ascii"))
            else:
                out.write(f"{line}:{column} {tok.kind} {tok.text}\n".encode("ascii"))
    out.flush()
    return 0


# Lexes, parses and checks all files as one program. Returns the Checker.
def compile_program(sources):
    decls = []
    for path, data in sources:
        tokens = Lexer(path, data).tokens()
        decls.extend(Parser(tokens).parse_file())
    checker = Checker(decls, (sources[0][0], 1, 1))
    checker.check_program()
    return checker


# Runs the checked program. Returns the exit code.
def run_program(checker, program_args):
    interpreter = Interpreter(checker, program_args)
    try:
        result = interpreter.run_main()
    except JoyRuntimeError as error:
        interpreter.flush()
        print(f"{format_pos(error.pos)}: runtime error: {error.message}", file=sys.stderr)
        return 124
    except RecursionError:
        interpreter.flush()
        main_pos = checker.top["main"].pos
        print(f"{format_pos(main_pos)}: runtime error: stack overflow", file=sys.stderr)
        return 124
    except ProgramExit as request:
        interpreter.flush()
        return request.code
    interpreter.flush()
    return result & 0xFFFFFFFF


# The whole command: reads arguments and files, then prints tokens or
# checks and runs the program. Returns the exit code.
def main(argv):
    tokens_mode = False
    files = []
    program_args = []
    for index, arg in enumerate(argv):
        if arg == "--":
            program_args = argv[index + 1:]
            break
        if arg == "--tokens":
            tokens_mode = True
        else:
            files.append(arg)
    if not files:
        print(USAGE, file=sys.stderr)
        return 2
    sources = []
    for path in files:
        try:
            with open(path, "rb") as file:
                sources.append((path, file.read()))
        except OSError:
            print(f"{path}: error: cannot read file", file=sys.stderr)
            return 2
    if tokens_mode:
        return print_tokens(sources)
    try:
        checker = compile_program(sources)
    except CompileError as error:
        print(f"{format_pos(error.pos)}: error: {error.message}", file=sys.stderr)
        return 1
    return run_program(checker, program_args)


# Turns an exit code 0 to 2^32-1 into the signed int that os._exit takes.
# Windows then reports the same 32 bits as an unsigned exit code.
def to_exit_status(code):
    code &= 0xFFFFFFFF
    return code - (1 << 32) if code >= 1 << 31 else code


# Runs main in a thread with a big stack, because deep Joy recursion
# becomes deep Python recursion.
def start():
    sys.setrecursionlimit(1_000_000)
    threading.stack_size(255 * 1024 * 1024)   # Windows refuses 256 MiB and more
    outcome = [3]     # exit code 3 if the interpreter itself crashes

    def body():
        outcome[0] = main(sys.argv[1:])

    thread = threading.Thread(target=body)
    thread.start()
    thread.join()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(to_exit_status(outcome[0]))


if __name__ == "__main__":
    start()
