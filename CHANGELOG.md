# Changelog

All notable changes to this project are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.5.0] - 2026-12-03

### Added
- **Thread-safety**: singleton creation now uses double-checked locking guarded by a per-scope
  `threading.RLock`. The read/hot path stays lock-free; only the first creation of a given
  singleton acquires the lock. This makes `OnlyOne` correct under the free-threaded / no-GIL
  CPython builds (PEP 703, `python3.13t` / `python3.14t`).
- **Typing**: `OnlyOne.__call__` is typed `type[T] -> type[T]` and the package ships a `py.typed`
  marker (PEP 561), so decorated classes keep their type, `isinstance` and IDE autocomplete.
- `tests/test_concurrency.py` (barrier-based single-instance/single-`__init__` proof) and
  `tests/hash/test_property.py` (Hypothesis properties).
- `loadtest/run.py` smoke/throughput harness.

### Changed
- **Build/tooling migrated to the stack's enterprise standard**: Poetry → **uv + hatchling**
  (PEP 621), black + pylint → **ruff** (lint + format), added **mypy** and **Hypothesis**.
- Minimum Python raised to **3.11** (was 3.8); CI matrix covers 3.11–3.14 plus free-threaded
  **3.14t**, with an 85% coverage gate and PyPI Trusted Publishing (OIDC). (3.13t is excluded —
  PyO3/Hypothesis have no free-threaded support below 3.14.)
- `__init__` type hints corrected to `bool | None` / `int | None`; the swapped
  `by_args_hash`/`ttl` docstrings were fixed.

### Fixed
- **kwargs hash collision**: `hash_generator` now includes kwargs **keys**, not only values, so
  `f(a=1)` and `f(b=1)` no longer collapse into the same singleton.
- The non-`by_args_hash` path no longer computes an unused args hash on every construction.
- TTL expiry no longer performs a check-then-`del` that could race under free-threading.

> ⚠️ `meeseeks-singleton` is a runtime dependency of `romeways` and `x-raptor`, which pin `<0.5`.
> Consuming `0.5.0` requires bumping those constraints to `<0.6` and re-locking.
