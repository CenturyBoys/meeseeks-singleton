"""Shared pytest configuration.

A ``None`` Hypothesis deadline keeps property tests from flaking on slow /
free-threaded CI runners (the work itself is trivial; wall-clock jitter is not).
"""

from hypothesis import settings

settings.register_profile("default", deadline=None)
settings.load_profile("default")
