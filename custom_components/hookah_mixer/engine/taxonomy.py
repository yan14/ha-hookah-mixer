"""Our own flavour taxonomy.

Flavours are described in general terms: every *note* (e.g. ``peach``) belongs to a *family*
(e.g. ``stone_fruit``) and has a *versatility* between 0 and 1 (how easily it combines with
other notes; high values mark typical all-rounders). The tables are written for this project
and do not depend on any brand or on another website's data.
"""

from __future__ import annotations

from collections.abc import Iterable
import re

COOLANT = "fresh_cool"
OTHER = "other"

# Notes that may appear in several tobaccos of one mix without counting as a repetition
# (cooling notes and the soft base notes).
REPEAT_OK = frozenset({"vanilla", "cream"})

# family -> {note: versatility}
_FAMILIES: dict[str, dict[str, float]] = {
    "citrus": {
        "lemon": 0.9,
        "lime": 0.8,
        "orange": 0.75,
        "grapefruit": 0.6,
        "mandarin": 0.65,
        "blood_orange": 0.6,
        "bergamot": 0.4,
        "yuzu": 0.6,
    },
    "berry": {
        "strawberry": 0.75,
        "raspberry": 0.7,
        "blueberry": 0.7,
        "blackberry": 0.6,
        "cranberry": 0.55,
        "currant": 0.55,
        "forest_berry": 0.7,
        "cowberry": 0.5,
        "acai": 0.5,
        "pomegranate": 0.55,
        "mulberry": 0.4,
        "gooseberry": 0.5,
    },
    "stone_fruit": {"peach": 0.85, "apricot": 0.7, "cherry": 0.75, "plum": 0.6, "nectarine": 0.7, "fig": 0.45},
    "tropical": {
        "mango": 0.75,
        "pineapple": 0.75,
        "passion_fruit": 0.7,
        "banana": 0.55,
        "coconut": 0.6,
        "papaya": 0.5,
        "guava": 0.5,
        "lychee": 0.6,
        "kiwi": 0.65,
        "dragon_fruit": 0.5,
        "cactus": 0.35,
        "fruit_mix": 0.7,
        "star_fruit": 0.3,
        "mangosteen": 0.5,
        "rambutan": 0.45,
        "jackfruit": 0.45,
        "physalis": 0.45,
    },
    "orchard": {"apple": 0.8, "double_apple": 0.8, "green_apple": 0.75, "pear": 0.65, "quince": 0.45, "rhubarb": 0.3},
    "melon": {"watermelon": 0.8, "melon": 0.75, "cucumber": 0.4},
    "grape": {"grape": 0.8, "white_grape": 0.7},
    COOLANT: {
        "mint": 0.9,
        "spearmint": 0.8,
        "peppermint": 0.7,
        "menthol": 0.6,
        "ice": 0.7,
        "eucalyptus": 0.4,
        "cooling": 0.6,
    },
    "cream": {
        "vanilla": 0.8,
        "cream": 0.7,
        "caramel": 0.65,
        "custard": 0.6,
        "milk": 0.6,
        "yogurt": 0.6,
        "honey": 0.6,
        "ice_cream": 0.65,
    },
    "bakery": {
        "cookie": 0.6,
        "cake": 0.55,
        "waffle": 0.55,
        "muffin": 0.55,
        "pie": 0.5,
        "cinnamon_roll": 0.5,
        "donut": 0.5,
        "dough": 0.45,
        "cereal": 0.35,
        "tiramisu": 0.5,
        "popcorn": 0.4,
    },
    "nut_choc": {
        "hazelnut": 0.6,
        "almond": 0.55,
        "pistachio": 0.55,
        "chocolate": 0.65,
        "peanut": 0.45,
        "walnut": 0.4,
        "nougat": 0.5,
        "nut": 0.5,
    },
    "coffee": {"coffee": 0.55, "espresso": 0.5, "cappuccino": 0.5, "latte": 0.5, "mocha": 0.5},
    "floral": {
        "rose": 0.6,
        "jasmine": 0.5,
        "lavender": 0.5,
        "hibiscus": 0.5,
        "orange_blossom": 0.45,
        "elderflower": 0.5,
        "violet": 0.4,
    },
    "herbal": {
        "basil": 0.4,
        "tea": 0.6,
        "green_tea": 0.55,
        "rosemary": 0.35,
        "sage": 0.3,
        "thyme": 0.3,
        "fennel": 0.3,
        "cilantro": 0.2,
        "pine": 0.25,
        "woodruff": 0.25,
        "juniper": 0.3,
        "herbs": 0.35,
        "lemongrass": 0.45,
        "hemp": 0.2,
    },
    "spice": {
        "cinnamon": 0.6,
        "cardamom": 0.45,
        "anise": 0.4,
        "ginger": 0.5,
        "clove": 0.35,
        "chai": 0.5,
        "pepper": 0.3,
        "spice": 0.4,
        "tobacco": 0.3,
        "cumin": 0.2,
        "sandalwood": 0.2,
        "saffron": 0.3,
        "wood": 0.25,
    },
    "beverage": {
        "cola": 0.6,
        "energy": 0.55,
        "lemonade": 0.65,
        "ice_tea": 0.6,
        "cocktail": 0.5,
        "rum": 0.4,
        "prosecco": 0.4,
        "champagne": 0.4,
        "wine": 0.35,
        "aperol": 0.45,
        "gin": 0.35,
        "alcohol": 0.4,
    },
    "candy": {
        "bubblegum": 0.5,
        "cotton_candy": 0.5,
        "gummy_bear": 0.5,
        "marshmallow": 0.5,
        "candy": 0.5,
        "lollipop": 0.45,
        "liquorice": 0.3,
    },
}

