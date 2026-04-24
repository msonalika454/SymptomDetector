from __future__ import annotations

from typing import Any, Dict, List

from flask import Flask, jsonify, render_template, request

import model


app = Flask(__name__)

MAX_SYMPTOMS = 25
MAX_SYMPTOM_LEN = 64
MAX_DESC_LEN = 2000


def _normalize_symptom(value: str) -> str:
    return value.strip().lower().replace(" ", "_")


@app.get("/")
def index():
    return render_template(
        "index.html",
        all_symptoms=model.ALL_SYMPTOMS,
    )


@app.post("/api/predict")
def api_predict():
    payload = request.get_json(silent=True) or {}
    symptoms_raw = payload.get("symptoms")
    description_raw = payload.get("description", "")

    if not isinstance(symptoms_raw, list):
        return jsonify({"error": "Invalid payload. Expected { symptoms: string[] }."}), 400

    if description_raw is None:
        description_raw = ""
    if not isinstance(description_raw, str):
        return jsonify({"error": "Invalid payload. 'description' must be a string."}), 400
    if len(description_raw) > MAX_DESC_LEN:
        description_raw = description_raw[:MAX_DESC_LEN]

    if len(symptoms_raw) == 0 and not description_raw.strip():
        return jsonify({"error": "Please provide symptoms and/or a description."}), 400

    if len(symptoms_raw) > MAX_SYMPTOMS:
        return (
            jsonify({"error": f"Too many symptoms (max {MAX_SYMPTOMS})."}),
            400,
        )

    normalized: List[str] = []
    ignored: List[str] = []
    for item in symptoms_raw:
        if not isinstance(item, str):
            continue
        if len(item) > MAX_SYMPTOM_LEN:
            ignored.append(item[:MAX_SYMPTOM_LEN])
            continue
        s = _normalize_symptom(item)
        if not s:
            continue
        if s in model.ALL_SYMPTOMS:
            normalized.append(s)
        else:
            ignored.append(s)

    normalized = sorted(set(normalized))

    if not normalized and not description_raw.strip():
        return (
            jsonify({"error": "No valid symptoms provided.", "ignored": ignored[:50]}),
            400,
        )

    results = model.predict(normalized, top_n=5, free_text=description_raw.strip() or None)

    response: Dict[str, Any] = {
        "symptoms": normalized,
        "ignored": ignored[:50],
        "description": description_raw.strip(),
        "predictions": results,
    }
    return jsonify(response)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
