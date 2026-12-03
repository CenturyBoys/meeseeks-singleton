"""Property-based tests for the args/kwargs hash generator."""

from hypothesis import given
from hypothesis import strategies as st

from meeseeks.src.hash.args_and_kwargs_hash import hash_generator

json_like = st.recursive(
    st.none() | st.booleans() | st.integers() | st.text(),
    lambda children: st.lists(children) | st.dictionaries(st.text(), children),
    max_leaves=5,
)


@given(st.lists(st.integers()), st.dictionaries(st.text(), st.integers()))
def test_hash_is_deterministic(args, kwargs):
    assert hash_generator(*args, **kwargs) == hash_generator(*args, **kwargs)


@given(st.dictionaries(st.text(), st.integers()))
def test_kwargs_order_does_not_matter(kwargs):
    reversed_kwargs = dict(reversed(list(kwargs.items())))
    assert hash_generator(**kwargs) == hash_generator(**reversed_kwargs)


@given(st.lists(json_like))
def test_unhashable_args_do_not_raise(args):
    # lists/dicts are unhashable; the str() fallback must keep this total.
    assert isinstance(hash_generator(*args), int)
