"""How well do flavours go together? Scores from 0 (clash) to 10 (classic).

The family table below is our own judgement of general flavour contrasts and
affinities (sweet with tart, creamy with warm spice, cooling lifts fruit …).
"""

from __future__ import annotations

from functools import lru_cache
from itertools import combinations

from .model import MixScore, PairResult, Reason, Tobacco
from .structure import BALANCE_LIMIT, balance
from .taxonomy import COOLANT, FAMILIES, FRUIT, family_of, repeated_notes

CLASH_LIMIT = 2.5
SAME_FAMILY = 5.0
SAME_FAMILY_COOLANT = 4.0
NEUTRAL = 4.5
STRENGTH_GAP = 4
MAX_FLAVOURS = 4

_FAMILY_TABLE = """
citrus grape 8
citrus berry 8
citrus stone_fruit 7
citrus melon 7
citrus tropical 7
citrus orchard 7
citrus cream 7
citrus fresh_cool 9
citrus bakery 6
citrus beverage 8
citrus herbal 7
citrus floral 6
citrus spice 7
citrus coffee 3
citrus nut_choc 4
citrus candy 6
berry fresh_cool 9
berry cream 8
berry stone_fruit 8
berry grape 8
berry tropical 7
berry orchard 7
berry melon 8
berry bakery 7
berry nut_choc 7
berry floral 7
berry beverage 7
berry candy 7
berry spice 5
berry coffee 4
berry herbal 5
stone_fruit fresh_cool 9
stone_fruit cream 8
stone_fruit tropical 8
stone_fruit orchard 7
stone_fruit melon 7
stone_fruit grape 7
stone_fruit beverage 8
stone_fruit floral 7
stone_fruit bakery 7
stone_fruit nut_choc 7
stone_fruit herbal 7
stone_fruit spice 6
stone_fruit coffee 4
stone_fruit candy 6
tropical fresh_cool 9
tropical cream 8
tropical melon 7
tropical grape 6
tropical orchard 6
tropical beverage 7
tropical nut_choc 6
tropical floral 5
tropical bakery 5
tropical spice 6
tropical coffee 4
tropical herbal 5
tropical candy 6
orchard fresh_cool 9
orchard spice 9
orchard cream 7
orchard grape 7
orchard melon 6
orchard bakery 8
orchard floral 8
orchard herbal 7
orchard beverage 6
orchard nut_choc 5
orchard coffee 4
orchard candy 6
melon fresh_cool 9
melon grape 7
melon cream 6
melon floral 6
melon beverage 6
melon candy 7
melon herbal 7
melon bakery 4
melon nut_choc 3
melon coffee 2
melon spice 4
grape fresh_cool 9
grape floral 8
grape cream 5
grape bakery 4
grape beverage 6
grape candy 7
grape spice 5
grape herbal 5
grape nut_choc 3
grape coffee 2
fresh_cool cream 7
fresh_cool nut_choc 9
fresh_cool coffee 7
fresh_cool bakery 6
fresh_cool floral 6
fresh_cool herbal 8
fresh_cool spice 7
fresh_cool beverage 9
fresh_cool candy 7
cream bakery 9
cream nut_choc 9
cream coffee 9
cream spice 8
cream candy 7
cream floral 6
cream beverage 6
cream herbal 5
bakery nut_choc 8
bakery coffee 8
bakery spice 9
bakery floral 4
bakery beverage 5
bakery herbal 5
bakery candy 6
nut_choc coffee 9
nut_choc spice 7
nut_choc floral 6
nut_choc beverage 6
nut_choc herbal 4
nut_choc candy 6
coffee spice 8
coffee floral 3
coffee beverage 5
coffee herbal 3
coffee candy 3
floral herbal 6
floral spice 6
floral beverage 5
floral candy 4
herbal spice 7
herbal beverage 6
herbal candy 1
spice beverage 7
spice candy 4
beverage candy 6
"""


def _parse_table(text: str) -> dict[frozenset[str], float]:
    table: dict[frozenset[str], float] = {}
    for line in text.strip().splitlines():
        a, b, score = line.split()
        table[frozenset((a, b))] = float(score)
    return table


FAMILY_SCORES: dict[frozenset[str], float] = _parse_table(_FAMILY_TABLE)

# classic combinations that deserve more (or less) than their families suggest
NOTE_OVERRIDES: dict[frozenset[str], float] = {
    frozenset(pair): score
    for pair, score in (
        (("cherry", "cola"), 9.0),
        (("blueberry", "lemon"), 9.0),
        (("mango", "passion_fruit"), 8.0),
        (("peach", "ice_tea"), 9.0),
        (("apple", "anise"), 8.0),
        (("strawberry", "vanilla"), 9.0),
        (("coconut", "pineapple"), 9.0),
        (("orange", "vanilla"), 9.0),
        (("banana", "strawberry"), 9.0),
        (("raspberry", "chocolate"), 9.0),
    )
}


def _reason_code(score: float, families: frozenset[str]) -> str:
    if score <= CLASH_LIMIT:
        return "clash"
    if score >= 7:
        if COOLANT in families:
            return "cooling_lift" if families & FRUIT else "cooling_fresh"
        if "citrus" in families:
            return "sweet_tart_balance"
        if families & {"cream", "bakery"}:
            return "creamy_sweet"
        if "spice" in families:
            return "warm_spice"
        if "floral" in families:
            return "floral_accent"
        return "good_match"
    if score >= 5:
        return "okay"
    return "weak"


