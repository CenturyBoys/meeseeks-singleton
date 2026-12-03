"""Thread-safety / free-threading (no-GIL, PEP 703) guarantees.

Every thread hits a ``Barrier`` so they all enter ``__new__`` at the same instant,
maximizing the check-then-create race. Under a correct implementation the singleton
is created exactly once no matter how many threads collide.
"""

import threading

import meeseeks

THREADS = 64


def _run_concurrent(factory, n_threads=THREADS):
    barrier = threading.Barrier(n_threads)
    results = [None] * n_threads

    def worker(index):
        barrier.wait()
        results[index] = factory()

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(n_threads)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


def test_simple_singleton_is_unique_under_threads():
    init_lock = threading.Lock()
    init_calls = []

    @meeseeks.OnlyOne()
    class Service:
        def __init__(self):
            with init_lock:
                init_calls.append(1)

    results = _run_concurrent(Service)

    first = results[0]
    assert all(result is first for result in results)
    assert sum(init_calls) == 1


def test_by_args_hash_same_args_is_unique_under_threads():
    init_lock = threading.Lock()
    init_calls = []

    @meeseeks.OnlyOne(by_args_hash=True)
    class Service:
        def __init__(self, key):
            with init_lock:
                init_calls.append(key)

    results = _run_concurrent(lambda: Service("same"))

    first = results[0]
    assert all(result is first for result in results)
    assert sum(1 for _ in init_calls) == 1


def test_by_args_hash_distinct_keys_get_distinct_instances_under_threads():
    distinct_keys = 8

    @meeseeks.OnlyOne(by_args_hash=True)
    class Service:
        def __init__(self, key):
            self.key = key

    barrier = threading.Barrier(THREADS)
    results = [None] * THREADS

    def worker(index):
        barrier.wait()
        results[index] = Service(index % distinct_keys)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(THREADS)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    ids_by_key = {}
    for result in results:
        ids_by_key.setdefault(result.key, set()).add(id(result))

    assert len(ids_by_key) == distinct_keys
    for ids in ids_by_key.values():
        assert len(ids) == 1  # exactly one instance per key, no duplicates


def test_ttl_singleton_is_unique_under_threads():
    init_lock = threading.Lock()
    init_calls = []

    @meeseeks.OnlyOne(ttl=60)
    class Service:
        def __init__(self):
            with init_lock:
                init_calls.append(1)

    results = _run_concurrent(Service)

    first = results[0]
    assert all(result is first for result in results)
    assert sum(init_calls) == 1
