from __future__ import annotations

from pathlib import Path
from typing import Any

from .retrieval import read_source_excerpt, top_matches
from .task_constraints import extract_task_constraints

DEFAULT_RULE_BACKGROUND_HINTS = ['默认', '是不是说过', '怎么处理', '怎么做']


def _select_primary(query: str, matches: list[dict[str, Any]], max_primary: int = 2) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    query_text = query.lower()
    primary: list[dict[str, Any]] = []
    remaining: list[dict[str, Any]] = []

    for item in matches:
        reasons = set(item.get('_match_reasons', []))
        tags = set(item.get('tags', []) or [])
        score = float(item.get('_score', 0.0) or 0.0)

        direct_answer_like = any(r in reasons for r in ['exact_summary_match', 'token_overlap', 'task_recall_bias', 'policy_recall_bias'])
        generic_background = ('background' in tags or 'default-policy' in tags) and not direct_answer_like
        if generic_background and any(k in query_text for k in DEFAULT_RULE_BACKGROUND_HINTS) and score < 4.3:
            remaining.append(item)
            continue

        if len(primary) < max_primary:
            primary.append(item)
        else:
            remaining.append(item)

    if not primary and matches:
        primary = matches[:max_primary]
        remaining = matches[max_primary:]
    else:
        for item in matches:
            if item not in primary and item not in remaining:
                remaining.append(item)

    return primary[:max_primary], remaining


def build_bundle(query: str, objects_path: Path, tasks_dir: Path | None = None, limit: int = 5) -> dict[str, Any]:
    matches = top_matches(query, objects_path=objects_path, limit=limit)
    primary, supporting = _select_primary(query, matches, max_primary=2)

    primary_payload = []
    for item in primary:
        payload_item = {
            'id': item.get('id'),
            'kind': item.get('kind'),
            'summary': item.get('summary'),
            'matchReasons': item.get('_match_reasons', []),
            'score': item.get('_score'),
            'sourceExcerpt': read_source_excerpt(item, max_chars=220),
        }
        source = item.get('source') or {}
        rel_path = source.get('path')
        if item.get('kind') == 'task' and tasks_dir is not None and rel_path:
            task_path = tasks_dir / Path(rel_path).name
            payload_item['taskConstraints'] = extract_task_constraints(task_path)
        primary_payload.append(payload_item)

    return {
        'query': query,
        'primary': primary_payload,
        'supporting': [
            {'id': item.get('id'), 'kind': item.get('kind'), 'summary': item.get('summary'), 'score': item.get('_score')}
            for item in supporting
        ],
        'writeBackRecall': {'taskNotes': [], 'dailyAudit': [], 'proposalCandidates': []},
        'writeBackRoles': {'strongSupport': [], 'weakSupport': [], 'roleSignals': {}},
        'canonicalGroups': [],
        'bundleSignals': {
            'hasPrimary': bool(primary),
            'hasSupporting': bool(supporting),
            'canonicalGroupCount': 0,
            'proactiveContinuity': False,
            'hasTaskConstraints': any(bool((p.get('taskConstraints') or {}).get('execution_constraints')) for p in primary_payload if p.get('kind') == 'task'),
            'hasWriteBackRecall': False,
            'hasStrongWriteBackSupport': False,
            'hasWeakWriteBackSupport': False,
        },
    }
