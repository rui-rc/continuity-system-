from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from .proposal_store import append_proposal, proposal_exists
from .task_signals import list_active_tasks
from .write_plan import build_write_action_plan

TASK_NOTES_HEADING = '## Controlled Write Notes'
NEXT_SECTION_RESTARTERS = ('## ', '# ')


def _read_text(path: Path) -> str:
    if not path.exists():
        return ''
    return path.read_text(encoding='utf-8', errors='ignore')


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _safe_snippet(message: str, max_len: int = 120) -> str:
    text = ' '.join((message or '').strip().split())
    return text[:max_len] + ('…' if len(text) > max_len else '')


def _normalize_key(text: str) -> str:
    return ''.join((text or '').lower().split())


def _pick_task_path(tasks_dir: Path) -> Path | None:
    active = list_active_tasks(tasks_dir)
    if len(active) == 1:
        return tasks_dir / Path(active[0]['path']).name
    return None


def _already_contains(path: Path, snippet: str) -> bool:
    return snippet and snippet in _read_text(path)


def _append_daily_block(path: Path, *, timestamp: str, source_text: str, action: str, rationale: list[str]) -> None:
    existing = _read_text(path)
    if existing and not existing.endswith('\n'):
        existing += '\n'
    block = (
        f'- {timestamp} Asia/Shanghai\n'
        f'  - type: controlled-write\n'
        f'  - target: daily\n'
        f'  - sourceText: {source_text}\n'
        f'  - derivedAction: {action}\n'
        f'  - rationale: {", ".join(rationale) if rationale else "n/a"}\n'
    )
    _write_text(path, existing + block)


def _ensure_task_notes_section(text: str) -> str:
    if TASK_NOTES_HEADING in text:
        return text
    if text and not text.endswith('\n'):
        text += '\n'
    return text + f'\n{TASK_NOTES_HEADING}\n\n'


def _find_task_notes_insert_at(text: str) -> int:
    heading_idx = text.find(TASK_NOTES_HEADING)
    if heading_idx == -1:
        return len(text)
    after_heading = heading_idx + len(TASK_NOTES_HEADING)
    remainder = text[after_heading:]
    if remainder.startswith('\n'):
        after_heading += 1
        remainder = text[after_heading:]
    for marker in NEXT_SECTION_RESTARTERS:
        next_idx = remainder.find(f'\n{marker}')
        if next_idx != -1:
            return after_heading + next_idx
    return len(text)


def _append_task_block(path: Path, *, timestamp: str, summary: str, action: str, rationale: list[str]) -> None:
    text = _ensure_task_notes_section(_read_text(path))
    block = (
        f'- {timestamp}\n'
        f'  - source: controlled_write\n'
        f'  - action: {action}\n'
        f'  - scope: task\n'
        f'  - summary: {summary}\n'
        f'  - rationale: {", ".join(rationale) if rationale else "n/a"}\n'
    )
    insert_at = _find_task_notes_insert_at(text)
    prefix = text[:insert_at]
    suffix = text[insert_at:]
    if prefix and not prefix.endswith('\n'):
        prefix += '\n'
    if prefix and not prefix.endswith('\n\n'):
        prefix += '\n'
    new_text = prefix + block
    if suffix and not suffix.startswith('\n'):
        new_text += '\n'
    new_text += suffix
    _write_text(path, new_text)


def execute_write_plan(
    message: str,
    *,
    tasks_dir: Path,
    daily_path: Path,
    proposal_path: Path,
    dry_run: bool = False,
    preview_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    plan = build_write_action_plan(message)
    executed: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    preview_state = preview_state if preview_state is not None else {}
    preview_seen: set[str] = set(preview_state.setdefault('proposalKeys', []))

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
    iso_time = datetime.now().isoformat(timespec='seconds')
    snippet = _safe_snippet(message)
    task_path = _pick_task_path(tasks_dir)

    actions = [plan.get('primaryAction')] + list(plan.get('secondaryActions') or [])
    for action in actions:
        if not action:
            continue
        kind = action.get('action')
        rationale = list(action.get('rationale') or [])

        if kind == 'append_task_note':
            if task_path is None:
                skipped.append({'action': kind, 'reason': 'no_single_active_task_target'})
                continue
            if _already_contains(task_path, snippet):
                skipped.append({'action': kind, 'reason': 'deduplicated', 'path': task_path.as_posix()})
                continue
            if not dry_run:
                _append_task_block(task_path, timestamp=timestamp, summary=snippet, action=kind, rationale=rationale)
            executed.append({'action': kind, 'path': task_path.as_posix(), 'dryRun': dry_run})

        elif kind == 'append_daily_note':
            if _already_contains(daily_path, snippet):
                skipped.append({'action': kind, 'reason': 'deduplicated', 'path': daily_path.as_posix()})
                continue
            if not dry_run:
                _append_daily_block(daily_path, timestamp=timestamp, source_text=message, action=kind, rationale=rationale)
            executed.append({'action': kind, 'path': daily_path.as_posix(), 'dryRun': dry_run})

        elif kind in {'propose_memory_long_entry', 'propose_rule_candidate'}:
            dedupe_key = f"{kind}:{_normalize_key(message)}:{action.get('target')}:{action.get('scope')}"
            if dedupe_key in preview_seen:
                skipped.append({'action': kind, 'reason': 'deduplicated_preview', 'path': proposal_path.as_posix()})
                continue
            preview_seen.add(dedupe_key)
            preview_state['proposalKeys'] = sorted(preview_seen)
            if proposal_exists(dedupe_key, proposal_path):
                skipped.append({'action': kind, 'reason': 'deduplicated_proposal', 'path': proposal_path.as_posix()})
                continue
            proposal = {
                'id': f"proposal:{datetime.now().strftime('%Y%m%d%H%M%S')}:{abs(hash(dedupe_key)) % 1000000}",
                'createdAt': iso_time,
                'lastUpdatedAt': iso_time,
                'sourceText': message,
                'summary': snippet,
                'target': action.get('target'),
                'action': kind,
                'scope': action.get('scope'),
                'durability': action.get('durability'),
                'promotionPolicy': action.get('promotionPolicy'),
                'rationale': rationale,
                'safetyChecks': plan.get('safetyChecks') or [],
                'status': 'proposed',
                'reviewState': 'pending',
                'reviewNotes': [],
                'reviewedAt': None,
                'promotedTo': None,
                'archivedReason': None,
                'dedupeKey': dedupe_key,
            }
            if not dry_run:
                append_proposal(proposal, proposal_path)
            executed.append({'action': kind, 'path': proposal_path.as_posix(), 'dryRun': dry_run, 'proposalId': proposal['id']})
        else:
            skipped.append({'action': kind, 'reason': 'no_write_or_unsupported'})

    return {
        'message': message,
        'plan': plan,
        'executed': executed,
        'skipped': skipped,
        'executorVersion': 'public-v1-controlled-write',
        'dryRun': dry_run,
        'previewState': preview_state,
    }
