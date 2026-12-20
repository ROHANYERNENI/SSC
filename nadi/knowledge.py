"""The medical knowledge base.

Everything Nadi "knows" lives in this one file on purpose: a health
worker (or a doctor reviewing the project) should be able to read,
question and fix the numbers without touching the engine.

Priors and likelihoods are rough, hand-set estimates for a rural
Indian primary-care setting, not measured epidemiology. They are
good enough to rank a queue, which is the actual job here.
"""

# canonical symptom -> how a person might describe it.
# english first, then hinglish, then romanised telugu.
LEXICON = {
    "fever": ["fever", "temperature", "bukhar", "jvaram", "jwaram",
              "garam badan", "body garam", "vellu garam"],
    "chills": ["chills", "shivering", "thand lag", "kapkapi", "vanuku",
               "feeling cold"],
    "headache": ["headache", "head ache", "sir dard", "sar dard",
                 "talanoppi", "tala noppi"],
    "body_pain": ["body pain", "body pains", "badan dard", "sharir dard",
                  "ontlo noppi", "body ache", "muscle pain"],
    "joint_pain": ["joint pain", "jodon me dard", "joints pain",
                   "keellu noppi", "knees pain", "ghutno me dard"],
    "cough": ["cough", "khansi", "khasi", "daggu"],
    "breathlessness": ["breathless", "breathlessness", "shortness of breath",
                       "saans phool", "saans lene me takleef", "ayasam",
                       "oopiri andatledu", "difficulty breathing",
                       "breathing problem"],
    "chest_pain": ["chest pain", "seene me dard", "chaati dard",
                   "gunde noppi", "chest tightness", "seena dard"],
    "vomiting": ["vomiting", "vomit", "ulti", "vantulu", "vantulu avutunnayi"],
    "nausea": ["nausea", "jee michla", "vantiki vachinattu", "feeling sick"],
    "diarrhoea": ["diarrhoea", "diarrhea", "loose motions", "dast",
                  "virochanalu", "motions", "pet kharab"],
    "abdominal_pain": ["stomach pain", "pet dard", "pet me dard",
                       "kadupu noppi", "abdominal pain", "stomach ache"],
    "rash": ["rash", "daane", "skin rash", "pockulu", "red spots",
             "lal daane", "daddulu"],
    "weakness": ["weakness", "kamzori", "balahenata", "very tired",
                 "thakaan", "alasata", "no energy", "weak"],
    "dizziness": ["dizzy", "dizziness", "chakkar", "tala tiruguta",
                  "giddiness", "sir ghum"],
    "fainting": ["fainted", "fainting", "behosh", "sosha vachindi",
                 "collapsed", "passed out"],
    "confusion": ["confused", "confusion", "hosh nahi", "telivi ledu",
                  "not responding properly", "disoriented"],
    "seizures": ["seizure", "seizures", "fits", "mirgi", "valupu",
                 "convulsions"],
    "bleeding": ["bleeding", "khoon beh", "raktam", "blood coming",
                 "khoon aa raha", "nose bleed", "gums bleeding"],
    "swelling": ["swelling", "sujan", "vaapu", "swollen", "face swelling",
                 "pairon me sujan"],
    "sore_throat": ["sore throat", "gala kharab", "gale me dard",
                    "gonthu noppi", "throat pain"],
    "runny_nose": ["runny nose", "naak beh", "jalubu", "cold and cough",
                   "sardi", "blocked nose"],
    "weight_loss": ["weight loss", "vajan kam", "baruvu taggindi",
                    "losing weight", "patla ho gaya"],
    "night_sweats": ["night sweats", "raat ko paseena", "ratri chemata",
                     "sweating at night"],
    "thirst": ["very thirsty", "pyaas zyada", "daham ekkuva",
               "excessive thirst", "dry mouth", "munh sookh"],
    "reduced_urine": ["not urinating", "urine kam", "mootram ravatledu",
                      "peshab nahi", "no urine", "urine output low"],
    "burning_urination": ["burning urine", "peshab me jalan",
                          "mootram manta", "burning while urinating"],
    "yellow_eyes": ["yellow eyes", "aankhein peeli", "kallu pasupu",
                    "jaundice", "peeliya", "yellow skin"],
    "neck_stiffness": ["neck stiffness", "gardan akad", "meda bigusukundi",
                       "stiff neck", "cannot bend neck"],
    "snake_bite": ["snake bite", "snakebite", "saanp ne kata",
                   "pamu karichindi", "bitten by snake"],
    "wound": ["wound", "chot", "gaayam", "cut", "injury", "ghaav"],
    "palpitations": ["palpitations", "dil tez dhadak", "gunde vegam",
                     "heart racing", "dhak dhak"],
    "sweating": ["sweating", "paseena", "chemata", "cold sweat",
                 "thanda paseena"],
    "appetite_loss": ["no appetite", "bhook nahi", "aakali ledu",
                      "not eating", "khana nahi kha raha"],
    "ear_pain": ["ear pain", "kaan dard", "chevi noppi"],
    "back_pain": ["back pain", "kamar dard", "veepu noppi"],
    "eye_redness": ["red eyes", "aankhein lal", "kallu errga", "eye pain"],
    "pregnant": ["pregnant", "garbhavati", "pet se hai", "pregnancy"],
}

