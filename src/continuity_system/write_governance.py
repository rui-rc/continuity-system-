from __future__ import annotations

from typing import Any


def _contains_any(text: str, keywords: list[str]) -> bool:
    return any(k in text for k in keywords)


def interpret_write_intent(message: str) -> dict[str, Any]:
    msg = (message or '').strip().lower()

    signals = {
        'remember': _contains_any(msg, ['记住', '记一下', '存到记忆', '存起来', '记下来']),
        'defaultize': _contains_any(msg, ['以后都这么做', '以后默认', '默认都按', '以后按这个']),
        'task_only': _contains_any(msg, ['当前任务', '这个任务里', '这条主线', '这个项目里']),
        'explicit_not_long_term': _contains_any(msg, ['别长期记', '先别长期记', '不要长期记', '不要扩成通用规则']),
        'temporary_log_only': _contains_any(msg, ['先记一个', '先存一个', '这次先这样']),
        'rule_like': _contains_any(msg, ['以后遇到', '应该', '必须', '流程', '规则']),
        'preference_like': _contains_any(msg, ['我偏好', '我喜欢', '默认', '长期', '以后都', '习惯']),
        'context_like': _contains_any(msg, ['上下文', '做到这里', '暂停点', '接着做', '当前进展']),
    }

    decision: dict[str, Any] = {
        'writeIntent': 'remember' if signals['remember'] else 'none',
        'writeTarget': 'none',
        'scope': 'task',
        'durability': 'daily',
        'needsConfirmation': False,
        'promotionPolicy': 'none',
        'conflictPolicy': 'prefer_narrower_scope',
        'rationale': [],
        'sourceSignals': [k for k, v in signals.items() if v],
    }

    if signals['task_only'] and signals['explicit_not_long_term']:
        decision.update({'writeIntent': 'taskify', 'writeTarget': 'task', 'scope': 'task', 'durability': 'session_bridge', 'promotionPolicy': 'none'})
        decision['rationale'].append('task_scoped_do_not_promote')
        return decision

    if not signals['remember'] and not signals['defaultize']:
        if signals['task_only']:
            decision.update({'writeIntent': 'taskify', 'writeTarget': 'task', 'scope': 'task', 'durability': 'session_bridge', 'promotionPolicy': 'none'})
            decision['rationale'].append('implicit_task_scoped_instruction')
            return decision
        decision['writeIntent'] = 'none'
        decision['rationale'].append('no_write_signal')
        return decision

    if signals['explicit_not_long_term']:
        decision.update({'writeIntent': 'log_only', 'writeTarget': 'daily', 'scope': 'day', 'durability': 'daily', 'promotionPolicy': 'none'})
        decision['rationale'].append('explicit_not_long_term')
        return decision

    if signals['temporary_log_only'] and not signals['defaultize'] and not signals['task_only']:
        decision.update({'writeIntent': 'log_only', 'writeTarget': 'daily', 'scope': 'day', 'durability': 'daily', 'promotionPolicy': 'none'})
        decision['rationale'].append('temporary_log_only')
        return decision

    if signals['task_only'] and (signals['defaultize'] or signals['context_like'] or signals['remember']):
        decision.update({'writeIntent': 'taskify', 'writeTarget': 'task', 'scope': 'task', 'durability': 'session_bridge', 'promotionPolicy': 'none'})
        decision['rationale'].append('task_scoped_instruction')
        return decision

    if signals['context_like'] and not signals['preference_like'] and not signals['rule_like']:
        decision.update({'writeIntent': 'store', 'writeTarget': 'daily', 'scope': 'day', 'durability': 'daily', 'promotionPolicy': 'none'})
        decision['rationale'].append('context_pause_or_progress')
        return decision

    if signals['defaultize'] and signals['preference_like'] and not signals['rule_like']:
        decision.update({'writeIntent': 'defaultize', 'writeTarget': 'memory_long', 'scope': 'cross_task', 'durability': 'permanent', 'promotionPolicy': 'direct'})
        decision['rationale'].append('cross_task_preference')
        return decision

    if signals['defaultize'] and signals['rule_like']:
        decision.update({'writeIntent': 'ruleize', 'writeTarget': 'rule', 'scope': 'global', 'durability': 'permanent', 'promotionPolicy': 'candidate_then_promote'})
        decision['rationale'].append('behavior_rule_candidate')
        return decision

    decision.update({'writeIntent': 'store', 'writeTarget': 'daily', 'scope': 'day', 'durability': '30d', 'promotionPolicy': 'none'})
    decision['rationale'].append('fallback_to_daily')
    return decision
