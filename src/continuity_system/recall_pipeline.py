from __future__ import annotations

from pathlib import Path
from typing import Any

from .recall_bundle import build_bundle
from .recall_gate import should_recall
from .task_signals import continuity_trigger, list_active_tasks

DEFAULT_RULE_HINTS = ('以后', '默认', '规则', '偏好', '记忆', '是不是都这么做')


def _should_force_recall_from_bundle(message: str, bundle: dict[str, Any]) -> dict[str, Any]:
    query_text = (message or '').strip()
    write_back_roles = bundle.get('writeBackRoles') or {}
    write_back_recall = bundle.get('writeBackRecall') or {}
    role_signals = write_back_roles.get('roleSignals') or {}
    proposal_candidates = list(write_back_recall.get('proposalCandidates') or [])

    if role_signals.get('defaultRuleQuery') and proposal_candidates:
        return {'forceRecall': True, 'reason': 'writeback_default_rule_candidates', 'confidence': 0.72, 'triggerType': 'writeback-default-rule'}

    if any(token in query_text for token in DEFAULT_RULE_HINTS) and proposal_candidates:
        return {'forceRecall': True, 'reason': 'default_rule_candidates_present', 'confidence': 0.68, 'triggerType': 'writeback-default-rule'}

    return {'forceRecall': False, 'reason': 'no_writeback_force_recall', 'confidence': 0.0, 'triggerType': None}


def run_pipeline(message: str, objects_path: Path, tasks_dir: Path | None = None, limit: int = 5) -> dict[str, Any]:
    active_tasks = list_active_tasks(tasks_dir) if tasks_dir is not None else []
    proactive = continuity_trigger(message, active_tasks)
    gate = should_recall(message)
    bundle = build_bundle(message, objects_path=objects_path, tasks_dir=tasks_dir, limit=limit)
    writeback_override = _should_force_recall_from_bundle(message, bundle)

    if not gate['shouldRecall'] and not proactive.get('shouldTrigger') and not writeback_override.get('forceRecall'):
        return {
            'message': message,
            'recall': None,
            'decision': {
                'shouldRecall': False,
                'reason': 'gate_rejected',
                'confidence': gate['confidence'],
                'proactive': proactive,
                'writeBackOverride': writeback_override,
            },
        }

    decision_reason = 'gate_triggered'
    confidence = float(gate.get('confidence') or 0.0)
    trigger_types = list(gate.get('triggerTypes') or [])

    if proactive.get('shouldTrigger'):
        decision_reason = proactive.get('reason', 'continuity_triggered')
        confidence = max(confidence, float(proactive.get('confidence') or 0.0))
        if 'continuity' not in trigger_types:
            trigger_types.append('continuity')

    if writeback_override.get('forceRecall'):
        decision_reason = writeback_override.get('reason') or decision_reason
        confidence = max(confidence, float(writeback_override.get('confidence') or 0.0))
        trigger_type = writeback_override.get('triggerType')
        if trigger_type and trigger_type not in trigger_types:
            trigger_types.append(trigger_type)

    return {
        'message': message,
        'decision': {
            'shouldRecall': True,
            'reason': decision_reason,
            'confidence': round(confidence, 2),
            'triggerTypes': trigger_types,
            'proactive': proactive,
            'writeBackOverride': writeback_override,
            'writeBackRoleSignals': (bundle.get('writeBackRoles') or {}).get('roleSignals') or {},
            'bundleSignals': bundle.get('bundleSignals') or {},
        },
        'recall': bundle,
    }
