# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Meeseeks is a tiny library whose whole job is one thing: turn a class into a **singleton** via
a decorator, `@meeseeks.OnlyOne`. You can scope it two ways — a **global** singleton per class,
or a **specialized** scope by keeping your own `OnlyOne()` instance and decorating with it. Two
options tune behaviour: `by_args_hash` (one instance per args+kwargs hash) and `ttl` (seconds a
reference lives, re-validated lazily on the next construction).

The implementation rewrites the decorated class's `__new__` to intercept construction and
returns the **same real class** (so `isinstance`, subclassing and IDE typing keep working — a
deliberate advantage over decorators that wrap the class in a function). It is **thread-safe**
and therefore correct under the free-threaded / no-GIL CPython builds (PEP 703).

## Commands

Project uses **uv** (not Poetry). Build backend is **hatchling**. `pyproject.toml` is PEP 621
(`[project]`). Distribution name is `meeseeks-singleton`; import name is `meeseeks`.

```bash
# Install/sync all deps (creates .venv, includes dev group via default-groups = "all")
uv sync --dev

# Run tests (coverage configured in pyproject addopts)
uv run pytest

# Run a single test
uv run pytest tests/test_concurrency.py::test_simple_singleton_is_unique_under_threads

# Lint / format / type check (what CI runs)
uv run ruff check .          # add --fix to autofix
uv run ruff format --check . # drop --check to format in place
uv run mypy meeseeks/

# Build wheel + sdist
uv build

# Pre-commit hooks (ruff + ruff-format + mypy + pytest)
uv run pre-commit run --all-files

# Load/smoke harness (non-blocking in CI)
uv run python loadtest/run.py smoke
uv run python loadtest/run.py throughput --threads 8
```

CI (`.github/workflows/ci.yml`): a lint job (ruff + ruff-format + mypy) plus a test matrix on
Python **3.11 / 3.12 / 3.13 / 3.14** and the **free-threaded build 3.14t**, with an 85%
coverage gate and Codecov upload via OIDC. (3.13t is excluded: PyO3 — and thus the Hypothesis
dev dependency — has no free-threaded support below 3.14, so the toolchain won't install there.) Publishing (`.github/workflows/publish.yml`) fires on
`v*` tags and uses PyPI **Trusted Publishing (OIDC)** — no API token.

## Releasing

Bump `version` in `pyproject.toml`, then push a `v<ver>` tag (e.g. `v0.5.0`); `publish.yml`
builds with uv and publishes via Trusted Publishing. One-time on the hosting side: configure the
PyPI Trusted Publisher (repo + `publish.yml` + environment `pypi`) and create the matching GitHub
environment.

> ⚠️ `meeseeks-singleton` is a runtime dependency of `romeways` and `x-raptor`, which currently
> pin `<0.5`. Releasing `0.5.0` requires bumping those pins to `<0.6` and re-locking.

## Architecture

### Public API (`meeseeks/__init__.py` → `meeseeks/iam.py`)

- **`OnlyOne(by_args_hash=None, ttl=None)`**: construct a decorator with its own independent
  scope. `_validate_config` coerces `None` to defaults (`by_args_hash=False`, `ttl=0`) and
  raises `TypeError` on wrong types. Typed as `type[T] -> type[T]` so the decorated class keeps
  its type.
- **`clean_references()`**: drop all stored instances for that scope (the reset hook for tests).

### Core (`meeseeks/iam.py`)

- `__call__` captures the class's `__init__`, installs a closure `__new__`, and `del`s the
  class's `__init__` when it is user-defined (so a cache hit never re-initializes — Python's
  post-`__new__` `__init__` call then resolves to the no-op `object.__init__`).
- **Thread-safety = double-checked locking** on a per-scope `threading.RLock` (in `__slots__`):
  the read/hot path is **lock-free** (atomic `dict.get`); only a miss takes the lock, re-checks,
  then creates + stores + runs the user `__init__` while holding it. `RLock` (not `Lock`) because
  a user `__init__` may re-enter construction of the same class.
- TTL expiry is a **pure read** returning a miss on the fast path; the locked slow path overwrites
  the stale entry (no `del`-under-race).
- Two stores: `_singletons` (simple, keyed by class) and `_singletons_by_args` (nested, keyed by
  class then args-hash). `hash_generator` is only computed in the `by_args_hash` path.

### Args hashing (`meeseeks/src/hash/args_and_kwargs_hash.py`)

`hash_generator(*args, **kwargs)` hashes a tuple of positional args plus **(key, value)** pairs
of kwargs sorted by key — so kwargs order is irrelevant but keys matter (`f(a=1) != f(b=1)`).
Unhashable values fall back to `str()` (documented collision caveat).

### Not in scope (by design — "simplicity always")

No per-event-loop/`contextvars` scopes, no `WeakValueDictionary` storage, no extra reset APIs.
These are possible future additions; keep the surface minimal.

### Key patterns

- State lives on the `OnlyOne` instance, not globally; a specialized scope is just a separate
  `OnlyOne()`.
- Tests mirror the two risk areas: `tests/test_concurrency.py` proves single-instance/single-init
  under a thread `Barrier` (this is the no-GIL guard, exercised on the `t` matrix rows), and
  `tests/hash/test_property.py` checks hash determinism / order-independence via Hypothesis.
