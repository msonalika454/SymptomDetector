"""
model.py — lightweight symptom→disease predictor used by demo.py

This project originally referenced a RandomForest model, but the trained
artifact isn't present in the repository. To keep the demo runnable and
useful, this module provides a deterministic, explainable scorer based on
symptom overlap.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, log, sqrt
import re
from typing import Dict, Iterable, List, Sequence, Tuple, Optional


@dataclass(frozen=True)
class Disease:
    name: str
    severity: str
    description: str
    advice: str
    symptoms: Tuple[str, ...]


DISEASES: List[Disease] = [
    Disease(
        name="Common Cold",
        severity="Mild",
        description="A viral upper respiratory infection that usually resolves on its own.",
        advice="Rest, hydrate, and consider saline gargles/steam. Seek care if symptoms persist >10 days or worsen.",
        symptoms=("runny_nose", "nasal_congestion", "sneezing", "sore_throat", "cough", "fatigue"),
    ),
    Disease(
        name="Influenza (Flu)",
        severity="Moderate",
        description="A contagious viral illness causing fever, aches, and respiratory symptoms.",
        advice="Rest and fluids. Consider medical advice early if high risk or symptoms are severe.",
        symptoms=("fever", "chills", "body_ache", "headache", "dry_cough", "fatigue", "sore_throat"),
    ),
    Disease(
        name="COVID-19",
        severity="Moderate-High",
        description="A respiratory viral infection that can range from mild to severe illness.",
        advice="Monitor breathing and oxygen if possible. Seek urgent care for severe shortness of breath or chest pain.",
        symptoms=("fever", "dry_cough", "fatigue", "loss_of_smell", "loss_of_taste", "shortness_of_breath", "sore_throat"),
    ),
    Disease(
        name="Allergic Rhinitis",
        severity="Mild",
        description="Allergy-driven nasal inflammation causing sneezing and congestion.",
        advice="Avoid triggers; consider antihistamines or saline rinses. Seek care if persistent or associated with wheeze.",
        symptoms=("sneezing", "runny_nose", "nasal_congestion", "itching", "eye_redness"),
    ),
    Disease(
        name="Asthma Exacerbation",
        severity="High",
        description="Airway inflammation/bronchospasm causing shortness of breath and chest tightness.",
        advice="Use your reliever inhaler if prescribed. Seek urgent care if breathing difficulty is severe or not improving.",
        symptoms=("shortness_of_breath", "chest_tightness", "cough", "rapid_breathing"),
    ),
    Disease(
        name="Pneumonia",
        severity="High",
        description="Lung infection that can cause fever, cough, and breathing difficulty.",
        advice="Medical evaluation is recommended, especially with chest pain, rapid breathing, or high fever.",
        symptoms=("fever", "productive_cough", "shortness_of_breath", "chest_pain", "rapid_breathing", "fatigue"),
    ),
    Disease(
        name="Bronchitis",
        severity="Moderate",
        description="Inflammation of the bronchial tubes often causing a persistent cough.",
        advice="Rest and fluids; seek care if breathing worsens or fever is high/persistent.",
        symptoms=("cough", "productive_cough", "chest_tightness", "fatigue", "sore_throat"),
    ),
    Disease(
        name="Sinusitis",
        severity="Mild-Moderate",
        description="Inflammation/infection of the sinuses causing congestion and headache.",
        advice="Hydration and steam may help. Seek care for severe facial pain, high fever, or prolonged symptoms.",
        symptoms=("nasal_congestion", "runny_nose", "headache", "sore_throat", "fever"),
    ),
    Disease(
        name="Gastroenteritis (Stomach Bug)",
        severity="Moderate",
        description="Inflammation of the stomach/intestines causing vomiting and/or diarrhea.",
        advice="Oral rehydration is key. Seek care if dehydrated, bloody stool, or symptoms are severe/prolonged.",
        symptoms=("nausea", "vomiting", "diarrhea", "abdominal_pain", "fever", "loss_of_appetite"),
    ),
    Disease(
        name="Food Poisoning",
        severity="Moderate",
        description="Illness from contaminated food leading to vomiting/diarrhea and cramps.",
        advice="Hydrate and rest. Seek care for severe dehydration, persistent high fever, or blood in stool.",
        symptoms=("nausea", "vomiting", "diarrhea", "abdominal_pain", "fever"),
    ),
    Disease(
        name="Acid Reflux (GERD)",
        severity="Mild-Moderate",
        description="Backflow of stomach acid causing discomfort and sometimes nausea.",
        advice="Smaller meals; avoid triggers. Seek care if chest pain is severe or new.",
        symptoms=("abdominal_pain", "bloating", "nausea", "loss_of_appetite"),
    ),
    Disease(
        name="Hepatitis / Liver Inflammation",
        severity="High",
        description="Liver inflammation can cause jaundice and dark urine along with fatigue.",
        advice="Medical evaluation is recommended, especially with yellowing skin/eyes.",
        symptoms=("yellowing_skin", "dark_urine", "pale_stools", "abdominal_pain", "fatigue", "loss_of_appetite"),
    ),
    Disease(
        name="Urinary Tract Infection (UTI)",
        severity="Moderate",
        description="Infection of the urinary tract; may cause frequent urination and discomfort.",
        advice="Medical treatment may be needed. Seek care urgently if fever/back pain develops.",
        symptoms=("frequent_urination", "abdominal_pain", "fever", "fatigue"),
    ),
    Disease(
        name="Diabetes (Hyperglycemia)",
        severity="Chronic",
        description="High blood glucose can cause thirst and frequent urination; may require evaluation.",
        advice="If symptoms are new or severe, seek medical evaluation for blood sugar testing.",
        symptoms=("excessive_thirst", "frequent_urination", "fatigue", "weight_loss"),
    ),
    Disease(
        name="Migraine",
        severity="Moderate",
        description="A headache disorder often with nausea, light sensitivity, or dizziness.",
        advice="Rest in a dark room; hydrate. Seek care for sudden severe headache or neurological symptoms.",
        symptoms=("headache", "nausea", "dizziness", "blurred_vision", "insomnia"),
    ),
    Disease(
        name="Meningitis (Possible)",
        severity="High",
        description="Inflammation of the membranes around the brain/spinal cord; can be serious.",
        advice="Seek urgent medical care if you have fever with stiff neck and confusion.",
        symptoms=("fever", "stiff_neck", "headache", "confusion", "chills"),
    ),
    Disease(
        name="Dengue",
        severity="High",
        description="Mosquito-borne illness causing high fever, aches, and sometimes rash.",
        advice="Seek medical care for severe pain, bleeding, or persistent vomiting.",
        symptoms=("high_fever", "joint_pain", "body_ache", "skin_rash", "nausea", "fatigue"),
    ),
    Disease(
        name="Malaria",
        severity="High",
        description="Mosquito-borne parasitic infection with fever, chills, and sweats.",
        advice="Medical evaluation is important, especially with travel exposure.",
        symptoms=("high_fever", "chills", "night_sweats", "headache", "fatigue", "nausea"),
    ),
    Disease(
        name="Anxiety / Panic Episode",
        severity="Moderate-Chronic",
        description="Anxiety can cause physical symptoms like palpitations and shortness of breath.",
        advice="Slow breathing and grounding can help. Seek care if chest pain or severe symptoms occur.",
        symptoms=("anxiety", "palpitations", "shortness_of_breath", "dizziness", "insomnia", "chest_tightness"),
    ),
    Disease(
        name="Skin Allergy (Urticaria/Hives)",
        severity="Moderate",
        description="An allergic skin reaction causing itchy raised welts and redness/swelling.",
        advice="Consider antihistamines. Seek urgent care for swelling of lips/face or breathing difficulty.",
        symptoms=("hives", "itching", "redness", "swelling"),
    ),
]


# Build a stable, user-friendly symptom vocabulary (snake_case).
#
# demo.py offers a broader pick-list than what's strictly used by the disease
# definitions below, so we include a few extra symptoms to keep the UI usable.
_sym_set = {s for d in DISEASES for s in d.symptoms}
_sym_set.update(
    {
        "ear_pain",
        "back_pain",
        "muscle_weakness",
        "constipation",
        "swollen_lymph_nodes",
    }
)
ALL_SYMPTOMS: List[str] = sorted(_sym_set)


_WORD_RE = re.compile(r"[a-z]+")


def _tokenize(text: str) -> List[str]:
    if not text:
        return []
    return _WORD_RE.findall(text.lower())


def _tf(tokens: Sequence[str]) -> Dict[str, float]:
    d: Dict[str, float] = {}
    for t in tokens:
        d[t] = d.get(t, 0.0) + 1.0
    n = float(len(tokens) or 1)
    for k in list(d.keys()):
        d[k] = d[k] / n
    return d


def _dot(a: Dict[str, float], b: Dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(k, 0.0) for k, v in a.items())


def _norm(a: Dict[str, float]) -> float:
    return sqrt(sum(v * v for v in a.values())) or 1.0


def _cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
    return _dot(a, b) / (_norm(a) * _norm(b))


def _disease_text(d: Disease) -> str:
    # Add symptoms as words as well (split snake_case) for better matching.
    symptom_words = " ".join(s.replace("_", " ") for s in d.symptoms)
    return f"{d.name}. {d.description} {d.advice} {symptom_words}"


_DISEASE_DOC_TF: List[Dict[str, float]] = []
_IDF: Dict[str, float] = {}


def _build_text_index() -> None:
    global _DISEASE_DOC_TF, _IDF
    docs = [_tokenize(_disease_text(d)) for d in DISEASES]
    _DISEASE_DOC_TF = [_tf(toks) for toks in docs]

    df: Dict[str, int] = {}
    for toks in docs:
        for t in set(toks):
            df[t] = df.get(t, 0) + 1

    n_docs = len(docs) or 1
    # Smooth IDF.
    _IDF = {t: (log((n_docs + 1) / (c + 1)) + 1.0) for t, c in df.items()}


_build_text_index()


def _tfidf(tf_map: Dict[str, float]) -> Dict[str, float]:
    return {t: (v * _IDF.get(t, 1.0)) for t, v in tf_map.items()}


def _text_scores(free_text: str) -> List[float]:
    toks = _tokenize(free_text)
    if not toks:
        return [0.0 for _ in DISEASES]
    q = _tfidf(_tf(toks))
    docs = [_tfidf(tf_map) for tf_map in _DISEASE_DOC_TF]
    return [_cosine(q, dvec) for dvec in docs]


def _softmax(scores: Sequence[float]) -> List[float]:
    if not scores:
        return []
    m = max(scores)
    exps = [exp(s - m) for s in scores]
    z = sum(exps) or 1.0
    return [e / z for e in exps]


def predict(
    symptoms: Iterable[str],
    top_n: int = 5,
    free_text: Optional[str] = None,
    text_weight: float = 0.30,
) -> List[Dict[str, object]]:
    """
    Return top-N disease predictions.

    Output schema expected by demo.py:
      [{ disease, probability, severity, description, advice, matched_symptoms }]
    """
    given = [s.strip().lower().replace(" ", "_") for s in symptoms if str(s).strip()]
    given_set = set(given)

    # Overlap score: combine recall + precision to prefer strong matches but not overly broad diseases.
    symptom_scores: List[float] = []
    matched: List[List[str]] = []
    for d in DISEASES:
        ds = set(d.symptoms)
        inter = sorted(ds.intersection(given_set))
        matched.append(inter)
        if not given_set:
            symptom_scores.append(0.0)
            continue
        recall = len(inter) / max(len(ds), 1)
        precision = len(inter) / max(len(given_set), 1)
        score = 0.65 * recall + 0.35 * precision
        symptom_scores.append(score)

    txt = (free_text or "").strip()
    has_text = bool(txt)
    has_symptoms = bool(given_set)

    if has_text:
        t_scores = _text_scores(txt)
    else:
        t_scores = [0.0 for _ in DISEASES]

    if has_text and has_symptoms:
        w = max(0.0, min(1.0, float(text_weight)))
        raw_scores = [(1.0 - w) * s + w * t for s, t in zip(symptom_scores, t_scores)]
    elif has_text:
        raw_scores = t_scores
    else:
        raw_scores = symptom_scores

    probs = _softmax(raw_scores)

    ranked = sorted(
        range(len(DISEASES)),
        key=lambda i: (probs[i], raw_scores[i]),
        reverse=True,
    )
    top = ranked[: max(1, int(top_n))]

    results: List[Dict[str, object]] = []
    for i in top:
        d = DISEASES[i]
        results.append(
            {
                "disease": d.name,
                "probability": float(probs[i]),
                "severity": d.severity,
                "description": d.description,
                "advice": d.advice,
                "matched_symptoms": matched[i],
            }
        )
    return results


def predict_from_text(free_text: str, top_n: int = 5) -> List[Dict[str, object]]:
    """
    Convenience wrapper when you only have a description and no symptom list.
    """
    return predict([], top_n=top_n, free_text=free_text, text_weight=1.0)

