from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_objects(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    items: list[dict[str, Any]] = []
    for line in path.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            items.append(json.loads(line))
        except Exception:
            continue
    return items


def _score(query: str, item: dict[str, Any]) -> tuple[float, list[str]]:
    q = (query or '').lower().strip()
    summary = str(item.get('summary') or '')
    text = ' '.join([summary, ' '.join(item.get('tags') or []), str(item.get('kind') or ''), str(item.get('status') or '')]).lower()
    score = 0.0
    reasons: list[str] = []

    if q and q in summary.lower():
        score += 6.0
        reasons.append('exact_summary_match')
    token_hits = 0
    for token in q.split():
        if len(token) < 2:
            continue
        if token in text:
            token_hits += 1
    if token_hits:
        score += token_hits * 0.8
        reasons.append('token_overlap')

    kind = str(item.get('kind') or '')
    status = str(item.get('status') or '')
    if any(k in q for k in ['继续', '下一步', '进展', '做到哪']) and kind == 'task':
        score += 2.2
        reasons.append('task_recall_bias')
    if any(k in q for k in ['默认', '偏好', '规则']) and kind in {'memory_long', 'rule'}:
        score += 1.8
        reasons.append('policy_recall_bias')
    if status == 'active':
        score += 0.4
        reasons.append('active_bias')
    return score, reasons


def top_matches(query: str, objects_path: Path, limit: int = 5) -> list[dict[str, Any]]:
    matches: list[dict[str, Any]] = []
    for obj in load_objects(objects_path):
        score, reasons = _score(query, obj)
        if score <= 0:
            continue
        item = dict(obj)
        item['_score'] = round(score, 3)
        item['_match_reasons'] = reasons
        matches.append(item)
    matches.sort(key=lambda x: float(x.get('_score') or 0.0), reverse=True)
    return matches[:limit]


def read_source_excerpt(item: dict[str, Any], max_chars: int = 220) -> str:
    summary = str(item.get('summary') or '')
    return summary[:max_chars]