FAMILIES: tuple[str, ...] = tuple(_FAMILIES)
FRUIT = frozenset({"citrus", "berry", "stone_fruit", "tropical", "orchard", "melon", "grape"})

# note -> (family, versatility)
NOTES: dict[str, tuple[str, float]] = {
    note: (family, versatility) for family, notes in _FAMILIES.items() for note, versatility in notes.items()
}

# alternative spellings (English variants and German names) -> canonical note
ALIASES: dict[str, str] = {
    "doubleapple": "double_apple",
    "two_apples": "double_apple",
    "greenapple": "green_apple",
    "passionfruit": "passion_fruit",
    "maracuja": "passion_fruit",
    "bubble_gum": "bubblegum",
    "gum": "bubblegum",
    "gummy": "gummy_bear",
    "cottoncandy": "cotton_candy",
    "iced_tea": "ice_tea",
    "icetea": "ice_tea",
    "honeydew": "melon",
    "cantaloupe": "melon",
    "forest_fruits": "forest_berry",
    "berries": "forest_berry",
    "berry": "forest_berry",
    "tangerine": "mandarin",
    "clementine": "mandarin",
    "coke": "cola",
    "chocolat": "chocolate",
    "choco": "chocolate",
    "biscuit": "cookie",
    "cheesecake": "cake",
    "yoghurt": "yogurt",
    "peppermint_ice": "peppermint",
    # German
    "traube": "grape",
    "weintraube": "grape",
    "zitrone": "lemon",
    "limette": "lime",
    "mandarine": "mandarin",
    "blutorange": "blood_orange",
    "erdbeere": "strawberry",
    "himbeere": "raspberry",
    "blaubeere": "blueberry",
    "heidelbeere": "blueberry",
    "brombeere": "blackberry",
    "johannisbeere": "currant",
    "granatapfel": "pomegranate",
    "kirsche": "cherry",
    "pfirsich": "peach",
    "aprikose": "apricot",
    "pflaume": "plum",
    "ananas": "pineapple",
    "banane": "banana",
    "kokos": "coconut",
    "litschi": "lychee",
    "drachenfrucht": "dragon_fruit",
    "apfel": "apple",
    "doppelapfel": "double_apple",
    "gruener_apfel": "green_apple",
    "birne": "pear",
    "wassermelone": "watermelon",
    "melone": "melon",
    "minze": "mint",
    "pfefferminze": "peppermint",
    "eis": "ice",
    "kuehl": "cooling",
    "vanille": "vanilla",
    "sahne": "cream",
    "karamell": "caramel",
    "joghurt": "yogurt",
    "honig": "honey",
    "keks": "cookie",
    "kuchen": "cake",
    "schokolade": "chocolate",
    "haselnuss": "hazelnut",
    "mandel": "almond",
    "pistazie": "pistachio",
    "erdnuss": "peanut",
    "kaffee": "coffee",
    "rose": "rose",
    "jasmin": "jasmine",
    "lavendel": "lavender",
    "basilikum": "basil",
    "tee": "tea",
    "gruener_tee": "green_tea",
    "zimt": "cinnamon",
    "kardamom": "cardamom",
    "anis": "anise",
    "ingwer": "ginger",
    "nelke": "clove",
    "kaugummi": "bubblegum",
    "zuckerwatte": "cotton_candy",
    "eistee": "ice_tea",
    "limonade": "lemonade",
    "bonbon": "candy",
    "veilchen": "violet",
    "kiefer": "pine",
    "cassis": "currant",
    "blackcurrant": "currant",
    "black_tea": "tea",
    "schwarztee": "tea",
    "schwarzer_tee": "tea",
    "waldbeeren": "forest_berry",
    "waldfruechte": "forest_berry",
    "beerenmix": "forest_berry",
    "haselnusskuchen": "hazelnut",
    "kola": "cola",
    "beeren": "forest_berry",
    "kokosnuss": "coconut",
    "honigmelone": "melon",
    "guave": "guava",
    "milch": "milk",
    "holunder": "elderflower",
    "passionsfrucht": "passion_fruit",
    "sternanis": "anise",
    "schwarze_johannisbeeren": "currant",
    "schwarze_trauben": "grape",
    "hibiskusblueten": "hibiscus",
    "bergamotte": "bergamot",
    "veilchenbonbon": "violet",
    "ice_bonbon": "ice",
    "kaktus": "cactus",
    "teig": "dough",
    "gurke": "cucumber",
    "fruechtemix": "fruit_mix",
    "sternfrucht": "star_fruit",
    "cerealien": "cereal",
    "maulbeere": "mulberry",
    "rhabarber": "rhubarb",
    "waldmeister": "woodruff",
    "gewuerz": "spice",
    "gewuerze": "spice",
    "tabak": "tobacco",
    "zigarre": "tobacco",
    "kreuzkuemmel": "cumin",
    "sandelholz": "sandalwood",
    "alkohol": "alcohol",
    "zeder": "pine",
    "fenchel": "fennel",
    "walnuss": "walnut",
    "wildkirsche": "cherry",
    "zitruslimonade": "lemonade",
    "zitronenlimonade": "lemonade",
    "soda": "lemonade",
    "stachelbeere": "gooseberry",
    "stachelbeeren": "gooseberry",
    "feige": "fig",
    "nektarine": "nectarine",
    "mangostane": "mangosteen",
    "jackfrucht": "jackfruit",
    "kapstachelbeere": "physalis",
    "exotische_fruechte": "fruit_mix",
    "tropische_fruechte": "fruit_mix",
    "tropischer_fruchtcocktail": "fruit_mix",
    "tropischer_frucht_mix": "fruit_mix",
    "exotic_fruits": "fruit_mix",
    "tropical_fruits": "fruit_mix",
    "fruchtmix": "fruit_mix",
    "multifrucht": "fruit_mix",
    "zitrus": "lemon",
    "citrus": "lemon",
    "zitrusfruechte": "lemon",
    "zitrusnoten": "lemon",
    "erdbeeren": "strawberry",
    "walderdbeere": "strawberry",
    "himbeeren": "raspberry",
    "brombeeren": "blackberry",
    "blaubeeren": "blueberry",
    "heidelbeeren": "blueberry",
    "kirschen": "cherry",
    "trauben": "grape",
    "helle_trauben": "white_grape",
    "helle_traube": "white_grape",
    "weisse_traube": "white_grape",
    "preiselbeere": "cowberry",
    "preiselbeeren": "cowberry",
    "cranberries": "cranberry",
    "waldbeere": "forest_berry",
    "wildbeeren": "forest_berry",
    "rote_fruechte": "forest_berry",
    "beere": "forest_berry",
    "kaktusfeige": "cactus",
    "kaktusfrucht": "cactus",
    "galiamelone": "melon",
    "trockenpflaume": "plum",
    "kokusnuss": "coconut",
    "hibiskus": "hibiscus",
    "rosenwasser": "rose",
    "rosmarin": "rosemary",
    "salbei": "sage",
    "thymian": "thyme",
    "wacholder": "juniper",
    "kraeuter": "herbs",
    "wildkraeuter": "herbs",
    "zitronengras": "lemongrass",
    "hanf": "hemp",
    "matcha": "green_tea",
    "safran": "saffron",
    "holz": "wood",
    "rosenholz": "wood",
    "wuerze": "spice",
    "nuss": "nut",
    "nuesse": "nut",
    "nuts": "nut",
    "mandeln": "almond",
    "erdnussbutter": "peanut",
    "kakao": "chocolate",
    "cocoa": "chocolate",
    "milchschokolade": "chocolate",
    "waffel": "waffle",
    "gebaeck": "dough",
    "kaesekuchen": "cake",
    "vanilleeis": "ice_cream",
    "eiscreme": "ice_cream",
    "milcheis": "ice_cream",
    "milchshake": "milk",
    "creme": "cream",
    "lakritz": "liquorice",
    "lakritze": "liquorice",
    "licorice": "liquorice",
    "champagner": "champagne",
    "wein": "wine",
    "energydrink": "energy",
    "suessigkeit": "candy",
    "suessigkeiten": "candy",
    "weingummi": "gummy_bear",
    "bluetenhonig": "honey",
    "akazienhonig": "honey",
    "ananasringe": "pineapple",
    "melonenmix": "melon",
    "fruchtcocktail": "fruit_mix",
    "absinth": "anise",
    "zitrusnote": "lemon",
    "kuehlung": "cooling",
    "kuehle": "cooling",
    "kaelte": "cooling",
    "kiefernnadel": "pine",
    "kiefernnadeln": "pine",
    "tannennadel": "pine",
    "fichtennadeln": "pine",
}

