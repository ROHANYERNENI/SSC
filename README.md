# Nadi

**An offline AI triage companion for rural health workers.**

> *Nadi* means "pulse" in Hindi and Telugu. Checking the pulse is the oldest
> triage tool there is. This is my attempt at a digital one.

## Why I built this

Most AI health tools quietly assume three things: internet, an API
key, and a patient who describes symptoms in clean English. A rural
clinic in India often has none of those. What it has is a queue of
40 people, one health worker, and patients saying things like
*"3 din se bukhar hai, thand lag rahi hai"* or
*"jvaram ledu, kaani daggu undi"*.

The hard question in that queue isn't really "what disease is this?"
It's **"who needs to be seen first?"** That's the question Nadi
answers. It ranks the queue, explains its reasoning in plain words,
and works completely offline on whatever old laptop the clinic has.
No accounts, no cloud, no patient data leaving the building.

## Try it

No dependencies. Python 3.9+ standard library only.

```bash
git clone <this-repo>
cd nadi
python3 -m nadi demo
```

```
Loading sample patients into a demo queue...

Queue after everyone arrives (note the order is NOT arrival order):
  1. Ramesh       [URGENT]    score 85.0   Possible heart attack
  2. Kiran        [URGENT]    score 85.0   Snakebite
  3. Sita         [HIGH]        score 74.2   Pre-eclampsia (pregnancy)
  4. Imran        [HIGH]        score 52.0   Diarrhoea with dehydration
  5. Lakshmi      [HIGH]        score 50.0   Malaria
  6. Venkatesh    [HIGH]        score 50.0   Tuberculosis (TB)
  7. Anitha       [LOW]          score 14.0   Viral fever / common cold
  8. Priya        [LOW]          score 9.0    Viral fever / common cold
```

Assess one patient (Hinglish works):

```bash
python3 -m nadi assess "3 din se bukhar hai, thand lag rahi hai, sir dard bhi"
```

Run a real queue, or the dashboard:

```bash
python3 -m nadi add Ramesh "seene me dard hai, saans phool raha hai"
python3 -m nadi queue
python3 -m nadi next
python3 -m nadi serve              # then open http://localhost:8000
```

## How it works

```
patient's words -> parser -> engine -> queue (SQLite) -> CLI / dashboard
 (EN/Hinglish/     symptoms    Bayes +     re-prioritises    sickest first
  Telugu)          + negations red flags   + aging
```

**Parser** (`nadi/parser.py`) - longest-phrase matching over a
hand-built lexicon in three languages. It handles negations
(*"bukhar nahi hai"*, *"jvaram ledu"*), durations (*"3 din se"*,
*"2 hafte"*), severity words, and age/sex. Deliberately simple:
when it gets something wrong, you can see exactly why.

**Engine** (`nadi/engine.py`) - naive Bayes, written from scratch:

```
P(condition | symptoms) ~ P(condition) x product of P(symptom | condition)
```

computed in log space so nothing underflows. Negated symptoms count
as weaker negative evidence. The triage score is the *expected
severity* - sum of P(condition) x severity(condition) - because a 60%
chance of something dangerous should outrank a 90% chance of
something mild. On top of the probabilities sits a **red-flag
layer**: chest pain + breathlessness, snakebite, fever + neck
stiffness and friends escalate to URGENT no matter what the model
says. Some combinations should never wait in a queue just because
a probability said so.

Every assessment comes with reasons, not just a number:

```
why this priority:
  - Chest pain with breathlessness - possible cardiac emergency
  - Most consistent with Possible heart attack (97% of the probability mass)
  - 'sweating' points towards Possible heart attack
```

**Knowledge base** (`nadi/knowledge.py`) - 17 conditions that
actually show up in rural India (malaria, dengue, typhoid,
pneumonia, TB, snakebite, heat stroke, pre-eclampsia, etc.) with
priors, symptom likelihoods, severity and next steps. It all lives
in one readable file on purpose: a doctor reviewing this project
should be able to argue with the numbers without reading the engine.

**Queue** (`nadi/queue.py`) - SQLite, one file, survives power
cuts. Order is always recomputed from score + waiting time
(patients gain a little priority every minute, so nobody medium
waits forever behind new arrivals).

**Dashboard** (`nadi/dashboard.py`) - stdlib `http.server`, one
page, big readable cards. Meant to run on the clinic laptop or a
phone hotspot.

## Tests

```bash
python3 -m unittest discover -s tests
# all tests pass
```

Parser tests cover all three languages and negations; engine tests
cover red-flag overrides, probability sanity and queue ordering;
security tests cover XSS escaping, CSRF, rate limits, oversized
bodies, SQL injection, security headers, and that no emoji (in
fact, no non-ASCII at all) exists anywhere in the codebase.

## Security and hosting

The dashboard binds localhost by default and is meant to sit
behind a reverse proxy that terminates HTTPS (Caddy gives free
automatic certificates). In the app itself: HTML escaping
everywhere, CSRF tokens on forms, parameterised SQL, per-IP
rate limits, request size caps, strict security headers
(CSP, HSTS when HTTPS, frame denial, nosniff), an optional
dashboard password via `NADI_DASHBOARD_PASSWORD`, and a
`/healthz` endpoint that exposes no patient data.

[DEPLOY.md](DEPLOY.md) has the full free-hosting walkthrough
(AWS EC2 on credits/free tier, security group, systemd, Caddy
HTTPS, billing alarms), ready-made configs in `deploy/`, a
checklist mapping each attack class - SSL stripping, request
smuggling, XSS, SQL injection, CSRF, clickjacking, slowloris -
to its mitigation, and an honest list of what is still not
covered. Nothing is hack-proof; this is defence in depth.

## Honest limitations

- **This is a triage aid, not a diagnosis.** It decides queue
  order and suggests next steps. Clinical judgement always wins,
  and the app says so on every screen.
- The priors and likelihoods are rough hand-set estimates, not
  measured epidemiology. They're good enough to rank a queue;
  they are not good enough to publish.
- Naive Bayes assumes symptoms are independent. They aren't.
  It works anyway for ranking, which is a known and slightly
  embarrassing property of naive Bayes.
- The lexicon covers common phrasings in Hinglish and romanised
  Telugu. Real patients will find ways to say things it misses.
  Every miss is a one-line fix in `knowledge.py`.
- No vitals yet (BP, SpO2, temperature). A Rs. 500 pulse oximeter
  reading would improve this more than any model tweak.

## What I'd build next

- [ ] Vitals input (BP / SpO2 / temperature) feeding the red flags
- [ ] Voice input for health workers who'd rather speak than type
- [ ] Telugu script (not just romanised) + Hindi script
- [ ] Learn priors from a clinic's own anonymised visit history
- [ ] Print a referral slip with the reasoning trace

## Project structure

```
nadi/
|-- nadi/
|   |-- knowledge.py   # conditions, lexicon, red flags (edit me!)
|   |-- parser.py      # EN / Hinglish / Telugu symptom parsing
|   |-- engine.py      # naive Bayes + red flags + scoring
|   |-- queue.py       # SQLite patient queue with aging
|   |-- cli.py         # assess / add / queue / next / demo / serve
|   `-- dashboard.py   # stdlib web dashboard
|-- data/sample_patients.json
|-- deploy/            # systemd + Caddy/nginx configs
|-- DEPLOY.md          # free hosting + security checklist
`-- tests/             # stdlib unittest
```

Built by a CS student who thinks the most useful AI is the kind
that still works when the internet doesn't.
