import pytest

from sim.preferences import best_by, prefer


def is_even(number: int) -> bool:
    return number % 2 == 0


def identity(number: int) -> int:
    return number


@pytest.mark.parametrize(
    ("items", "expected"),
    [([1, 2, 3, 4], [2, 4]), ([1, 3], [1, 3])],
    ids=["keeps-wanted", "keeps-all-when-none-wanted"],
)
def test_prefer_is_a_soft_filter(items, expected):
    assert prefer(items, is_even) == expected


def test_best_by_keeps_every_tie():
    assert best_by([1, 3, 2, 3], identity) == [3, 3]
