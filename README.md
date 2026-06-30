# neuroslick-skills

A collection of skills enabling LLM agents to operate complex deterministic automata with hard
gates. Structured as a Claude Code plugin so it can host many skills over time, in the spirit of
[superpowers](https://github.com/obra/superpowers) and
[frontend-slides](https://github.com/zarazhangrui/frontend-slides).

## Skills

| Skill | Description |
|---|---|
| [`zeroshot`](skills/zeroshot/SKILL.md) | Orchestrates a multi-agent (planner → implementer → validator) coding workflow via the [zeroshot](https://github.com/the-open-engine/zeroshot) CLI, launched and monitored from inside a [hermes](https://github.com/NousResearch/hermes-agent) agent session. |

## Testing

Each skill has its own test suite under `tests/<skill-name>/`:

```bash
pip install -r tests/zeroshot/requirements.txt

# Unit tests — pure SKILL.md content checks, no external dependencies
pytest tests/zeroshot/unit/ -v

# Integration tests — docker-run a real hermes container against a live provider
# (Anthropic API or local LM Studio). Requires Docker and ANTHROPIC_API_KEY.
pytest tests/zeroshot/integration/ -v
```

## Installing a skill

Skills here are hermes-flavored `SKILL.md` files. Install one into a running hermes agent with:

```bash
hermes skills install <path-or-url-to-skill-dir>
```
