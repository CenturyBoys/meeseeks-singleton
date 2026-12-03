"""args hash module"""

from collections.abc import Hashable
from typing import Any


def hash_generator(*args: Any, **kwargs: Any) -> int:
    """
    Build a stable hash for the given args + kwargs. The kwargs`s order doesn't have
    influence, but the kwargs`s keys do: ``f(a=1)`` and ``f(b=1)`` hash differently.

    Unhashable values fall back to their ``str()`` representation (two distinct
    unhashable objects with the same ``str()`` will collide).
    """

    def _hashable(item: Any) -> Any:
        return item if isinstance(item, Hashable) else str(item)

    args_part = tuple(_hashable(item) for item in args)
    kwargs_part = tuple(
        (key, _hashable(value)) for key, value in sorted(kwargs.items())
    )
    return hash((args_part, kwargs_part))