# German display names; notes that are not listed show their English name in the dashboard
NOTE_LABELS_DE: dict[str, str] = {
    "lemon": "Zitrone",
    "lime": "Limette",
    "orange": "Orange",
    "grapefruit": "Grapefruit",
    "mandarin": "Mandarine",
    "blood_orange": "Blutorange",
    "strawberry": "Erdbeere",
    "raspberry": "Himbeere",
    "blueberry": "Blaubeere",
    "blackberry": "Brombeere",
    "cranberry": "Cranberry",
    "currant": "Johannisbeere",
    "forest_berry": "Waldbeeren",
    "cowberry": "Preiselbeere",
    "pomegranate": "Granatapfel",
    "peach": "Pfirsich",
    "apricot": "Aprikose",
    "cherry": "Kirsche",
    "plum": "Pflaume",
    "nectarine": "Nektarine",
    "mango": "Mango",
    "pineapple": "Ananas",
    "passion_fruit": "Maracuja",
    "banana": "Banane",
    "coconut": "Kokos",
    "lychee": "Litschi",
    "dragon_fruit": "Drachenfrucht",
    "apple": "Apfel",
    "double_apple": "Doppelapfel",
    "green_apple": "Grüner Apfel",
    "pear": "Birne",
    "quince": "Quitte",
    "watermelon": "Wassermelone",
    "melon": "Melone",
    "grape": "Traube",
    "white_grape": "Helle Traube",
    "mint": "Minze",
    "spearmint": "Grüne Minze",
    "peppermint": "Pfefferminze",
    "menthol": "Menthol",
    "ice": "Eis",
    "eucalyptus": "Eukalyptus",
    "cooling": "Kühlung",
    "vanilla": "Vanille",
    "cream": "Sahne",
    "caramel": "Karamell",
    "custard": "Pudding",
    "milk": "Milch",
    "yogurt": "Joghurt",
    "honey": "Honig",
    "ice_cream": "Eiscreme",
    "cookie": "Keks",
    "cake": "Kuchen",
    "waffle": "Waffel",
    "pie": "Pie",
    "cinnamon_roll": "Zimtschnecke",
    "hazelnut": "Haselnuss",
    "almond": "Mandel",
    "pistachio": "Pistazie",
    "chocolate": "Schokolade",
    "peanut": "Erdnuss",
    "walnut": "Walnuss",
    "nougat": "Nougat",
    "coffee": "Kaffee",
    "rose": "Rose",
    "jasmine": "Jasmin",
    "lavender": "Lavendel",
    "orange_blossom": "Orangenblüte",
    "elderflower": "Holunderblüte",
    "violet": "Veilchen",
    "basil": "Basilikum",
    "tea": "Tee",
    "green_tea": "Grüner Tee",
    "rosemary": "Rosmarin",
    "sage": "Salbei",
    "thyme": "Thymian",
    "fennel": "Fenchel",
    "cilantro": "Koriander",
    "pine": "Kiefer",
    "cactus": "Kaktus",
    "fruit_mix": "Früchtemix",
    "star_fruit": "Sternfrucht",
    "cucumber": "Gurke",
    "dough": "Teig",
    "cereal": "Cerealien",
    "mulberry": "Maulbeere",
    "rhubarb": "Rhabarber",
    "woodruff": "Waldmeister",
    "spice": "Gewürz",
    "tobacco": "Tabak",
    "cumin": "Kreuzkümmel",
    "sandalwood": "Sandelholz",
    "alcohol": "Alkohol",
    "cinnamon": "Zimt",
    "cardamom": "Kardamom",
    "anise": "Anis",
    "ginger": "Ingwer",
    "clove": "Nelke",
    "pepper": "Pfeffer",
    "cola": "Cola",
    "energy": "Energy",
    "lemonade": "Limonade",
    "ice_tea": "Eistee",
    "cocktail": "Cocktail",
    "prosecco": "Prosecco",
    "wine": "Wein",
    "bubblegum": "Kaugummi",
    "cotton_candy": "Zuckerwatte",
    "gummy_bear": "Gummibärchen",
    "marshmallow": "Marshmallow",
    "candy": "Bonbon",
    "lollipop": "Lutscher",
    "yuzu": "Yuzu",
    "gooseberry": "Stachelbeere",
    "fig": "Feige",
    "mangosteen": "Mangostane",
    "rambutan": "Rambutan",
    "jackfruit": "Jackfrucht",
    "physalis": "Physalis",
    "tiramisu": "Tiramisu",
    "popcorn": "Popcorn",
    "nut": "Nuss",
    "juniper": "Wacholder",
    "herbs": "Kräuter",
    "lemongrass": "Zitronengras",
    "hemp": "Hanf",
    "hibiscus": "Hibiskus",
    "saffron": "Safran",
    "wood": "Holz",
    "champagne": "Champagner",
    "liquorice": "Lakritz",
}

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def _key(text: str) -> str:
    """Lower-case, umlauts spelled out, everything else turned into underscores."""
    return _NON_ALNUM.sub("_", text.lower().translate(_UMLAUTS)).strip("_")


