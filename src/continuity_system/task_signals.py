from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding='utf-8', errors='ignore')
    except Exception:
        return ''


def list_active_tasks(tasks_dir: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if not tasks_dir.exists():
        return items
    for path in sorted(tasks_dir.glob('*.md')):
        text = _read_text(path)
        if not text:
            continue
        if re.search(r'^- status:\s*active\s*$', text, flags=re.MULTILINE) is None:
            continue
        title = path.stem
        m = re.search(r'^#\s*任务[:：]?\s*(.+)$', text, flags=re.MULTILINE)
        if m:
            title = m.group(1).strip()
        items.append({'path': path.as_posix(), 'title': title})
    return items


def continuity_trigger(message: str, active_tasks: list[dict[str, Any]]) -> dict[str, Any]:
    msg = (message or '').strip().lower()
    if not active_tasks:
        return {'shouldTrigger': False, 'reason': 'no_active_task', 'activeTaskCount': 0}

    short_resume_queries = {
        '下一步', '下一步是什么', '关键决定', '关键结论', '做到哪了', '做到哪一步了', '现在做到哪了', '现在做到哪一步了',
        '继续', '接着做', '接着', '现在呢', '然后呢',
    }
    continuity_markers = ['继续昨天', '继续', '接着', '主线', '做到哪', '下一步', '关键决定', '关键结论', '当前状态', '进展']

    exact_short = msg in short_resume_queries
    marker_hit = any(marker in msg for marker in continuity_markers)

    if len(active_tasks) == 1 and (exact_short or marker_hit):
        return {
            'shouldTrigger': True,
            'reason': 'single_active_task_continuity',
            'activeTaskCount': 1,
            'taskHints': [active_tasks[0]],
            'confidence': 0.9 if exact_short else 0.8,
        }

    if len(active_tasks) > 1 and (exact_short or marker_hit):
        return {
            'shouldTrigger': True,
            'reason': 'ambiguous_multi_active_task',
            'activeTaskCount': len(active_tasks),
            'taskHints': active_tasks[:5],
            'confidence': 0.55,
            'needsDisambiguation': True,
        }

    return {
        'shouldTrigger': False,
        'reason': 'no_continuity_signal',
        'activeTaskCount': len(active_tasks),
    }
