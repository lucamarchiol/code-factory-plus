"""Constrain effects, not feature names. Never run candidate Python on the host."""

import ast, hashlib, json, re
from review_gate import Stop, must

BAD = re.compile(
    r"(?i)https?://|private key|password|gh[pousr]_|sk-|bearer |token[=:]|\.github|\.hermes|\b(?:deploy|sudo|firmware|ssh|systemctl|segreti|credentials)\b|[\x00-\x08\x0b-\x1f]"
)


def admit_job(title, body):
    must(
        5 <= len(title) <= 120
        and 12 <= len(body) <= 1200
        and not BAD.search(title + " " + body)
        and not title.startswith("CF-AUTO:")
        and not re.search(r"[@`<>]", title),
        "invalid or sensitive request",
    )


def job_key(title, body):
    return (
        "cf-feature-"
        + hashlib.sha256((title.casefold() + "\n" + body).encode()).hexdigest()[:24]
    )


def retryable(round_, cause):
    return round_ == 1 and cause in ("tests", "review", "ci")


FUN = set(
    "abs all any bool chr dict enumerate filter float int len list map max min ord range reversed round set sorted str sum tuple zip".split()
)
METHOD = set(
    "append extend add update discard pop setdefault get items keys values count index sort reverse copy split rsplit splitlines partition rpartition casefold lower upper capitalize title swapcase strip lstrip rstrip join replace find rfind startswith endswith isdigit isdecimal isnumeric isalpha isascii isspace islower isupper istitle isalnum removeprefix removesuffix maketrans translate zfill center ljust rjust intersection difference union".split()
)
NODES = set(
    "Module FunctionDef arguments arg Assign AnnAssign AugAssign Name Constant Return Expr For If IfExp Break Continue Pass BoolOp BinOp UnaryOp Compare List Tuple Dict Set ListComp DictComp SetComp GeneratorExp comprehension Call Attribute keyword Subscript Slice Load Store And Or Not USub UAdd Eq NotEq Gt GtE Lt LtE In NotIn Is IsNot Add Sub Mult Div FloorDiv Mod BitOr BitAnd JoinedStr FormattedValue".split()
)


def proposal(raw, base, tid):
    must(re.fullmatch("t_[a-f0-9]{8}", tid) and len(raw) <= 8000, "proposal size")
    data = json.loads(raw)
    must(set(data) == {"code", "cases"} and isinstance(data["code"], str), "schema")
    code = ast.parse(data["code"])
    must(
        len(code.body) == 1 and isinstance(code.body[0], ast.FunctionDef),
        "one function",
    )
    fn = code.body[0]
    name = fn.name
    must(
        re.fullmatch("[a-z][a-z0-9_]{0,62}", name)
        and name not in FUN
        and not fn.decorator_list
        and not fn.returns
        and not getattr(fn, "type_params", [])
        and not fn.args.kwonlyargs
        and not fn.args.posonlyargs
        and not fn.args.vararg
        and not fn.args.kwarg
        and 1 <= len(fn.args.args) <= 6
        and all(isinstance(d, ast.Constant) for d in fn.args.defaults),
        "signature",
    )
    existing = {
        n.name: n for n in ast.parse(base).body if isinstance(n, ast.FunctionDef)
    }
    for n in ast.walk(code):
        must(type(n).__name__ in NODES, "unsupported syntax " + type(n).__name__)
        if isinstance(n, ast.FunctionDef):
            must(n is fn, "nested def")
        if isinstance(n, ast.arg):
            must(not n.annotation and not n.arg.startswith("_"), "parameter")
        if isinstance(n, ast.Name):
            must(
                not n.id.startswith("_")
                and not (isinstance(n.ctx, ast.Store) and n.id in FUN),
                "binding",
            )
        if isinstance(n, ast.Attribute):
            must(n.attr in METHOD and isinstance(n.ctx, ast.Load), "attribute")
        if isinstance(n, ast.Call):
            must(
                isinstance(n.func, ast.Attribute)
                or isinstance(n.func, ast.Name)
                and n.func.id in FUN | set(existing) - {name},
                "call",
            )
        if isinstance(n, ast.Constant):
            must(
                type(n.value) in (str, int, float, bool, type(None))
                and len(repr(n.value)) <= 512
                and not BAD.search(
                    str(n.value)
                    .replace("\t", " ")
                    .replace("\n", " ")
                    .replace("\r", " ")
                ),
                "constant",
            )
    text = ast.unparse(code) + "\n"
    if name in existing:
        old = existing[name]
        must(ast.unparse(old.args) == ast.unparse(fn.args), "existing signature")
        lines = base.splitlines(True)
        result = (
            "".join(lines[: old.lineno - 1]) + text + "".join(lines[old.end_lineno :])
        )
    else:
        result = base.rstrip() + "\n\n\n" + text
    cases = data["cases"]
    must(isinstance(cases, list) and 3 <= len(cases) <= 12, "cases")
    seen = set()
    tests = "class TestFeature" + tid[2:] + "(unittest.TestCase):\n"
    for i, pair in enumerate(cases):
        must(isinstance(pair, list) and len(pair) == 2, "case format")
        args, out = pair
        must(
            isinstance(args, list)
            and len(fn.args.args) - len(fn.args.defaults)
            <= len(args)
            <= len(fn.args.args),
            "arguments",
        )
        key = json.dumps(args, sort_keys=True)
        must(
            key not in seen and len(json.dumps(pair, allow_nan=False)) <= 900,
            "case uniqueness",
        )
        seen.add(key)
        tests += f"    def test_{i}(self):\n        from normalize import {name}\n        self.assertEqual({name}(*{ascii(args)}), {ascii(out)})\n"
    return result, tests, len(cases)
