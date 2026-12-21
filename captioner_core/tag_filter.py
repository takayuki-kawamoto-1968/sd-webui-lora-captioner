import re
from typing import List, Set

# 人物固有の特徴とみなす完全一致タグ
CHARACTER_EXACT_TAGS: Set[str] = {
    "1girl", "1boy", "solo", "female", "male", "mature female", "mature male",
    "loli", "shota", "petite", "tall", "muscular", "plump", "curvy", "slim",
    "freckles", "mole", "mole under eye", "mole under mouth", "scar", "tattoo",
    "fang", "fangs", "sharp teeth", "pointy ears", "long pointy ears",
    "animal ears", "cat ears", "fox ears", "dog ears", "rabbit ears", "wolf ears",
    "horns", "wings", "tail", "halo", "ahoge", "antenna hair",
    "twintails", "ponytail", "side ponytail", "high ponytail", "low ponytail",
    "braid", "braids", "twin braids", "french braid", "hair bun", "double bun",
    "bob cut", "hime cut", "pixie cut", "drill hair", "wavy hair", "curly hair",
    "straight hair", "messy hair", "spiky hair", "flipped hair", "hair over one eye",
    "hair between eyes", "sidelocks", "bangs", "blunt bangs", "parted bangs",
    "swept bangs", "crossed bangs", "forehead", "bare forehead",
    "thick eyebrows", "short eyebrows", "long eyelashes", "eyelashes",
    "tareme", "tsurime", "sanpaku", "heterochromia", "slit pupils",
    "small breasts", "medium breasts", "large breasts", "huge breasts", "flat chest",
    "pale skin", "dark skin", "tanned", "tan", "tanlines", "dark-skinned female",
    "facial hair", "beard", "mustache", "stubble", "goatee",
    "makeup", "lipstick", "eyeshadow", "nail polish",
}

# 人物固有の特徴とみなす正規表現パターン
CHARACTER_PATTERNS = [
    re.compile(r"\bhair\b"),
    re.compile(r"\beyes\b"),
    re.compile(r"\bpupils\b"),
    re.compile(r"\bbangs\b"),
    re.compile(r"\bbreasts\b"),
    re.compile(r"\bskin\b"),
    re.compile(r"\bears\b"),
    re.compile(r"\btail\b"),
    re.compile(r"\bhorns\b"),
    re.compile(r"\bwings\b"),
    re.compile(r"\beyebrows\b"),
    re.compile(r"\bmole\b"),
    re.compile(r"\bfreckles\b"),
    re.compile(r"\bscar\b"),
    re.compile(r"\bfangs?\b"),
    re.compile(r"\bbraids?\b"),
    re.compile(r"\bponytail\b"),
    re.compile(r"\btwintails\b"),
]

# 服装・装飾品の特徴とみなす完全一致タグ
CLOTHING_EXACT_TAGS: Set[str] = {
    "clothed", "casual", "formal", "uniform", "school uniform", "serafuku",
    "sailor collar", "blazer", "cardigan", "sweater", "turtleneck", "hoodie",
    "jacket", "coat", "trench coat", "overcoat", "cape", "capelet", "cloak",
    "poncho", "vest", "waistcoat", "suit", "business suit", "tuxedo",
    "shirt", "t-shirt", "polo shirt", "collared shirt", "dress shirt", "blouse",
    "tank top", "camisole", "crop top", "tube top", "halterneck", "off shoulder",
    "dress", "sundress", "wedding dress", "china dress", "maid", "maid headdress",
    "apron", "waist apron", "kimono", "yukata", "hakama", "obi", "sash",
    "skirt", "miniskirt", "pleated skirt", "pencil skirt", "long skirt", "plaid skirt",
    "pants", "jeans", "shorts", "denim shorts", "hotpants", "trousers", "leggings",
    "tights", "pantyhose", "stockings", "thighhighs", "kneehighs", "socks",
    "loose socks", "leg warmers", "garter straps", "garter belt",
    "shoes", "sneakers", "loafers", "boots", "knee boots", "high heels", "sandals",
    "slippers", "footwear", "mary janes", "uwabaki",
    "swimsuit", "one-piece swimsuit", "school swimsuit", "bikini", "lingerie",
    "underwear", "bra", "panties", "bodysuit", "leotard", "jumpsuit", "overalls",
    "armor", "breastplate", "gauntlets", "greaves",
    "hat", "cap", "beret", "beanie", "fedora", "sun hat", "straw hat", "witch hat",
    "helmet", "hood", "hood up", "hood down", "veil", "headband", "hairband",
    "hair ornament", "hairpin", "hairclip", "hair ribbon", "hair bow", "scrunchie",
    "necktie", "bowtie", "ribbon", "neck ribbon", "scarf", "muffler", "choker",
    "necklace", "pendant", "earrings", "bracelet", "bangle", "ring", "wristwatch",
    "glasses", "sunglasses", "eyewear", "monocle", "goggles", "eyepatch", "mask",
    "gloves", "fingerless gloves", "mittens", "wristbands", "cuffs",
    "belt", "suspenders", "buttons", "zipper", "pockets", "frills", "lace",
    "pleats", "plaid", "striped", "polka dot", "checkered", "floral print",
    "long sleeves", "short sleeves", "sleeveless", "puffy sleeves", "rolled up sleeves",
    "wide sleeves", "detached sleeves", "cleavage", "midriff", "bare shoulders",
    "navel", "zettai ryouiki", "collarbone",
}

