# Modern Python CI with Code Coverage (2025)

Source: Daniel Nouri, "Modern Python CI with Coverage in 2025" (danielnouri.org, Nov 2025)

## Core Toolchain

| Tool | Purpose | Key Benefit |
|------|---------|-------------|
| `py-cov-action` (paambaati) | GitHub-native coverage reporting | Posts PR comments with coverage changes, generates badges, line-by-line annotations. No external service needed. |
| `pytest-xdist` | Parallel test execution | `-n auto` spawns one worker per CPU core, drastically reducing runtime. |
| `uv` | Package & environment management | 10-100× faster than pip; replaces pip, pip-tools, virtualenv, pyenv. Uses `uv.lock` for deterministic builds. |

## Essential Configuration

### pyproject.toml — dev deps
```toml
[project.optional-dependencies]
dev = [
    "pytest",
    "pytest-asyncio",
    "pytest-cov>=6.0.0",
    "pytest-xdist",
    "ruff",
]
```

### pyproject.toml — coverage config
```toml
[tool.coverage.run]
relative_files = true          # Critical: matches GitHub's path structure
source = ["src"]

[tool.coverage.report]
fail_under = 80                # Adjust per project
show_missing = true
skip_covered = true
```

### ci.yml — test job (minimal)
```yaml
test:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v5
      with:
        python-version: "3.11"
    - run: pip install -e '.[dev]'
    - run: pytest -n auto --cov --cov-report=xml --cov-report=html --cov-report=term
    - uses: actions/upload-artifact@v4
      if: always()
      with:
        name: coverage-report
        path: |
          .coverage
          coverage.xml
          htmlcov/
        include-hidden-files: true   # Critical: .coverage is hidden
```

### py-cov-action — PR comment (add after test job)
```yaml
- uses: paambaati/codeclimate-action@v8
  env:
    CODECLIMATE_REPO_TOKEN: ${{ secrets.CODECLIMATE_REPO_TOKEN }}
  with:
    coverageCommand: echo "coverage collected"
```

Or use `py-cov-action` directly for GitHub-native comments without Code Climate token.

## Six Critical Gotchas

1. **`coverage run -m pytest` + xdist = 0% coverage.** Use `pytest --cov` instead — it has proper xdist integration.
2. **Missing `relative_files = true`.** Coverage.py defaults to absolute paths (`/home/runner/work/...`) that don't match GitHub's structure → shows 0%.
3. **Hidden files excluded from artifacts.** `upload-artifact@v4` excludes dotfiles by default. Must add `include-hidden-files: true`.
4. **Fork PRs can't post comments.** Fork PRs run with read-only `GITHUB_TOKEN`. Use the two-workflow pattern (`ci.yml` + `post-coverage-comment.yml` triggered by `workflow_run`).
5. **Missing `pytest-cov` plugin.** `pytest: error: unrecognized arguments: --cov`. Add to dev deps.
6. **E2E tests with subprocesses contribute 0% coverage.** Coverage.py in parent process cannot measure child processes. Set `COVERAGE_PROCESS_START` and invoke via `coverage run -m` (or consider if E2E tests should count toward coverage at all).

## Two-Workflow Pattern for Fork PRs

```yaml
# .github/workflows/post-coverage-comment.yml
on:
  workflow_run:
    workflows: ["CI"]
    types: [completed]
```

The `ci.yml` saves the coverage comment to an artifact. The `post-coverage-comment.yml` (triggered by `workflow_run`) reads it and posts. This bypasses the fork PR token restriction.
