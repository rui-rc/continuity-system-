from __future__ import annotations

from typing import Any

from .write_governance import interpret_write_intent


def plan_write_targets(message: str) -> dict[str, Any]:
    primary = interpret_write_intent(message)
    msg = (message or '').strip().lower()

    plan: dict[str, Any] = {
        'message': message,
        'primaryDecision': primary,
        'secondaryDecisions': [],
        'splitRequired': False,
        'conflictSummary': [],
        'plannerVersion': 'public-v1',
    }

    is_task_scoped = any(k in msg for k in ['当前任务', '这个任务里', '这条主线', '这个项目里'])
    is_context_or_pause = any(k in msg for k in ['上下文', '做到这里', '暂停', '回头接着', '继续开发', '当前进展'])
    is_rule_like = any(k in msg for k in ['以后遇到', '应该', '必须', '流程', '规则'])
    is_preference_like = any(k in msg for k in ['默认', '长期', '偏好', '习惯', '都按'])
    says_store = any(k in msg for k in ['记住', '记一下', '存到记忆', '存起来', '记下来'])
    says_not_long_term = any(k in msg for k in ['别长期记', '先别长期记', '不要长期记', '不要扩成通用规则', '只是当前'])

    if primary.get('writeTarget') == 'task' and is_context_or_pause:
        plan['splitRequired'] = True
        plan['secondaryDecisions'].append({
            'writeIntent': 'log_only', 'writeTarget': 'daily', 'scope': 'day', 'durability': 'daily',
            'needsConfirmation': False, 'promotionPolicy': 'none', 'conflictPolicy': 'merge_if_same_scope',
            'rationale': ['task_state_should_leave_daily_audit_trail'], 'sourceSignals': ['task_scoped', 'context_pause'],
        })
        plan['conflictSummary'].append('task_and_daily_dual_write')

    if primary.get('writeTarget') == 'memory_long' and is_rule_like:
        plan['splitRequired'] = True
        plan['secondaryDecisions'].append({
            'writeIntent': 'ruleize', 'writeTarget': 'rule', 'scope': 'global', 'durability': 'permanent',
            'needsConfirmation': False, 'promotionPolicy': 'candidate_then_promote', 'conflictPolicy': 'prefer_narrower_scope',
            'rationale': ['preference_statement_contains_behavior_rule_component'], 'sourceSignals': ['memory_long', 'rule_like'],
        })
        plan['conflictSummary'].append('memory_and_rule_split')

    if says_store and is_task_scoped and says_not_long_term:
        plan['splitRequired'] = True
        plan['secondaryDecisions'].append({
            'writeIntent': 'log_only', 'writeTarget': 'daily', 'scope': 'day', 'durability': 'daily',
            'needsConfirmation': False, 'promotionPolicy': 'none', 'conflictPolicy': 'merge_if_same_scope',
            'rationale': ['narrow_scope_instruction_should_not_be_lost_from_daily_log'], 'sourceSignals': ['task_only', 'not_long_term', 'remember'],
        })
        if 'task_and_daily_dual_write' not in plan['conflictSummary']:
            plan['conflictSummary'].append('task_and_daily_dual_write')

    if not plan['secondaryDecisions']:
        plan['splitRequired'] = False

    return plan


TARGET_ACTION_MAP = {
    'task': 'append_task_note',
    'daily': 'append_daily_note',
    'memory_long': 'propose_memory_long_entry',
    'rule': 'propose_rule_candidate',
    'archive': 'archive_only',
    'none': 'no_write',
}


def _to_action(decision: dict[str, Any]) -> dict[str, Any]:
    target = str(decision.get('writeTarget') or 'none')
    return {
        'action': TARGET_ACTION_MAP.get(target, 'no_write'),
        'target': target,
        'scope': decision.get('scope'),
        'durability': decision.get('durability'),
        'promotionPolicy': decision.get('promotionPolicy'),
        'needsConfirmation': decision.get('needsConfirmation', False),
        'rationale': decision.get('rationale') or [],
    }


def build_write_action_plan(message: str) -> dict[str, Any]:
    plan = plan_write_targets(message)
    primary = plan.get('primaryDecision') or {}
    secondary = plan.get('secondaryDecisions') or []

    payload: dict[str, Any] = {
        'message': message,
        'plannerVersion': plan.get('plannerVersion', 'public-v1'),
        'executionReady': True,
        'primaryAction': _to_action(primary),
        'secondaryActions': [_to_action(item) for item in secondary],
        'splitRequired': bool(plan.get('splitRequired')),
        'conflictSummary': plan.get('conflictSummary') or [],
        'safetyChecks': [],
    }

    for action in [payload['primaryAction'], *payload['secondaryActions']]:
        if action['target'] in {'memory_long', 'rule'} and action.get('promotionPolicy') == 'direct':
            payload['safetyChecks'].append('verify_cross_task_intent')
        if action['target'] == 'rule':
            payload['safetyChecks'].append('prefer_candidate_over_direct_rule_write')
        if action['target'] == 'task' and 'task_and_daily_dual_write' in payload['conflictSummary']:
            payload['safetyChecks'].append('keep_task_and_daily_roles_separate')

    payload['safetyChecks'] = list(dict.fromkeys(payload['safetyChecks']))
    return payload
