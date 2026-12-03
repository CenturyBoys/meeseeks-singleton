"""
This is meeseeks a single class to do singletons. In the core meeseeks is a class decorator
that allows you to have a global singleton scope or a specialized one,
some configurations can be used to give more flexibility to your code.

The implementation is thread-safe: creation uses double-checked locking guarded by a
``threading.RLock``, so it is correct under the free-threaded / no-GIL CPython builds
(PEP 703, e.g. ``python3.13t`` / ``python3.14t``). The read (hot) path is lock-free —
only the first creation of a given singleton acquires the lock. Because the lock is a
plain synchronous ``RLock`` held over a short, non-awaiting critical section, it is also
safe to use from ``asyncio`` code.
"""

from __future__ import annotations

import threading
from time import time
from typing import Any, TypeVar

from meeseeks.src.hash.args_and_kwargs_hash import hash_generator

T = TypeVar("T")


class OnlyOne:
    """Did you need a help? Meeseeks OnlyOne"""

    _option_by_args_hash: bool
    _option_ttl: int
    _singletons_by_args: dict
    _singletons: dict
    _lock: threading.RLock

    __slots__ = (
        "_lock",
        "_option_by_args_hash",
        "_option_ttl",
        "_singletons",
        "_singletons_by_args",
    )

    def __init__(self, by_args_hash: bool | None = None, ttl: int | None = None):
        """This will create a singleton instance with it an independent configuration.

        Keyword arguments:\n
        by_args_hash: bool -- Setting True, a singleton reference will be created
        for each arg + kwargs hash (default False).
        Obs: The kwargs`s order doesn't have influence.\n
        ttl: int -- Setting a value greater than 0, the singleton reference
        will have a time to live in seconds (default 0).
        Obs: the expired time validation will be made only when you create
        a new instance of the registered class ie your object will still be in memory.\n
        """
        self._option_by_args_hash, self._option_ttl = OnlyOne._validate_config(
            by_args_hash=by_args_hash, ttl=ttl
        )
        self._singletons_by_args = {}
        self._singletons = {}
        self._lock = threading.RLock()

    @staticmethod
    def _validate_config(by_args_hash: Any, ttl: Any) -> tuple[bool, int]:
        if by_args_hash is None:
            by_args_hash = False
        if ttl is None:
            ttl = 0

        if not isinstance(by_args_hash, bool) or not isinstance(ttl, int):
            raise TypeError(
                f"One of args are not the correct type "
                f"by_args_hash: bool = {type(by_args_hash)} ttl: int = {type(ttl)}"
            )
        return by_args_hash, ttl

    def clean_references(self) -> None:
        """Clean up all memory instances references"""
        with self._lock:
            self._singletons_by_args = {}
            self._singletons = {}

    def __call__(self, class_reference: type[T]) -> type[T]:
        class_reference__init__ = class_reference.__init__

        def __new__(cls: type, *args: Any, **kwargs: Any) -> Any:
            if self._option_by_args_hash:
                hash_args = hash_generator(*args, **kwargs)
                # Lock-free fast path: a live instance is returned without locking.
                object_instance = self.__get_singleton_by_hash(
                    class_reference=class_reference, hash_args=hash_args
                )
                if object_instance is not None:
                    return object_instance
                # Slow path: serialize creation and re-check (double-checked locking).
                with self._lock:
                    object_instance = self.__get_singleton_by_hash(
                        class_reference=class_reference, hash_args=hash_args
                    )
                    if object_instance is not None:
                        return object_instance
                    object_instance = object.__new__(cls)
                    self.__set_singleton_by_hash(
                        class_reference=class_reference,
                        object_instance=object_instance,
                        hash_args=hash_args,
                    )
                    class_reference__init__(object_instance, *args, **kwargs)
                    return object_instance

            object_instance = self.__get_simple_singleton(
                class_reference=class_reference
            )
            if object_instance is not None:
                return object_instance
            with self._lock:
                object_instance = self.__get_simple_singleton(
                    class_reference=class_reference
                )
                if object_instance is not None:
                    return object_instance
                object_instance = object.__new__(cls)
                self.__set_simple_singleton(
                    class_reference=class_reference, object_instance=object_instance
                )
                class_reference__init__(object_instance, *args, **kwargs)
                return object_instance

        class_reference.__new__ = __new__  # type: ignore[method-assign]
        if class_reference__init__ is not object.__init__:
            del class_reference.__init__

        return class_reference

    def __set_singleton_by_hash(
        self, class_reference: type, hash_args: int, object_instance: Any
    ) -> None:
        if self._singletons_by_args.get(class_reference) is None:
            self._singletons_by_args.update({class_reference: {}})
        self._singletons_by_args[class_reference].update(
            {
                hash_args: {
                    "instance": object_instance,
                    "created_at": time(),
                }
            }
        )

    def __get_singleton_by_hash(
        self, class_reference: type, hash_args: int
    ) -> Any | None:
        class_singletons_by_args = self._singletons_by_args.get(class_reference)
        if class_singletons_by_args is None:
            return None
        singleton = class_singletons_by_args.get(hash_args)
        if singleton is None:
            return None
        if self._option_ttl:
            valid_until = singleton["created_at"] + self._option_ttl
            if valid_until < time():
                # Expired: report a miss. The slow path overwrites the stale entry.
                return None
        return singleton["instance"]

    def __set_simple_singleton(
        self, class_reference: type, object_instance: Any
    ) -> None:
        self._singletons.update(
            {
                class_reference: {
                    "instance": object_instance,
                    "created_at": time(),
                }
            }
        )

    def __get_simple_singleton(self, class_reference: type) -> Any | None:
        singleton = self._singletons.get(class_reference)
        if singleton is None:
            return None
        if self._option_ttl:
            valid_until = singleton["created_at"] + self._option_ttl
            if valid_until < time():
                return None
        return singleton["instance"]
