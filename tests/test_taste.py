"""Ratings nudge suggestions and the mix and match draw (made-up data)."""

from collections import Counter
import random

from custom_components.hookah_mixer.engine import mix_and_match, suggest, taste_bonus, taste_factor

from .helpers import BY_ID, STOCK


def test_no_ratings_no_change() -> None:
    assert taste_factor("t02", ["t01"], []) == 1.0
    assert taste_bonus("t02", ["t01"], []) == 0.0


def test_liked_and_disliked_pairs() -> None:
    liked = [(["t01", "t02"], 5)]
    disliked = [(["t01", "t02"], 1)]
    assert taste_bonus("t02", ["t01"], liked) == 1.0 and taste_bonus("t02", ["t01"], disliked) == -1.0
    assert taste_factor("t02", ["t01"], liked) > 1.0 > taste_factor("t02", ["t01"], disliked)
    assert taste_bonus("t02", ["t01"], [(["t01", "t02"], 3)]) == 0.0  # three stars: neutral
    # a mix without the candidate says nothing about it
    assert taste_bonus("t05", ["t01"], liked) == 0.0
    # the candidate alone in a good mix counts a little, less than next to a chosen one
    assert 0.0 < taste_bonus("t02", ["t09"], liked) < taste_bonus("t02", ["t01"], liked)


def test_ratings_move_the_draw() -> None:
    seeds = range(300)
    plain = Counter(_ids(mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(s), max_tries=1)) for s in seeds)
    target = plain.most_common(1)[0][0]
    bad = [(list(target), 1)]
    good = [(list(target), 5)]
    down = Counter(
        _ids(mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(s), ratings=bad, max_tries=1)) for s in seeds
    )
    up = Counter(
        _ids(mix_and_match(BY_ID["t01"], STOCK, rng=random.Random(s), ratings=good, max_tries=1)) for s in seeds
    )
    assert down[target] < plain[target] < up[target]


def test_ratings_reorder_equal_suggestions_but_keep_the_score() -> None:
    plain = suggest([BY_ID["t01"]], STOCK, limit=20)
    last = plain[-1].tobacco.id
    boosted = suggest([BY_ID["t01"]], STOCK, limit=20, ratings=[(["t01", last], 5)])
    order = [x.tobacco.id for x in boosted]
    assert order.index(last) < [x.tobacco.id for x in plain].index(last)
    assert {s.tobacco.id: s.score for s in boosted} == {s.tobacco.id: s.score for s in plain}


def _ids(mix) -> tuple[str, ...]:
    return tuple(t.id for t in mix.tobaccos)
