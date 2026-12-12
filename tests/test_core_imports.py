"""Tests that the deterministic core never depends on pygame."""

import ast
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CORE_PATH = PROJECT_ROOT / "src" / "ladybug" / "core"


def test_core_does_not_import_pygame() -> None:
    """All core modules must remain usable in a headless environment."""

    pygame_imports: list[tuple[Path, int]] = []

    for path in sorted(CORE_PATH.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports_pygame = any(
                    alias.name == "pygame" or alias.name.startswith("pygame.")
                    for alias in node.names
                )
                if imports_pygame:
                    pygame_imports.append((path, node.lineno))
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                if node.module == "pygame" or node.module.startswith("pygame."):
                    pygame_imports.append((path, node.lineno))

    assert not pygame_imports, "pygame imports found in ladybug.core: " + ", ".join(
        f"{path.relative_to(PROJECT_ROOT)}:{line}"
        for path, line in pygame_imports
    )
