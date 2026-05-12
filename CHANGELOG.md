# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog, and this project follows Semantic Versioning.

## [Unreleased]

### Added
- Placeholder for upcoming changes.

## [1.2.0] - 2026-05-12

### Added
- GUI mode (`python -m src.app.main gui`).
- Config editing in GUI for Strava and runtime settings.
- One-click auth page open and code-to-token flow.
- Real-time log panel and start/stop controls.

### Changed
- Upload service lifecycle supports controlled start/stop for GUI integration.
- Authorization UX improved with clearer guidance and URL/code parsing.

## [1.1.0] - 2026-05-12

### Added
- Refresh token auto-renew for expiring access tokens.
- Upload status polling after creating upload tasks.
- `doctor` command for environment and API connectivity diagnostics.

### Changed
- Better auth error handling and actionable re-authorization hints.

## [1.0.0] - 2026-05-12

### Added
- Modularized project structure under `src/app`.
- Externalized configuration via `.env`.
- Folder watcher + dedup + Strava upload workflow.
- Initial test suite.
