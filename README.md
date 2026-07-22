# 记忆写入&治理&提权系统 for长期协作agent

A public, cleaned version of a context continuity and memory recall system developed inside a private OpenClaw workspace.

## What this repository is

This project packages the publishable core of a larger personal system for:
- task continuity across sessions
- lightweight memory recall for prior decisions, rules, and preferences
- governed write-back into different memory layers
- safer promotion from transient notes to durable rules or long-term memory

This public repository is assembled from the **latest local implementation**, not from older exported snapshots.

## What is intentionally excluded

This repository does **not** include:
- real personal memory files
- user profile files or private tool notes
- local runtime logs and shadow logs
- private tasks, research material, and temporary outputs
- absolute local machine paths
- account/channel/provider secrets or operational details
- environment-specific OpenClaw wiring that depends on the original private workspace

## Repository structure

- `src/continuity_system/`
  - minimal reusable public core
  - recall gate, recall pipeline, retrieval, task signals, and governed write flow
- `docs/`
  - publishing decisions and assembly status
- `examples/`
  - safe demo objects, tasks, and proposal records
- `tests/`
  - lightweight tests for public behavior

## Core ideas

### 1. Continuity is not the same as generic memory
The system separates:
- active task continuation
- recent context support
- durable preference memory
- rule candidates pending promotion

That separation prevents long-term memory pollution and reduces accidental over-generalization.

### 2. Recall should be gated
Not every message should trigger retrieval. The public core includes a simple recall gate that turns on recall mainly for:
- prior-history questions
- default/preference questions
- workflow/rule questions
- safety-sensitive questions
- task-progress questions

### 3. Write-back should be governed
The system does not treat every “remember this” as an automatic long-term write.
Instead it distinguishes between:
- task-scoped notes
- daily logs
- long-term memory proposals
- rule candidates

This makes promotion explicit and reviewable.

### 4. Public version favors clarity over private completeness
The original workspace contains more runtime glue, experiments, and integration layers. This repository deliberately keeps the smallest public-safe subset that still explains the architecture and demonstrates the mechanics.

## Quick start

### Install

```bash
pip install -e .
```

### Run tests

```bash
pytest
```

### Example usage

```python
from pathlib import Path
from continuity_system import run_pipeline, recall_context, interpret_write_intent

objects = Path('examples/objects.example.jsonl')
result = recall_context('默认 法律 语境', objects_path=objects)
print(result)
```

## Design status

This repository is an extracted public subset, not a full productized distribution.
The private working system remains ahead in some areas, but anything published here is selected from the live local source of truth rather than old zip exports.

## License

TBD