def normalize_note(text: str) -> str | None:
    """Return the canonical note for ``text`` or ``None`` if it is not known."""
    key = _key(text)
    if key in NOTES:
        return key
    return ALIASES.get(key)


def label_of(note: str, language: str = "en") -> str:
    """Display name of a canonical note in ``de`` or ``en``."""
    if language == "de" and note in NOTE_LABELS_DE:
        return NOTE_LABELS_DE[note]
    return "Iced tea" if note == "ice_tea" else note.replace("_", " ").capitalize()


def family_of(note: str) -> str:
    """Family of a canonical note (``other`` for unknown notes)."""
    return NOTES.get(note, (OTHER, 0.5))[0]


def versatility_of(note: str) -> float:
    """How easily a note combines with others (0..1)."""
    return NOTES.get(note, (OTHER, 0.5))[1]


def notes_from_name(name: str, max_words: int = 3) -> tuple[str, ...]:
    """Find the known notes in a product name, in order, without duplicates.

    ``"Peach Lemon Mint"`` gives ``("peach", "lemon", "mint")``; words that are not
    flavours (brand names, "Special Edition" …) are ignored.
    """
    words = _key(name).split("_") if _key(name) else []
    found: list[str] = []
    i = 0
    while i < len(words):
        for length in range(min(max_words, len(words) - i), 0, -1):
            note = normalize_note("_".join(words[i : i + length]))
            if note is not None:
                if note not in found:
                    found.append(note)
                i += length
                break
        else:
            i += 1
    return tuple(found)


def repeated_notes(note_lists: Iterable[Iterable[str]]) -> tuple[str, ...]:
    """Notes that two or more tobaccos of a mix bring along, in order of first appearance.

    Cooling notes and ``REPEAT_OK`` do not count: doubling them is normal.
    """
    lists = [tuple(notes) for notes in note_lists]
    seen: dict[str, int] = {}
    for notes in lists:
        for note in set(notes):
            if family_of(note) == COOLANT or note in REPEAT_OK:
                continue
            seen[note] = seen.get(note, 0) + 1
    order: list[str] = []
    for notes in lists:
        for note in notes:
            if seen.get(note, 0) >= 2 and note not in order:
                order.append(note)
    return tuple(order)
