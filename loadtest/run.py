"""Load / smoke harness for meeseeks.

Runs as a non-blocking sanity check in CI (``uv run python loadtest/run.py smoke``)
and as a quick throughput probe of the lock-free hot path under threads
(``uv run python loadtest/run.py throughput --threads 8``).
"""

import argparse
import sys
import threading
import time

import meeseeks


def _build_class():
    @meeseeks.OnlyOne(by_args_hash=True)
    class Worker:
        def __init__(self, key):
            self.key = key

    return Worker


def smoke() -> None:
    worker_cls = _build_class()
    first = worker_cls("x")
    same = worker_cls("x")
    other = worker_cls("y")
    assert first is same, "same args must return the same instance"
    assert first is not other, "different args must return different instances"
    print("meeseeks smoke: OK")


def throughput(iterations: int, threads: int) -> None:
    worker_cls = _build_class()
    worker_cls("warm")  # create once; the loop below only hits the cached hot path

    lock = threading.Lock()
    done = [0]

    def run() -> None:
        local = 0
        for _ in range(iterations):
            worker_cls("warm")
            local += 1
        with lock:
            done[0] += local

    pool = [threading.Thread(target=run) for _ in range(threads)]
    start = time.perf_counter()
    for thread in pool:
        thread.start()
    for thread in pool:
        thread.join()
    elapsed = time.perf_counter() - start

    rate = done[0] / elapsed if elapsed else float("inf")
    print(
        f"meeseeks throughput: {done[0]:,} lookups across {threads} threads "
        f"in {elapsed:.3f}s = {rate:,.0f} ops/s"
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="meeseeks load/smoke harness")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("smoke", help="quick correctness sanity check")
    throughput_parser = sub.add_parser(
        "throughput", help="hot-path ops/s under threads"
    )
    throughput_parser.add_argument("--iterations", type=int, default=200_000)
    throughput_parser.add_argument("--threads", type=int, default=8)

    args = parser.parse_args(argv)
    if args.cmd == "smoke":
        smoke()
    elif args.cmd == "throughput":
        throughput(args.iterations, args.threads)
    return 0


if __name__ == "__main__":
    sys.exit(main())
