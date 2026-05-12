# Contributing Guide

Thanks for your interest in contributing to `Wechat_Strava_Uploader`.

## How To Contribute

1. Fork this repository and create a feature branch.
2. Keep changes focused and small when possible.
3. Add or update tests for behavior changes.
4. Run checks locally before opening a PR.
5. Open a Pull Request with clear context and validation notes.

## Local Development

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest -q
```

Run CLI mode:

```bash
python -m src.app.main run
```

Run GUI mode:

```bash
python -m src.app.main gui
```

## Pull Request Checklist

- [ ] The change has a clear user value.
- [ ] Tests pass locally (`pytest -q`).
- [ ] Documentation is updated if behavior changed.
- [ ] No secrets are committed (`.env`, tokens, personal paths).

## Commit Style

Prefer concise, imperative commit messages, for example:

- `feat: add gui token url parser`
- `fix: handle strava poll timeout edge case`
- `docs: update setup steps`

## Reporting Bugs

Use the bug issue template and include:

- Reproduction steps
- Expected behavior
- Actual behavior
- Logs or screenshots
- OS and Python version

## Code of Conduct

By participating, you agree to follow [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md).
