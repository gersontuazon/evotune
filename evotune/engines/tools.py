"""Deterministic, side-effect-free tool stubs for EvoAgent/EvoFlow/EvoSwarm.

No shell, no file I/O, no network. Only names in this registry can ever be executed, and only if
they are also on the experiment's allowlist.
"""
from __future__ import annotations

import ast
import hashlib
import operator
from typing import Callable

_KB = {
    "refund": "Refunds are processed within 5 business days.",
    "shipping": "Standard shipping takes 3-5 days.",
    "password": "Passwords can be reset from the login page.",
    "hours": "Support is open 9:00-17:00 Monday to Friday.",
}
_STATUSES = ["in_transit", "delivered", "processing", "delayed"]
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.USub: operator.neg, ast.UAdd: operator.pos}


def kb_lookup(query: str) -> str:
    q = query.lower()
    for k, v in _KB.items():
        if k in q:
            return v
    return "No article found."


def order_status(query: str) -> str:
    h = int(hashlib.sha256(query.encode()).hexdigest(), 16)
    return f"order status: {_STATUSES[h % len(_STATUSES)]}"


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("unsupported expression")


def calculator(expr: str) -> str:
    """Safe arithmetic only (+ - * / on numbers); never eval()."""
    try:
        if len(expr) > 200:
            raise ValueError("too long")
        return str(_eval(ast.parse(expr, mode="eval")))
    except (ValueError, SyntaxError, ZeroDivisionError, TypeError):
        return "calculator error"


TOOLS: dict[str, tuple[Callable[[str], str], str]] = {
    "kb_lookup": (kb_lookup, "Search the help-centre knowledge base for an article."),
    "order_status": (order_status, "Look up the status of the customer's order."),
    "calculator": (calculator, "Evaluate a basic arithmetic expression."),
}


def run_tool(name: str, arg: str, allowlist: list[str]) -> str:
    if name not in TOOLS:
        raise PermissionError(f"unknown tool {name!r}")
    if name not in allowlist:
        raise PermissionError(f"tool {name!r} not on allowlist")
    return TOOLS[name][0](arg)
