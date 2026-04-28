from pathlib import Path

from continuity_system import continuity_trigger, execute_write_plan, interpret_write_intent, recall_context, run_pipeline


def test_write_intent_defaultize():
    result = interpret_write_intent('以后默认先给结论再展开。')
    assert result['writeTarget'] in {'memory_long', 'rule', 'daily'}


def test_recall_context_basic(tmp_path: Path):
    objects = tmp_path / 'objects.jsonl'
    objects.write_text(
        '{"id":"task:1","kind":"task","status":"active","summary":"继续处理 continuity 系统主线","tags":["continuity"]}\n',
        encoding='utf-8',
    )
    result = recall_context('继续 主线', objects_path=objects, limit=3)
    assert result['item_count'] >= 1


def test_pipeline_trigger_basic(tmp_path: Path):
    objects = tmp_path / 'objects.jsonl'
    objects.write_text(
        '{"id":"task:1","kind":"task","status":"active","summary":"继续处理 continuity 系统主线","tags":["continuity"]}\n',
        encoding='utf-8',
    )
    tasks_dir = tmp_path / 'tasks'
    tasks_dir.mkdir()
    (tasks_dir / 'demo-task.md').write_text('# 任务：主线\n\n- status: active\n', encoding='utf-8')
    result = run_pipeline('下一步', objects_path=objects, tasks_dir=tasks_dir)
    assert result['decision']['shouldRecall'] is True


def test_controlled_write_daily(tmp_path: Path):
    tasks_dir = tmp_path / 'tasks'
    tasks_dir.mkdir()
    daily_path = tmp_path / '2026-04-28.md'
    proposal_path = tmp_path / 'write_proposals.jsonl'
    result = execute_write_plan(
        '先记一个：这一段先作为当前进展。',
        tasks_dir=tasks_dir,
        daily_path=daily_path,
        proposal_path=proposal_path,
        dry_run=False,
    )
    assert isinstance(result['executed'], list)
