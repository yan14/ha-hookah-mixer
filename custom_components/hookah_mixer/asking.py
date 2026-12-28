"""What shall it be: a mix from one tap on a card or from four short questions. Fixed rules, no AI."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
import random
from typing import Any

from .engine import (
    DEFAULT_MIN_SCORE,
    MOODS,
    Check,
    Goal,
    Mix,
    Tobacco,
    UseUp,
    Word,
    boosts,
    check_goal,
    distance,
    fit_shares,
    leanings,
    matches,
    mood_avoid,
    suits,
    taste_profile,
    unkept,
)
from .mixing import WEAK_SCORE, Wishes, make_mix, use_up_reasons, wishes_for
from .store import HookahStore

CARDS = ("proven", "new", "use_up", "guests")
# strength and ice have questions of their own
DIRECTIONS = tuple(m for m in MOODS if m not in ("fresh", "light", "strong"))
COOLING = "fam:fresh_cool"
DRAWS = 16  # how many mixes are compared at most
ENOUGH = 3  # so many are enough when one of them meets everything
MAX_POOL = 80  # a big shelf: so many tobaccos are plenty to choose from
GOOD = 4  # stars


@dataclass(frozen=True, slots=True)
class Answers:
    """The answers, all of them optional."""

    goal: Goal = Goal()
    directions: tuple[str, ...] = ()
    wanted: tuple[str, ...] = ()
    without: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Asked:
    """The mix, what came of the answers, and the tobaccos a card was about."""

    mix: Mix
    checks: tuple[Check, ...] = ()
    about: tuple[str, ...] = ()
    reasons: dict[str, list[UseUp]] | None = None
    weak: bool = False


def smoked_ids(store: HookahStore) -> set[str]:
    """Every tobacco that was smoked as far as anybody noted it."""
    counts = store.smoked_counts()
    out = {tid for key, m in store.mixes.items() if counts.get(key) or m["diary"] for tid in m["ids"]}
    if store.larder_can("history"):
        bookings, tobacco_of = store.bookings_of()
        out |= {tid for b in bookings if (tid := tobacco_of.get((b.product, b.brand)))}
    return out


def _proven(store: HookahStore, shelf: Sequence[Tobacco]) -> tuple[dict[str, float], bool]:
    """How much the user likes the tobaccos on the shelf, and whether there are any good ratings at all."""
    ratings = [(ids, stars) for ids, stars in store.ratings() if stars >= GOOD]
    tasty = {tid: e["taste"] for tid, e in store.opinions.items() if (e.get("taste") or 0) >= GOOD}
    bad = {tid for tid, e in store.opinions.items() if e.get("taste") in (1, 2)}
    notes = {t.id: t.notes for t in store.tobaccos()}
    liked = [t.note for t in taste_profile(store.ratings(), notes)[0]]
    known = {tid for ids, _ in ratings for tid in ids}
    out = {}
    for t in shelf:
        if t.id in bad:
            continue
        value = 3.0 * (t.id in tasty) + 2.0 * (t.id in known)
        value += 0.5 * sum(1 for n in t.notes if n in liked)
        if value:
            out[t.id] = value
    return out, bool(ratings or tasty)


def card_starts(store: HookahStore, card: str, shelf: Sequence[Tobacco]) -> tuple[dict[str, float], str]:
    """The tobaccos a card starts with and their weights; without any the reason why it cannot work yet."""
    known = [t for t in shelf if t.notes]
    if len(known) < 2:
        return {}, "few"
    if card == "proven":
        liked, rated = _proven(store, known)
        return liked, "" if liked else "nothing_liked" if rated else "no_ratings"
    if card == "new":
        smoked = smoked_ids(store)
        fresh = {t.id: 1.0 for t in known if t.id not in smoked}
        return fresh, "" if fresh else "all_smoked"
    if card == "use_up":
        soon = boosts(use_up_reasons(store, known))
        return soon, "" if soon else "nothing_old"
    return {}, ""


def cards_state(store: HookahStore) -> dict[str, dict[str, Any]]:
    """For the start page: which card works and with how many tobaccos, or what is missing."""
    shelf = wishes_for(store).drawable(store.tobaccos())
    out = {}
    for card in CARDS:
        starts, missing = card_starts(store, card, shelf)
        if card == "guests" and not store.guests:
            missing = "no_guests"
        out[card] = {"n": len(starts), "missing": missing}
    return out


def _pool(shelf: list[Tobacco], nudge: dict[str, float], wishes: Wishes) -> list[Tobacco]:
    """A big shelf is cut down; what was asked for is more likely to stay."""
    if len(shelf) <= MAX_POOL:
        return shelf
    asked = {t.id for t in shelf if any(matches(t, p) for p in wishes.promises)}

    def luck(t: Tobacco) -> float:
        return random.random() ** (1.0 / (nudge.get(t.id, 1.0) * (3.0 if t.id in asked else 1.0)))

    return sorted(shelf, key=luck, reverse=True)[:MAX_POOL]


def _checks(answers: Answers, wishes: Wishes, mix: Mix) -> list[Check]:
    """The answers one by one, in the order they were asked."""
    out = check_goal(answers.goal, mix.tobaccos, mix.shares)
    out += [Check("direction", d, suits(Word(d, d), mix.tobaccos, mix.shares)) for d in answers.directions]
    out += [Check("wanted", w, any(matches(t, (w,)) for t in mix.tobaccos)) for w in answers.wanted]
    blank = tuple(t.id for t in mix.tobaccos if not t.notes)
    for w in answers.without:
        hit = any(matches(t, (w,)) for t in mix.tobaccos)
        out.append(Check("without", w, False if hit else None if blank else True, unknown=blank))
    return out


def ask_mix(
    store: HookahStore,
    answers: Answers | None = None,
    *,
    card: str = "",
    size: int = 3,
    without: Sequence[str] = (),
    guests: Sequence[str] = (),
) -> tuple[Asked | None, str]:
    """The best of a few mixes for the answers or the card; else ``None`` and why there is none.

    What must never be in it, the dislikes of the guests who are there, blocked mixes and what is not tolerated count
    as always. ``without`` is what is not wanted today.
    """
    answers = answers or Answers()
    goal = answers.goal
    words = tuple(Word(d, d) for d in answers.directions)
    wishes = wishes_for(store, [*without, *answers.without], guests, answers.wanted)
    wishes = replace(wishes, mood=words, avoid=wishes.avoid | mood_avoid(words))
    if goal.ice == "none":
        wishes = replace(wishes, avoid=wishes.avoid | {COOLING})
    elif goal.ice:
        wishes = replace(wishes, wanted=(*wishes.wanted, COOLING))
    tobaccos = store.tobaccos()
    shelf = wishes.drawable(tobaccos)
    if goal.strength == "light":  # known to be strong: not in something light
        shelf = [t for t in shelf if t.strength_level != "strong"]
    starts: dict[str, float] = {}
    if card:
        starts, missing = card_starts(store, card, shelf)
        if missing:
            return None, missing
    if sum(1 for t in shelf if t.notes) < 2:
        return None, "few"
    nudge = leanings(goal, shelf)
    if card in ("proven", "new"):
        for tid, value in starts.items():
            nudge[tid] = nudge.get(tid, 1.0) * (1.0 + value if card == "proven" else 1.5)
    kinds = [[t.id for t in shelf if t.base == k and t.notes] for k, part in goal.leaf.items() if part]
    rarest = min(kinds, key=len) if kinds and not card else []
    lately = {frozenset(ids) for ids in store.recent}
    promises = [p for p in wishes.promises if any(matches(t, p) for t in shelf)]

    def worth(mix: Mix) -> float:
        """Smaller is better: the wishes, then leaf, strength and ice, then how well it fits."""
        again = 1.5 if frozenset(t.id for t in mix.tobaccos) in lately else 0.0
        off = sum(1 for d in words if not suits(d, mix.tobaccos, mix.shares))
        miss = 3.0 * len(unkept(mix.tobaccos, promises)) + off + max(0, size - len(mix.tobaccos))
        return miss + distance(goal, mix.tobaccos, mix.shares) + again - 0.4 * mix.score

    def meets(mix: Mix) -> bool:
        return (
            len(mix.tobaccos) == size
            and not unkept(mix.tobaccos, promises)
            and all(suits(d, mix.tobaccos, mix.shares) for d in words)
            and distance(goal, mix.tobaccos, mix.shares) < 0.3
        )

    for min_score in (DEFAULT_MIN_SCORE, WEAK_SCORE):
        found: list[Mix] = []
        empty = 0
        for turn in range(DRAWS):
            pool = _pool(shelf, nudge, wishes)
            first = random.choices(list(starts), weights=list(starts.values()))[0] if starts else None
            if rarest and turn % 2:  # by chance it might not be drawn at all
                first = random.choice(rarest)
            mix, _used = make_mix(
                store,
                start_id=first,
                size=size,
                use_up=card == "use_up",
                wishes=wishes,
                min_score=min_score,
                pool=pool,
                nudge=nudge,
                remember=False,
            )
            if mix is None:
                empty += 1
                if first is None and empty >= 2:
                    break  # a start of its own choice was tried several times already
                continue
            mix = replace(mix, shares=fit_shares(goal, mix.tobaccos, mix.shares))
            found.append(mix)
            if len(found) >= ENOUGH and any(meets(m) for m in found):
                break
        if found:
            mix = min(found, key=worth)
            store.add_recent([t.id for t in mix.tobaccos])
            reasons = use_up_reasons(store, list(mix.tobaccos)) if card == "use_up" else None
            about = tuple(t.id for t in mix.tobaccos if t.id in starts)
            checks = tuple(_checks(answers, wishes, mix))
            return Asked(mix, checks, about, reasons, min_score == WEAK_SCORE), ""
    return None, "nothing_fits"
