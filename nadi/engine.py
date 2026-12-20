"""The inference engine: naive Bayes + red flags + triage scoring.

Why naive Bayes? It is simple enough to explain to a health
worker, fast enough for any old phone/laptop, and every number
in it can be inspected. The "naive" part (symptoms treated as
independent) is wrong in theory and fine in practice for ranking.

The output is NOT a diagnosis. It is a queue order plus reasons.
"""

import math
from dataclasses import dataclass, field

from .knowledge import BACKGROUND, CONDITIONS, RED_FLAGS

LEVELS = ["LOW", "MEDIUM", "HIGH", "URGENT"]
SMOOTHING = 0.01  # so a missing symptom never zeroes a condition out


@dataclass
class Assessment:
    level: str
    score: float                       # 0..100, higher = see sooner
    ranked: list                       # [(condition, probability), ...]
    red_flags: list = field(default_factory=list)
    reasons: list = field(default_factory=list)

    @property
    def top(self):
        return self.ranked[0] if self.ranked else (None, 0.0)


def assess(symptoms, negated=(), duration_days=None, severity="normal",
           age=None, sex=None):
    symptoms = set(symptoms)
    ranked = _posteriors(symptoms, set(negated))
    flags = _red_flags(symptoms)

    score, reasons = _score(ranked, symptoms, duration_days,
                            severity, age)
    level = _level(round(score, 1))

    # red flags can only push a patient up the queue, never down
    for flag_level, _ in flags:
        if LEVELS.index(flag_level) > LEVELS.index(level):
            level = flag_level
    reasons = [message for _, message in flags] + reasons
    if any(flag_level == "URGENT" for flag_level, _ in flags):
        score = max(score, 85.0)
    elif level == "URGENT" and score < 75:
        score = max(score, 75.0)
    elif level == "HIGH" and score < 50:
        score = max(score, 50.0)

    return Assessment(level=level, score=round(min(score, 100), 1),
                      ranked=ranked, red_flags=flags, reasons=reasons)


# context flags, not evidence: being pregnant changes thresholds
# and red flags, but it shouldn't make one condition 100% certain
CONTEXT_SYMPTOMS = {"pregnant"}


def _posteriors(symptoms, negated):
    symptoms = symptoms - CONTEXT_SYMPTOMS
    log_scores = []
    for cond in CONDITIONS:
        logp = math.log(cond.prior)
        for symptom in symptoms:
            p = cond.symptoms.get(symptom, SMOOTHING)
            logp += math.log(p)
        for symptom in negated:
            # "no fever" is evidence too, just weaker evidence
            p = cond.symptoms.get(symptom, SMOOTHING)
            logp += 0.5 * math.log(max(1 - p, SMOOTHING))
        log_scores.append((cond, logp))

    peak = max(s for _, s in log_scores)
    weights = [(c, math.exp(s - peak)) for c, s in log_scores]
    total = sum(w for _, w in weights) or 1.0
    ranked = sorted(((c, w / total) for c, w in weights),
                    key=lambda x: -x[1])
    return ranked


def _red_flags(symptoms):
    hits = []
    for needed, level, message in RED_FLAGS:
        if needed <= symptoms:
            hits.append((level, message))
    # keep the strongest version of overlapping flags only
    hits.sort(key=lambda h: -LEVELS.index(h[0]))
    return hits[:3]


def _score(ranked, symptoms, duration_days, severity, age):
    reasons = []
    # expected severity: sum over conditions of P(cond) * severity.
    # a 60% chance of something dangerous outranks a 90% chance
    # of something mild, which is exactly how triage should feel.
    expected = sum(prob * cond.severity for cond, prob in ranked)
    score = expected / 5 * 70

    top_cond, top_prob = ranked[0]
    reasons.append(
        f"Most consistent with {top_cond.name} "
        f"({top_prob:.0%} of the probability mass)")
    for symptom in _key_symptoms(top_cond, symptoms):
        reasons.append(f"'{symptom.replace('_', ' ')}' points towards "
                       f"{top_cond.name}")

    if severity == "severe":
        score += 8
        reasons.append("Patient describes symptoms as severe")
    elif severity == "mild":
        score -= 5

    if duration_days is not None:
        if duration_days >= 14:
            score += 8
            reasons.append(f"Symptoms for {duration_days:.0f} days - "
                           "long duration needs investigation")
        elif duration_days >= 5:
            score += 5
            reasons.append(f"Symptoms for {duration_days:.0f} days "
                           "without settling")

    if age is not None:
        if age < 5:
            score += 10
            reasons.append(f"Child under 5 (age {age}) - seen earlier")
        elif age > 60:
            score += 7
            reasons.append(f"Elderly patient (age {age}) - seen earlier")

    if "pregnant" in symptoms:
        score += 5
        reasons.append("Pregnant - lower threshold for referral")

    return max(score, 0.0), reasons


def _key_symptoms(cond, symptoms):
    # symptoms that are much more likely under this condition than
    # in the general clinic population = the informative ones
    scored = []
    for symptom in symptoms - CONTEXT_SYMPTOMS:
        p = cond.symptoms.get(symptom, SMOOTHING)
        lift = p / max(BACKGROUND.get(symptom, 0.02), 0.005)
        if lift > 2.5:
            scored.append((lift, symptom))
    return [s for _, s in sorted(scored, reverse=True)[:3]]


def _level(score):
    if score >= 75:
        return "URGENT"
    if score >= 45:
        return "HIGH"
    if score >= 28:
        return "MEDIUM"
    return "LOW"