@lru_cache(maxsize=32768)
def note_pair(a: str, b: str) -> tuple[float, str]:
    """Score and reason code for two canonical notes."""
    override = NOTE_OVERRIDES.get(frozenset((a, b)))
    if override is not None:
        return override, "classic"
    fa, fb = family_of(a), family_of(b)
    if fa == fb:
        score = SAME_FAMILY_COOLANT if fa == COOLANT else SAME_FAMILY
        return score, "same_family"
    score = FAMILY_SCORES.get(frozenset((fa, fb)), NEUTRAL)
    return score, _reason_code(score, frozenset((fa, fb)))


def pair_score(a: Tobacco, b: Tobacco) -> PairResult:
    """How well two tobaccos go together. Symmetric.

    The best note pair decides; if any note pair clashes, the score is capped low.
    """
    if not a.notes or not b.notes:
        return PairResult(a.id, b.id, NEUTRAL, (Reason("neutral"),))
    results = [(*note_pair(na, nb), na, nb) for na in a.notes for nb in b.notes]
    best = max(results, key=lambda r: (r[0], r[2], r[3]))
    clashes = [r for r in results if r[0] <= CLASH_LIMIT]
    if clashes:
        worst = min(clashes, key=lambda r: (r[0], r[2], r[3]))
        return PairResult(
            a.id, b.id, round(min(best[0], 3.0), 1), (Reason("clash", tuple(sorted((worst[2], worst[3])))),)
        )
    reasons = [Reason(code, tuple(sorted((na, nb)))) for score, code, na, nb in results if score == best[0]]
    reasons.sort(key=lambda r: (r.code, r.notes))
    return PairResult(a.id, b.id, round(best[0], 1), tuple(reasons[:2]))


REPEAT_PENALTY = 1.0  # per flavour that two or more tobaccos of the mix share
REPEAT_PENALTY_MAX = 2.0


def mix_score(tobaccos: list[Tobacco] | tuple[Tobacco, ...]) -> MixScore:
    """Score a whole combination: mostly the average pair, but the weakest pair counts too."""
    items = list(tobaccos)
    warnings: list[str] = []
    if len({t.id for t in items}) != len(items):
        warnings.append("duplicate")
    pairs = tuple(pair_score(a, b) for a, b in combinations(items, 2))
    if not pairs:
        return MixScore(5.0, (), tuple(warnings))

    scores = [p.score for p in pairs]
    total = 0.65 * (sum(scores) / len(scores)) + 0.35 * min(scores)
    parts: list[tuple[str, float]] = [("pairs", total)]

    if any(r.code == "clash" for p in pairs for r in p.reasons):
        warnings.append("clash")
    coolants = sum(1 for t in items if t.is_coolant)
    if coolants > 1:
        warnings.append("two_coolants")
        parts.append(("two_coolants", -2.0))
    flavour_families = [t.families for t in items if not t.is_coolant]
    if len(flavour_families) >= 2 and len(frozenset.union(*flavour_families)) == 1:
        warnings.append("one_sided")
        parts.append(("one_sided", -1.5))
    if len(items) > MAX_FLAVOURS:
        warnings.append("too_many_flavours")
        parts.append(("too_many_flavours", float(MAX_FLAVOURS - len(items))))
    strengths = [t.strength for t in items if t.strength is not None]
    if len(strengths) >= 2 and max(strengths) - min(strengths) > STRENGTH_GAP:
        warnings.append("strength_gap")

    repeats = repeated_notes(t.notes for t in items)
    if repeats:
        warnings.append("repeat")
        parts.append(("repeat", -min(REPEAT_PENALTY * len(repeats), REPEAT_PENALTY_MAX)))

    balance_value, balance_issue = balance(items)
    parts.append(("balance", max(-1.5, min(0.5, (balance_value - 0.6) * 2.5))))
    if balance_issue is not None and balance_value < BALANCE_LIMIT:
        warnings.append(balance_issue)

    bases = {t.base for t in items if t.base}
    if "dark" in bases and bases & {"virginia", "honey"}:
        warnings.append("base_mix")  # a dark leaf easily drowns the lighter one; no score change

    total = round(max(0.0, min(10.0, sum(points for _, points in parts))), 1)
    return MixScore(total, pairs, tuple(warnings), repeats, _shown(parts, total))


def _shown(parts: list[tuple[str, float]], total: float) -> tuple[tuple[str, float], ...]:
    """The parts with one decimal place, so that they add up to the shown total.

    ``balance`` takes the rounding rest; ``limit`` is what is cut off because the scale ends at 0 and 10.
    """
    out = {code: round(points, 1) for code, points in parts}
    raw = sum(points for _, points in parts)
    shown = round(raw, 1)
    out["balance"] = round(shown - sum(v for code, v in out.items() if code != "balance"), 1)
    out["limit"] = round(total - shown, 1)
    return tuple((code, points) for code, points in out.items() if points or code == "pairs")


def _validate_table() -> list[frozenset[str]]:
    """Family pairs that have no entry (used by the tests)."""
    missing = []
    for i, a in enumerate(FAMILIES):
        for b in FAMILIES[i + 1 :]:
            if frozenset((a, b)) not in FAMILY_SCORES:
                missing.append(frozenset((a, b)))
    return missing
