"""Turn a full prescription description into a generic drug name.

"24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet" -> "metformin"
"Yaz 28 Day Pack"                                 -> "drospirenone / ethinyl estradiol"
"""
import re

# Products listed only by brand. Nothing in the text gives the generic name,
# so these have to be looked up.
BRANDS = {
    "camila": "norethindrone",
    "errin": "norethindrone",
    "jolivette": "norethindrone",
    "estrostep fe": "ethinyl estradiol / norethindrone",
    "levora": "ethinyl estradiol / levonorgestrel",
    "natazia": "dienogest / estradiol",
    "norinyl": "mestranol / norethindrone",
    "nuvaring": "ethinyl estradiol / etonogestrel",
    "ortho tri-cyclen": "ethinyl estradiol / norgestimate",
    "trinessa": "ethinyl estradiol / norgestimate",
    "seasonique": "ethinyl estradiol / levonorgestrel",
    "yaz": "drospirenone / ethinyl estradiol",
    "kyleena": "levonorgestrel",
    "liletta": "levonorgestrel",
    "mirena": "levonorgestrel",
    "verzenio": "abemaciclib",
    "pulmozyme": "dornase alfa",
}

# Words before the name: "NDA020503", "Abuse-Deterrent", "24 HR", "10 ML"
PREFIX = re.compile(r"^(nda\d+|abuse-deterrent|[\d.]+\s*(ml|hr|actuat))\s+")
# The strength and everything after it: " 500 mg extended release oral tablet"
STRENGTH = re.compile(r"\s+[\d.]+\s*(mg|unt|mcg|g|meq)\b.*$")
# Salt and form words after the name. They don't change which drug it is.
ENDING = re.compile(
    r"\s+(hydrochloride|hydrocholoride|sulfate|acetate|sodium|potassium|maleate|"
    r"monohydrate|bitartrate|propionate|succinate|hydrobromide|bromide|porcine|"
    r"modified|macrocrystals|transdermal patch)$"
)
# Here the "salt" word is part of the drug's real name.
KEEP_WHOLE = {"ferrous sulfate"}


def generic_name(description):
    text = re.sub(r"\[.*?\]", "", description.lower())  # drop [Brand]
    text = re.sub(r"\s+", " ", text).strip()

    for brand, generic in BRANDS.items():
        if re.match(rf"{re.escape(brand)}\b", text):
            return generic

    # " / " separates ingredients. A bare "/" does too, unless it is in "MG/ML".
    separator = r"\s+/\s+" if re.search(r"\d", text) else r"\s*/\s*"

    names = set()
    for part in re.split(separator, text):
        while PREFIX.match(part):
            part = PREFIX.sub("", part)
        part = STRENGTH.sub("", part).strip()
        while ENDING.search(part) and part not in KEEP_WHOLE:
            part = ENDING.sub("", part)
        names.add(part)

    # Sorted, so "A / B" and "B / A" count as the same combination.
    return " / ".join(sorted(names))
