"""Turn what a patient actually says into structured symptoms.

People in a clinic queue do not say "I present with pyrexia".
They say "3 din se bukhar hai, sir dard bhi, ulti nahi hui".
So this parser handles english + hinglish + romanised telugu,
negations ("bukhar nahi hai", "jvaram ledu"), durations
("3 din se", "2 weeks"), severity words and basic age/sex.

It is deliberately simple: longest-phrase matching over the
lexicon in knowledge.py. No ML model, works offline, and when it
gets something wrong you can see exactly why.
"""

import re
from dataclasses import dataclass, field

from .knowledge import LEXICON

NEGATIONS = {"no", "not", "nahi", "nahin", "ledu", "without",
             "never", "illa", "kadu"}
SEVERE_WORDS = {"severe", "bahut", "zyada", "jada", "ekkuva", "chala",
                "very", "extreme", "unbearable", "tez"}
MILD_WORDS = {"mild", "halka", "halki", "konchem", "slight", "thoda"}

DURATION_UNITS = {
    "din": 1, "day": 1, "days": 1, "rojulu": 1, "roju": 1,
    "hafte": 7, "hafta": 7, "week": 7, "weeks": 7, "varalu": 7,
    "mahina": 30, "month": 30, "months": 30, "nelalu": 30,
    "ghante": 0.04, "hour": 0.04, "hours": 0.04, "gantalu": 0.04,
}


@dataclass
class Parsed:
    symptoms: set = field(default_factory=set)
    negated: set = field(default_factory=set)
    duration_days: float = None
    severity: str = "normal"     # mild | normal | severe
    age: int = None
    sex: str = None              # "M" | "F"
    raw: str = ""


def _phrases():
    # longest first so "saans phool" wins over shorter overlaps
    pairs = []
    for symptom, phrases in LEXICON.items():
        for phrase in phrases:
            pairs.append((phrase, symptom))
    return sorted(pairs, key=lambda p: -len(p[0]))


PHRASES = _phrases()


def parse(text):
    if not text:
        return Parsed(raw=text or "")
    lowered = " " + re.sub(r"[^a-z0-9, ]", " ", text.lower()) + " "
    lowered = re.sub(r"\s+", " ", lowered)
    result = Parsed(raw=text)

    for phrase, symptom in PHRASES:
        idx = lowered.find(" " + phrase)
        if idx == -1:
            continue
        if symptom in result.symptoms or symptom in result.negated:
            continue
        if _is_negated(lowered, idx, len(phrase)):
            result.negated.add(symptom)
        else:
            result.symptoms.add(symptom)

    result.duration_days = _duration(lowered)
    result.severity = _severity(lowered)
    result.age = _age(lowered)
    result.sex = _sex(lowered)
    return result


def _is_negated(text, idx, phrase_len):
    # check a small window on both sides: "no fever" and
    # "bukhar nahi hai" are both common ways to say it.
    # commas and "but" end the clause, so a negation in the
    # previous clause doesn't leak into this one.
    before = text[max(0, idx - 24):idx].split(",")[-1].split()[-2:]
    after = text[idx + phrase_len:idx + phrase_len + 24] \
        .split(",")[0].split()[:2]
    if "but" in after:
        after = after[:after.index("but")]
    return bool(NEGATIONS & set(before + after))


def _duration(text):
    best = None
    for num, unit in re.findall(r"(\d+(?:\.\d+)?)\s*([a-z]+)", text):
        if unit in DURATION_UNITS:
            days = float(num) * DURATION_UNITS[unit]
            if best is None or days > best:
                best = days
    # "kal se" / "ninna nunchi" = since yesterday, roughly
    if best is None and ("kal se" in text or "ninna" in text):
        best = 1.0
    return best


def _severity(text):
    words = set(text.split())
    if words & SEVERE_WORDS:
        return "severe"
    if words & MILD_WORDS:
        return "mild"
    return "normal"


def _age(text):
    m = re.search(r"(\d{1,3})\s*(?:saal|years? old|yrs?|samvatsaralu|"
                  r"age|umar|vayasu)", text)
    if m:
        age = int(m.group(1))
        return age if 0 < age < 120 else None
    m = re.search(r"age\s*(?:is\s*)?(\d{1,3})", text)
    return int(m.group(1)) if m else None


def _sex(text):
    if re.search(r"\b(female|woman|girl|aurat|ladki|mahila|ammayi|"
                 r"adavadu|pregnant|garbhavati)\b", text):
        return "F"
    if re.search(r"\b(male|man|boy|aadmi|ladka|abbayi|magavadu)\b", text):
        return "M"
    return None
