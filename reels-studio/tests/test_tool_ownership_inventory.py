"""Keep the all-tools ownership inventory complete and each Python tool documented."""
import ast
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
INVENTORY = ROOT / "docs" / "TOOLS-OWNERSHIP.md"


def test_every_tool_file_is_in_the_inventory():
    text = INVENTORY.read_text(encoding="utf-8")
    inventory = text.split("## Full file inventory", 1)[1]
    entries = re.findall(r"\| `((?:tools/)[^`]+)` \|", inventory)
    expected = {p.relative_to(ROOT).as_posix() for p in TOOLS.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts}
    assert set(entries) == expected
    assert len(entries) == len(set(entries))


def test_every_python_tool_declares_a_single_task():
    for path in TOOLS.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        module = ast.parse(path.read_text(encoding="utf-8"))
        doc = ast.get_docstring(module)
        assert doc and doc.splitlines()[0].strip(), path.relative_to(ROOT)
