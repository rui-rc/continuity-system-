from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def _extract_section(text: str, heading: str) -> list[str]:
    pattern = rf'^##\s+{re.escape(heading)}\s*$'
    m = re.search(pattern, text, flags=re.MULTILINE)
    if not m:
        return []
    start = m.end()
    tail = text[start:]
    next_heading = re.search(r'^##\s+.+$', tail, flags=re.MULTILINE)
    block = tail[: next_heading.start()] if next_heading else tail
    lines = []
    for line in block.splitlines():
        stripped = line.strip()
        if stripped.startswith('- '):
            lines.append(stripped[2:].strip())
    return lines


def extract_task_constraints(task_path: Path) -> dict[str, Any]:
    if not task_path.exists():
        return {'execution_constraints': [], 'overrides_general_rules': [], 'ambiguity_policy': []}
    text = task_path.read_text(encoding='utf-8', errors='ignore')
    return {
        'execution_constraints': _extract_section(text, 'Execution Constraints'),
        'overrides_general_rules': _extract_section(text, 'Overrides General Rules'),
        'ambiguity_policy': _extract_section(text, 'Ambiguity Policy'),
    }
