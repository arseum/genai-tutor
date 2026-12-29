import ast
import re

ALLOWED_IMPORTS = {"math", "random", "string"}
FORBIDDEN_NAMES = {
    "open", "eval", "exec", "compile", "globals", "locals", "vars",
    "getattr", "setattr", "delattr", "breakpoint", "__import__", "__builtins__", "__loader__",
}
CODE_LINE = re.compile(
    r"^\s*(def\s+\w+\s*[(:]|return\b|for\s+\w+\s+in\b|while\b|if\b.*:\s*$|print\s*\(|import\s+\w+\s*$|\w+\s*=)",
    re.MULTILINE,
)
DEF_LINE = re.compile(r"^\s*def\s+\w+\s*[(:]", re.MULTILINE)


def classify_answer(text, max_chars):
    if not text.strip():
        return "empty"
    if len(text) > max_chars:
        return "too_long"
    if not looks_like_code(text):
        return "question" if "?" in text else "not_code"
    if find_forbidden(text):
        return "forbidden"
    return "code"


def looks_like_code(text):
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        if text.strip().endswith("?"):
            return DEF_LINE.search(text) is not None
        return CODE_LINE.search(text) is not None
    return any(is_real_statement(statement) for statement in tree.body)


def is_real_statement(statement):
    return not isinstance(statement, ast.Expr) or isinstance(statement.value, ast.Call)


def find_forbidden(code):
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError):
        return None
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in ALLOWED_IMPORTS:
                    return f"import {alias.name}"
        if isinstance(node, ast.ImportFrom) and node.module not in ALLOWED_IMPORTS:
            return f"import {node.module}"
        if isinstance(node, ast.ImportFrom) and any(alias.name.startswith("_") for alias in node.names):
            return f"import {node.module}"
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            return node.id
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            return node.attr
    return None


def reveals_solution(text, function_name):
    return re.search(rf"def\s+{re.escape(function_name)}\b", text) is not None


def reveals_return_line(text, solution):
    lines = [line.strip() for line in solution.splitlines()]
    return any(line.startswith("return") and line in text for line in lines)
