# meeseeks-singleton

![Alt text](https://ih1.redbubble.net/image.1140492877.4744/mp,504x516,gloss,f8f8f8,t-pad,600x600,f8f8f8.jpg "Title")

By CenturyBoys

Did you need help? Call meeseeks from a single box from anywhere.

`meeseeks` is a single class decorator to do singletons. It gives you a global singleton scope
or a specialized one, with a couple of options for extra flexibility.

It is **thread-safe** (safe under the free-threaded / no-GIL CPython builds, PEP 703),
**async-safe**, **fully typed** (ships `py.typed`), and keeps your class a *real class* — so
`isinstance`, subclassing and IDE autocomplete all keep working.

## Install

Requires **Python 3.11+**.

```bash
uv add meeseeks-singleton
# or
pip install meeseeks-singleton
```

## Scopes

Each class decorated with `@meeseeks.OnlyOne()` gets its own specialized scope. Alternatively,
create an `OnlyOne()` instance yourself and reuse it to share one scope across several classes.

### Specialized

```python
import meeseeks

@meeseeks.OnlyOne()
class A:
    def __init__(self, a):
        pass

a1a = A(10)
a1b = A(10)
a1c = A(20)

assert a1a is a1b is a1c
```

or

```python
import meeseeks

only_one = meeseeks.OnlyOne()

@only_one
class A:
    def __init__(self, a):
        pass

a1a = A(10)
a1b = A(10)
a1c = A(20)

assert a1a is a1b is a1c
```

Here we register the class reference in the `meeseeks` instance scope.

## Configuration

Two options:

- `ttl: int` (time to live, in seconds). A value greater than `0` gives the singleton reference a
  lifetime. Note: expiry is validated only when you create a new instance of the registered class,
  _i.e._ your object stays in memory until the next construction (default `0`).
- `by_args_hash: bool`. When `True`, a separate singleton reference is created per args + kwargs
  hash. The kwargs' order has no influence, but the kwargs' **keys do** (`A(a=1)` and `A(b=1)` are
  different). Unhashable arguments fall back to their `str()` representation (default `False`).

### TTL

```python
import meeseeks
import time

@meeseeks.OnlyOne(ttl=1)
class A:
    def __init__(self, *args, **kwargs):
        pass

a1a = A(1, var_a="a")
a1b = A(1, var_a="a")

time.sleep(1)

a1c = A(1, var_a="a")

assert a1a is a1b
assert a1b is not a1c
```

We set `ttl` to `1` second: the first two calls return the same object; after 1 second the next
call returns a fresh object.

### BY_ARGS_HASH

```python
import meeseeks

@meeseeks.OnlyOne(by_args_hash=True)
class A:
    def __init__(self, *args, **kwargs):
        pass

a1a = A(1, var_a="a", var_b="b")
a1b = A(1, var_b="b", var_a="a")
a1c = A(10, var_b="b", var_a="a")

assert a1a is a1b     # same args/kwargs (order-independent) -> same instance
assert a1c is not a1b  # different args -> different instance
```

## Thread-safety & free-threading

Singleton creation uses **double-checked locking** on a per-scope `threading.RLock`. The read
(hot) path is **lock-free** — only the *first* creation of a given singleton acquires the lock —
so concurrent construction from many threads always yields a single instance with a single
`__init__` call, including on the free-threaded builds (`python3.13t` / `python3.14t`). The lock
is a plain synchronous `RLock` held over a short, non-awaiting section, so it is also safe to use
from `asyncio` code.

## Testing helper

`clean_references()` drops every stored instance for a scope — handy to reset state between tests:

```python
only_one = meeseeks.OnlyOne()

@only_one
class A:
    ...

only_one.clean_references()
```

## Development

```bash
uv sync --dev
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run mypy meeseeks/
```

See [CLAUDE.md](CLAUDE.md) for architecture and [CHANGELOG.md](CHANGELOG.md) for history.
