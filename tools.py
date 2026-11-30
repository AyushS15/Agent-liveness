"""Custom Strands @tool functions for local experimentation with Ollama."""

import ast
import operator
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from strands import tool

NOTES_DIR = Path(__file__).parent / "notes"

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval_ast(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_ast(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_eval_ast(node.left), _eval_ast(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_eval_ast(node.operand))
    raise ValueError(f"Unsupported expression element: {type(node).__name__}")


@tool
def calculate(expression: str) -> str:
    """Safely evaluate a basic arithmetic expression (e.g., '12 * (4 + 3)').

    Args:
        expression: A mathematical expression using +, -, *, /, //, %, **, and parentheses.
    """
    try:
        tree = ast.parse(expression, mode="eval")
        result = _eval_ast(tree)
        if result.is_integer():
            return str(int(result))
        return str(result)
    except Exception as exc:
        return f"Error evaluating '{expression}': {exc}"


@tool
def get_current_time(timezone_name: str = "local") -> str:
    """Get the current date and time.

    Args:
        timezone_name: 'local', 'UTC', or an IANA timezone like 'America/Los_Angeles'.
    """
    if timezone_name.lower() == "local":
        now = datetime.now().astimezone()
    elif timezone_name.upper() == "UTC":
        now = datetime.now(timezone.utc)
    else:
        try:
            now = datetime.now(ZoneInfo(timezone_name))
        except Exception:
            return f"Unknown timezone: {timezone_name}"
    return now.strftime("%Y-%m-%d %H:%M:%S %Z")


@tool
def word_stats(text: str) -> dict:
    """Count characters, words, and lines in the provided text.

    Args:
        text: The input text to analyze.
    """
    words = text.split()
    return {
        "characters": len(text),
        "words": len(words),
        "lines": len(text.splitlines()) or (1 if text else 0),
    }


@tool
def save_note(filename: str, content: str) -> str:
    """Save a text note inside the local notes/ directory.

    Args:
        filename: Note filename (e.g., 'todo.txt'). Path separators are stripped for safety.
        content: Text content to write into the note.
    """
    NOTES_DIR.mkdir(exist_ok=True)
    safe_name = Path(filename).name
    target = NOTES_DIR / safe_name
    target.write_text(content, encoding="utf-8")
    return f"Saved note to {target.relative_to(Path(__file__).parent)}"


@tool
def read_note(filename: str) -> str:
    """Read a text note from the local notes/ directory.

    Args:
        filename: Note filename to read (e.g., 'todo.txt').
    """
    safe_name = Path(filename).name
    target = NOTES_DIR / safe_name
    if not target.exists():
        return f"Note '{safe_name}' does not exist."
    return target.read_text(encoding="utf-8")