# 服装・装飾品の特徴とみなす正規表現パターン
CLOTHING_PATTERNS = [
    re.compile(r"\bshirt\b"),
    re.compile(r"\bblouse\b"),
    re.compile(r"\bdress\b"),
    re.compile(r"\bskirt\b"),
    re.compile(r"\bpants\b"),
    re.compile(r"\bshorts\b"),
    re.compile(r"\bjeans\b"),
    re.compile(r"\bjacket\b"),
    re.compile(r"\bcoat\b"),
    re.compile(r"\bsweater\b"),
    re.compile(r"\bhoodie\b"),
    re.compile(r"\bcardigan\b"),
    re.compile(r"\bvest\b"),
    re.compile(r"\buniform\b"),
    re.compile(r"\bsuit\b"),
    re.compile(r"\bkimono\b"),
    re.compile(r"\byukata\b"),
    re.compile(r"\bapron\b"),
    re.compile(r"\bshoes?\b"),
    re.compile(r"\bboots?\b"),
    re.compile(r"\bsocks?\b"),
    re.compile(r"\bstockings\b"),
    re.compile(r"\bthighhighs\b"),
    re.compile(r"\bpantyhose\b"),
    re.compile(r"\btights\b"),
    re.compile(r"\bsleeves?\b"),
    re.compile(r"\bcollar\b"),
    re.compile(r"\bhat\b"),
    re.compile(r"\bcap\b"),
    re.compile(r"\bberet\b"),
    re.compile(r"\bgloves?\b"),
    re.compile(r"\bscarf\b"),
    re.compile(r"\bnecktie\b"),
    re.compile(r"\bbowtie\b"),
    re.compile(r"\bribbon\b"),
    re.compile(r"\bchoker\b"),
    re.compile(r"\bnecklace\b"),
    re.compile(r"\bearrings?\b"),
    re.compile(r"\bglasses\b"),
    re.compile(r"\bbelt\b"),
    re.compile(r"\barmor\b"),
    re.compile(r"\bbikini\b"),
    re.compile(r"\bswimsuit\b"),
    re.compile(r"\bfrills?\b"),
    re.compile(r"\brace\b"),
    re.compile(r"\blace\b"),
]


def is_character_feature(tag: str) -> bool:
    t = tag.strip().lower()
    if t in CHARACTER_EXACT_TAGS:
        return True
    # 髪飾りなど「hair」を含むが服装・装飾側のタグは除外しない
    if t in CLOTHING_EXACT_TAGS:
        return False
    return any(p.search(t) for p in CHARACTER_PATTERNS)


def is_clothing_feature(tag: str) -> bool:
    t = tag.strip().lower()
    if t in CLOTHING_EXACT_TAGS:
        return True
    return any(p.search(t) for p in CLOTHING_PATTERNS)


def build_initial_captions(
    general_tags: List[str],
    character_tags: List[str],
) -> tuple[str, str, str]:
    """
    戻り値: (standard_caption, char_lora_caption, cloth_lora_caption)
    """
    # 標準（全タグ：キャラ名＋一般タグ）
    all_tags = character_tags + general_tags

    # 人物 LoRA 用：既存キャラ名および人物特徴タグを除外
    char_lora_tags = [t for t in general_tags if not is_character_feature(t)]

    # 服装 LoRA 用：既存キャラ名および服装特徴タグを除外
    cloth_lora_tags = [t for t in general_tags if not is_clothing_feature(t)]

    return (
        ", ".join(all_tags),
        ", ".join(char_lora_tags),
        ", ".join(cloth_lora_tags),
    )