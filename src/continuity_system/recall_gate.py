from __future__ import annotations

TRIGGERS = {
    'history': ['之前', '上次', '历史', '记得', '是不是说过', '还记得'],
    'default': ['默认', '偏好', '通常', '一般', '按哪个', '怎么做'],
    'workflow': ['步骤', '方案', '怎么处理', '怎么做', '先做什么', '配置', '改配置', '规则'],
    'safety': ['敏感', 'token', 'secret', '凭证', '确认', '能不能发'],
    'task': ['任务', '进展', '做到哪', 'archive', '项目'],
}


def should_recall(message: str) -> dict[str, object]:
    lowered = (message or '').lower().strip()
    hits: list[str] = []
    for name, keywords in TRIGGERS.items():
        if any(k in lowered for k in keywords):
            hits.append(name)
    confidence = 0.0
    if hits:
        confidence = min(0.95, 0.35 + 0.15 * len(hits))
    return {
        'message': message,
        'shouldRecall': bool(hits),
        'triggerTypes': hits,
        'confidence': round(confidence, 2),
    }