SYMPTOMS = sorted(LEXICON)


class Condition:
    def __init__(self, key, name, prior, severity, symptoms, next_steps):
        self.key = key
        self.name = name
        self.prior = prior          # rough share of clinic visits
        self.severity = severity    # 1 (mild) .. 5 (life threatening)
        self.symptoms = symptoms    # symptom -> P(symptom | condition)
        self.next_steps = next_steps

    def __repr__(self):
        return f"Condition({self.key})"


CONDITIONS = [
    Condition(
        "viral_fever", "Viral fever / common cold", 0.22, 1,
        {"fever": 0.8, "runny_nose": 0.7, "sore_throat": 0.6,
         "headache": 0.5, "body_pain": 0.5, "cough": 0.5,
         "weakness": 0.4, "chills": 0.2},
        ["Rest and fluids", "Paracetamol for fever",
         "Return if fever crosses 3 days or breathing gets hard"],
    ),
    Condition(
        "malaria", "Malaria", 0.10, 4,
        {"fever": 0.95, "chills": 0.85, "headache": 0.7,
         "body_pain": 0.6, "sweating": 0.6, "vomiting": 0.4,
         "weakness": 0.6, "appetite_loss": 0.5},
        ["Rapid malaria test today", "Do not wait for the next fever cycle",
         "Refer if vomiting everything or confused"],
    ),
    Condition(
        "dengue", "Dengue", 0.07, 4,
        {"fever": 0.95, "headache": 0.8, "body_pain": 0.8,
         "joint_pain": 0.7, "rash": 0.5, "eye_redness": 0.4,
         "vomiting": 0.4, "bleeding": 0.25, "weakness": 0.6,
         "chills": 0.3},
        ["NS1 / dengue test", "Plenty of fluids, watch urine output",
         "Avoid ibuprofen/aspirin", "Refer if bleeding or severe stomach pain"],
    ),
    Condition(
        "typhoid", "Typhoid", 0.06, 3,
        {"fever": 0.95, "headache": 0.7, "abdominal_pain": 0.6,
         "weakness": 0.7, "appetite_loss": 0.7, "diarrhoea": 0.4,
         "chills": 0.2,
         "vomiting": 0.3},
        ["Widal / blood culture if available",
         "Safe drinking water advice for the family",
         "Refer if fever beyond a week or severe abdominal pain"],
    ),
    Condition(
        "pneumonia", "Pneumonia", 0.07, 4,
        {"fever": 0.9, "cough": 0.9, "breathlessness": 0.7,
         "chest_pain": 0.3, "chills": 0.3, "weakness": 0.6, "appetite_loss": 0.5},
        ["Check oxygen saturation if a pulse oximeter is available",
         "Count respiratory rate", "Refer same day, especially children"],
    ),
    Condition(
        "gastro_dehydration", "Diarrhoea with dehydration", 0.11, 3,
        {"diarrhoea": 0.95, "vomiting": 0.6, "abdominal_pain": 0.6,
         "thirst": 0.7, "weakness": 0.6, "reduced_urine": 0.5,
         "dizziness": 0.4, "fever": 0.3},
        ["Start ORS immediately, small sips often",
         "Zinc for children", "Refer if no urine for 8+ hours or sunken eyes"],
    ),
    Condition(
        "anaemia", "Anaemia", 0.09, 2,
        {"weakness": 0.9, "dizziness": 0.6, "breathlessness": 0.4,
         "palpitations": 0.4, "headache": 0.4, "appetite_loss": 0.4},
        ["Check haemoglobin", "Iron-rich food counselling",
         "Iron tablets if prescribed", "Refer if breathless at rest"],
    ),
    Condition(
        "hypertensive_crisis", "Hypertensive crisis", 0.03, 5,
        {"headache": 0.8, "dizziness": 0.6, "chest_pain": 0.5,
         "breathlessness": 0.5, "confusion": 0.4, "vomiting": 0.4,
         "palpitations": 0.5},
        ["Measure BP immediately", "Keep patient seated and calm",
         "Refer to hospital now if BP very high or chest pain"],
    ),
    Condition(
        "heart_attack", "Possible heart attack", 0.03, 5,
        {"chest_pain": 0.9, "breathlessness": 0.7, "sweating": 0.7,
         "nausea": 0.5, "palpitations": 0.5, "dizziness": 0.4,
         "weakness": 0.5},
        ["Call ambulance / refer immediately",
         "Keep patient still, loosen clothing",
         "Aspirin only if trained and no allergy"],
    ),
    Condition(
        "snakebite", "Snakebite", 0.015, 5,
        {"snake_bite": 0.95, "swelling": 0.7, "weakness": 0.5,
         "vomiting": 0.4, "bleeding": 0.3, "dizziness": 0.4},
        ["Immobilise the limb, remove rings/bangles",
         "No tourniquet, no cutting, no herbs on the wound",
         "Transport to hospital with antivenom immediately"],
    ),
    Condition(
        "heat_stroke", "Heat stroke", 0.02, 5,
        {"fever": 0.9, "confusion": 0.7, "headache": 0.7,
         "dizziness": 0.6, "weakness": 0.7, "vomiting": 0.4,
         "thirst": 0.6},
        ["Move to shade, cool the body with wet cloth/fanning",
         "Small sips of water if conscious",
         "Refer immediately if confused or unconscious"],
    ),
    Condition(
        "tuberculosis", "Tuberculosis (TB)", 0.04, 3,
        {"cough": 0.9, "fever": 0.7, "weight_loss": 0.8,
         "night_sweats": 0.7, "weakness": 0.7, "appetite_loss": 0.7,
         "chest_pain": 0.3},
        ["Sputum test / CBNAAT referral",
         "Ask about cough duration (>2 weeks is a strong signal)",
         "Mask advice and household screening"],
    ),
    Condition(
        "asthma_attack", "Asthma attack", 0.04, 4,
        {"breathlessness": 0.95, "cough": 0.7, "chest_pain": 0.4,
         "weakness": 0.4},
        ["Sit upright, use inhaler/nebuliser if available",
         "Refer if lips look blue or cannot speak full sentences"],
    ),
    Condition(
        "meningitis", "Meningitis", 0.01, 5,
        {"fever": 0.95, "headache": 0.9, "neck_stiffness": 0.8,
         "vomiting": 0.6, "confusion": 0.6, "seizures": 0.3,
         "rash": 0.3},
        ["Refer to hospital immediately",
         "Do not delay for tests at the clinic"],
    ),
    Condition(
        "uti", "Urinary tract infection", 0.05, 2,
        {"burning_urination": 0.9, "fever": 0.5, "abdominal_pain": 0.5,
         "back_pain": 0.4, "weakness": 0.3},
        ["Urine test if available", "Plenty of water",
         "Refer if pregnant, or fever with back pain"],
    ),
    Condition(
        "pre_eclampsia", "Pre-eclampsia (pregnancy)", 0.015, 5,
        {"pregnant": 0.95, "headache": 0.8, "swelling": 0.7,
         "dizziness": 0.4, "vomiting": 0.3, "abdominal_pain": 0.3},
        ["Measure BP immediately", "Check urine protein if strips available",
         "Refer to hospital same day if BP high"],
    ),
    Condition(
        "jaundice_hepatitis", "Jaundice / hepatitis", 0.03, 3,
        {"yellow_eyes": 0.95, "weakness": 0.7, "appetite_loss": 0.7,
         "nausea": 0.6, "abdominal_pain": 0.5, "fever": 0.4,
         "vomiting": 0.4},
        ["Liver function test referral", "Avoid alcohol and heavy medicines",
         "Refer urgently if confused or very drowsy"],
    ),
]

