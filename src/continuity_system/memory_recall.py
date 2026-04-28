from __future__ import annotations

from pathlib import Path
from typing import Any

from .retrieval import top_matches


def recall_context(query: str, objects_path: Path, limit: int = 3) -> dict[str, Any]:
    items = top_matches(query, objects_path=objects_path, limit=limit)
    compact_items: list[dict[str, Any]] = []
    primary_kind = None
    primary_reason = None

    for idx, item in enumerate(items):
        compact: dict[str, Any] = {
            'id': item.get('id'),
            'kind': item.get('kind'),
            'summary': item.get('summary'),
            'match_reason': ','.join(item.get('_match_reasons') or []),
            'archived': bool(item.get('archived', False)),
            'score': item.get('_score'),
        }
        if idx == 0:
            primary_kind = item.get('kind')
            primary_reason = compact['match_reason']
        compact_items.append(compact)

    return {
        'query': query,
        'primary_kind': primary_kind,
        'primary_reason': primary_reason,
        'item_count': len(compact_items),
        'governance_signal': False,
        'items': compact_items,
    }
