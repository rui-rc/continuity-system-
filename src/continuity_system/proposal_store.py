from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

ACTIVE_STATUSES = {'proposed', 'reviewing', 'pending'}

STATUS_TRANSITIONS: dict[str, set[str]] = {
    'proposed': {'reviewing', 'rejected', 'archived'},
    'reviewing': {'accepted', 'rejected', 'archived'},
    'accepted': {'promoted', 'archived'},
    'rejected': {'archived'},
    'promoted': set(),
    'archived': set(),
}

REVIEW_STATE_TRANSITIONS: dict[str, set[str]] = {
    'pending': {'in_review', 'declined'},
    'in_review': {'approved', 'declined'},
    'approved': set(),
    'declined': set(),
}


def read_proposals(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            continue
    return rows


def proposal_exists(dedupe_key: str, path: Path) -> bool:
    for row in read_proposals(path):
        if str(row.get('dedupeKey') or '') == dedupe_key and str(row.get('status') or '') in ACTIVE_STATUSES:
            return True
    return False


def append_proposal(proposal: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding='utf-8', errors='ignore') if path.exists() else ''
    if existing and not existing.endswith('\n'):
        existing += '\n'
    existing += json.dumps(proposal, ensure_ascii=False) + '\n'
    path.write_text(existing, encoding='utf-8')


def _validate_transition(current: str, next_status: str, graph: dict[str, set[str]], kind: str) -> None:
    if current == next_status:
        return
    allowed = graph.get(current, set())
    if next_status not in allowed:
        raise ValueError(f'invalid_{kind}_transition:{current}->{next_status}')


def update_proposal_status(
    proposal_id: str,
    *,
    status: str,
    review_state: str,
    path: Path,
    review_note: str | None = None,
    promoted_to: str | None = None,
    archived_reason: str | None = None,
) -> dict[str, Any] | None:
    rows = read_proposals(path)
    if not rows:
        return None

    now = datetime.now().isoformat(timespec='seconds')
    updated: dict[str, Any] | None = None
    for row in rows:
        if str(row.get('id') or '') != proposal_id:
            continue

        current_status = str(row.get('status') or 'proposed')
        current_review_state = str(row.get('reviewState') or 'pending')
        _validate_transition(current_status, status, STATUS_TRANSITIONS, 'status')
        _validate_transition(current_review_state, review_state, REVIEW_STATE_TRANSITIONS, 'review_state')

        row['status'] = status
        row['reviewState'] = review_state
        row['lastUpdatedAt'] = now
        if review_note is not None:
            notes = list(row.get('reviewNotes') or [])
            notes.append(review_note)
            row['reviewNotes'] = notes
        if review_state in {'approved', 'declined'}:
            row['reviewedAt'] = now
        if promoted_to is not None:
            row['promotedTo'] = promoted_to
        if archived_reason is not None:
            row['archivedReason'] = archived_reason
        updated = dict(row)
        break

    if updated is None:
        return None

    serialized = '\n'.join(json.dumps(row, ensure_ascii=False) for row in rows) + '\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(serialized, encoding='utf-8')
    return updated