CONDITION_BY_KEY = {c.key: c for c in CONDITIONS}

# background rate of each symptom across all clinic visits.
# used by the engine so common symptoms count for less evidence.
BACKGROUND = {}
for _c in CONDITIONS:
    for _s, _p in _c.symptoms.items():
        BACKGROUND[_s] = BACKGROUND.get(_s, 0) + _c.prior * _p
for _s in SYMPTOMS:
    BACKGROUND.setdefault(_s, 0.02)

# red flags: (symptoms that must all be present, level, message)
# these override the probabilities. some combinations should never
# wait in a queue just because a model said so.
RED_FLAGS = [
    ({"chest_pain", "breathlessness"}, "URGENT",
     "Chest pain with breathlessness - possible cardiac emergency"),
    ({"snake_bite"}, "URGENT",
     "Snakebite - needs hospital with antivenom, do not observe at clinic"),
    ({"fever", "neck_stiffness"}, "URGENT",
     "Fever with neck stiffness - possible meningitis"),
    ({"fever", "confusion"}, "URGENT",
     "Fever with confusion - possible severe infection or heat stroke"),
    ({"seizures"}, "URGENT", "Seizures reported"),
    ({"fainting", "chest_pain"}, "URGENT",
     "Fainted with chest pain - possible cardiac emergency"),
    ({"bleeding", "fever"}, "HIGH",
     "Bleeding with fever - check dengue warning signs"),
    ({"diarrhoea", "reduced_urine"}, "HIGH",
     "Diarrhoea with low urine output - dehydration risk"),
    ({"breathlessness"}, "HIGH",
     "Breathlessness on its own always gets seen early"),
    ({"pregnant", "bleeding"}, "URGENT",
     "Bleeding in pregnancy - refer immediately"),
    ({"pregnant", "headache", "swelling"}, "HIGH",
     "Headache and swelling in pregnancy - check BP for pre-eclampsia"),
    ({"confusion"}, "HIGH", "Confusion / altered behaviour reported"),
]
