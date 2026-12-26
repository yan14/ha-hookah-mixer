"""What somebody feels like, in a few words: "fresh with mango", "Dessert ohne Nuss".

Fixed word lists in German and English, nothing is guessed: a word that is not in them is named as unknown.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
import re

from .model import Tobacco
from .structure import taste_of
from .taxonomy import normalize_note
from .wishes import FAMILY_PREFIX, matches

MAX_TEXT = 200
MAX_WORDS = 12
SWEET, TART, FRESH, RICH = range(4)
USUAL = (0.6, 0.3, 0.3, 0.3)  # a mix leans towards a taste when it has clearly more of it than this
LEANS = 0.08


def _fam(*families: str) -> tuple[str, ...]:
    return tuple(FAMILY_PREFIX + f for f in families)


@dataclass(frozen=True, slots=True)
class Mood:
    """``want``: one of these belongs in the mix; ``taste``: what it leans to; ``strength``: light or strong."""

    want: tuple[str, ...] = ()
    taste: int | None = None
    strength: str = ""


MOODS: dict[str, Mood] = {
    "fresh": Mood(_fam("fresh_cool"), FRESH),
    "sweet": Mood((), SWEET),
    "sour": Mood(_fam("citrus"), TART),
    "dessert": Mood(_fam("cream", "bakery", "nut_choc"), RICH),
    "fruity": Mood(_fam("fruit")),
    "spicy": Mood(_fam("spice")),
    "floral": Mood(_fam("floral")),
    "herbal": Mood(_fam("herbal")),
    "creamy": Mood(_fam("cream"), RICH),
    "nutty": Mood(_fam("nut_choc")),
    "citrus": Mood(_fam("citrus")),
    "berry": Mood(_fam("berry")),
    "tropical": Mood(_fam("tropical")),
    "candy": Mood(_fam("candy"), SWEET),
    "summer": Mood(_fam("tropical", "melon", "citrus"), FRESH),
    "winter": Mood(_fam("spice", "bakery", "nut_choc", "coffee"), RICH),
    "light": Mood(strength="light"),
    "strong": Mood(strength="strong"),
}
_WORDS: dict[str, str] = {
    "fresh": "frisch erfrischend kühl kühlend kalt eiskalt eisig frische fresh refreshing cool cold icy chilled",
    "sweet": "süß süss sweet sugary süßlich",
    "sour": "sauer saur säuerlich spritzig sour tart tangy zesty",
    "dessert": "dessert nachtisch nachspeise gebäckig pudding",
    "fruity": "fruchtig frucht früchte obst obstig fruity fruit fruits",
    "spicy": "würzig gewürzt orientalisch spicy spiced oriental",
    "floral": "blumig blüten blumen floral flowery flowers",
    "herbal": "kräutrig kräuter herbal herby herbs",
    "creamy": "cremig sahnig creamy milky milchig",
    "nutty": "nussig schokoladig schokoig nutty chocolaty chocolatey",
    "citrus": "zitrus zitrisch zitrusfrüchte citrus citrusy",
    "berry": "beerig beeren berry berries",
    "tropical": "tropisch exotisch südfrüchte karibisch tropical exotic",
    "candy": "bonbon bonbons süßigkeit süßigkeiten candy sweets",
    "summer": "sommer sommerlich summer summery",
    "winter": "winter winterlich weihnachtlich weihnachten wintry christmas",
    "light": "leicht mild sanft light mild gentle",
    "strong": "stark kräftig strong heavy bold",
}
# adjectives of a single flavour
_NOTE_WORDS = {"minzig": "mint", "minty": "mint", "vanillig": "vanilla", "zimtig": "cinnamon", "zitronig": "lemon"}
_NOTE_WORDS |= {"lemony": "lemon", "fruchtmix": "fruit_mix", "karamellig": "caramel", "honigsüß": "honey"}
_NOT = frozenset("ohne nicht kein keine keinen keiner nix without no not".split())
_AND = frozenset("und oder noch and or nor".split())
_FILL = frozenset(
    "mit was etwas heute abend gern gerne bitte ich mag möchte will hab habe lust auf zu sehr ein eine einen einer für"
    " das der die den dazu aber eher mehr ganz richtig schön tabak tabake mix mixe shisha kopf nach dem essen am im in"
    " with something some a an the i want like feel for today tonight please very more rather but too really tobacco"
    " tobaccos mixes hookah bowl me my it to of".split()
)
_ENDINGS = ("mix", "eres", "erer", "ere", "es", "er", "en", "em", "e", "s", "n")
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def _key(word: str) -> str:
    return word.casefold().translate(_UMLAUTS)


_MOOD_OF = {_key(w): mood for mood, words in _WORDS.items() for w in words.split()}
_NOTE_OF = {_key(w): note for w, note in _NOTE_WORDS.items()}


@dataclass(frozen=True, slots=True)
class Word:
    """A part of the text that was understood: a mood or a flavour, wanted or not."""

    text: str
    mood: str = ""
    note: str = ""
    no: bool = False

    @property
    def want(self) -> tuple[str, ...]:
        """The wishes behind it, one hit is enough."""
        return (self.note,) if self.note else MOODS[self.mood].want

    @property
    def taste(self) -> int | None:
        """The taste it leans to."""
        return MOODS[self.mood].taste if self.mood else None

    @property
    def strength(self) -> str:
        """``light`` or ``strong``; "not strong" means light and the other way round."""
        found = MOODS[self.mood].strength if self.mood else ""
        return {"light": "strong", "strong": "light"}[found] if found and self.no else found


def _forms(word: str) -> list[str]:
    key = _key(word)
    return [key, *(key[: -len(e)] for e in _ENDINGS if key.endswith(e) and len(key) - len(e) >= 4)]


def _meaning(tokens: Sequence[str]) -> tuple[int, str, str] | None:
    """How many of the first tokens belong together, and the mood or flavour they mean."""
    for size in (3, 2):
        if len(tokens) >= size:
            for last in _forms(tokens[size - 1]):
                for first in (
                    (*_forms(tokens[0]), *(f + "er" for f in _forms(tokens[0]))) if size == 2 else (_key(tokens[0]),)
                ):
                    if note := normalize_note("_".join([first, *map(_key, tokens[1 : size - 1]), last])):
                        return size, "", note
            # "grüner Apfel" is in the lists as it is spoken
            if note := normalize_note("_".join(map(_key, tokens[:size]))):
                return size, "", note
    if not tokens:
        return None
    forms = _forms(tokens[0])
    if mood := next((_MOOD_OF[f] for f in forms if f in _MOOD_OF), ""):
        return 1, mood, ""
    if note := next((n for f in forms if (n := _NOTE_OF.get(f) or normalize_note(f))), ""):
        return 1, "", note
    return None


def read_mood(text: str) -> tuple[list[Word], list[str]]:
    """The words that were understood, and those that were not."""
    found: dict[tuple[str, str], Word] = {}
    unknown: dict[str, None] = {}
    for part in re.split(r"[,;.!?\n]+", text[:MAX_TEXT]):
        tokens = re.findall(r"[^\W\d_]+", part)
        no = joined = False  # "without mint and anise" leaves out both, "without mint sweet" only the first
        fresh = False
        i = 0
        while i < len(tokens):
            low = tokens[i].casefold()
            if low in _NOT:
                no, joined, fresh = True, False, True
                i += 1
                continue
            if low in _AND:
                joined = True
                i += 1
                continue
            if low in _FILL:
                if low in ("mit", "with", "aber", "but"):
                    no = False
                i += 1
                continue
            if no and not fresh and not joined:
                no = False
            hit = _meaning(tokens[i : i + 3])
            size = hit[0] if hit else 1
            said = " ".join(tokens[i : i + size])
            if hit:
                found[(hit[1], hit[2])] = Word(said, hit[1], hit[2], no)
            else:
                unknown[said] = None
            fresh = joined = False
            i += size
    return list(found.values())[:MAX_WORDS], list(unknown)[:MAX_WORDS]


def mood_avoid(words: Iterable[Word]) -> set[str]:
    """The flavours that must not be in it."""
    return {w for word in words if word.no for w in word.want}


def mood_promises(words: Iterable[Word]) -> list[tuple[str, ...]]:
    """Lists of flavours; at least one of each belongs in the mix."""
    return [word.want for word in words if not word.no and word.want]


def too_strong(tobacco: Tobacco, words: Iterable[Word]) -> bool:
    """Something light was asked for, and this one is known to be strong."""
    return tobacco.strength_level == "strong" and any(w.strength == "light" for w in words)


def mood_weights(tobaccos: Iterable[Tobacco], words: Sequence[Word]) -> Mapping[str, float]:
    """A weight per tobacco for the draw, from the taste and the strength."""
    out = {}
    for t in tobaccos:
        weight = 1.0
        for w in words:
            if w.taste is not None and t.notes:
                lean = taste_of(t)[w.taste] - USUAL[w.taste]
                weight *= min(2.5, max(0.2, 1.0 + 2.0 * (-lean if w.no else lean)))
            if w.strength and t.strength_level:
                weight *= 2.0 if t.strength_level == w.strength else 0.6 if t.strength_level == "medium" else 0.2
        if weight != 1.0:
            out[t.id] = round(weight, 3)
    return out


def suits(word: Word, tobaccos: Sequence[Tobacco], shares: Sequence[float] | None = None) -> bool:
    """Is a finished mix like that?"""
    if word.want:
        return any(matches(t, word.want) for t in tobaccos) != word.no
    if word.strength:
        known = [t.strength_level for t in tobaccos if t.strength_level]
        return bool(known) and ("strong" in known) == (word.strength == "strong")
    known = [(t, s) for t, s in zip(tobaccos, shares or [1.0] * len(tobaccos), strict=False) if t.notes and s > 0]
    if not known or word.taste is None:
        return False
    value = sum(taste_of(t)[word.taste] * s for t, s in known) / sum(s for _, s in known)
    return (value - USUAL[word.taste] > LEANS) != word.no
