from collections.abc import Callable
from random import Random


def prefer[T](items: list[T], wanted: Callable[[T], bool]) -> list[T]:
    """The items `wanted` keeps, or all of them if it keeps none: a soft preference."""
    kept = [item for item in items if wanted(item)]
    return kept or items


def best_by[T](items: list[T], key: Callable[[T], int]) -> list[T]:
    """The items with the highest `key`."""
    keys = [key(item) for item in items]
    top = max(keys)
    return [item for item, value in zip(items, keys) if value == top]


def pick_best[T](items: list[T], values: list[int], rng: Random) -> T:
    """One of the items with the highest value, ties broken at random."""
    best = max(values)
    return rng.choice([item for item, value in zip(items, values) if value == best])
