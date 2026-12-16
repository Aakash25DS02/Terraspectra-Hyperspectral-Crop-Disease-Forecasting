
def generate_assistant_response(question: str, zone: dict | None = None) -> dict:
    """
    Generate transparent, rule-based crop monitoring guidance.

    This service does not use a trained ML model or generate
    actual crop disease predictions.
    """

    normalized_question = question.strip().lower()

    if not normalized_question:
        return {
            "answer": "Please enter a question about crop monitoring.",
            "source": "rule_based_assistant",
            "prediction_status": "not_available",
        }

    if zone:
        zone_name = zone.get("zone", "Selected zone")
        risk_score = zone.get("score")
        risk_level = zone.get("risk", "unknown")
        disease = zone.get("disease", "not specified")

        zone_context = (
            f"{zone_name} has a displayed sample risk score of "
            f"{risk_score}, risk category '{risk_level}', "
            f"and disease classification '{disease}'. "
        )
    else:
        zone_context = ""

    if any(word in normalized_question for word in ["monitor", "monitoring", "check"]):
        guidance = (
            "Monitor crop leaves regularly for discoloration, spots, "
            "wilting, and unusual growth. Compare observations across "
            "farm zones, record changes over time, and inspect suspicious "
            "areas in the field. Confirm suspected disease with suitable "
            "field or laboratory assessment."
        )

    elif any(word in normalized_question for word in ["hyperspectral", "spectral", "bands"]):
        guidance = (
            "Hyperspectral imaging captures reflected light across many "
            "narrow wavelength bands. Changes in spectral patterns can "
            "help identify crop stress that may not be visible to the "
            "human eye. A validated dataset and trained model are needed "
            "to classify diseases reliably."
        )

    elif any(word in normalized_question for word in ["score", "risk", "highest"]):
        guidance = (
            "A risk score is a numerical indicator used to prioritize "
            "field inspection. Higher displayed scores can be treated "
            "as a reason for closer monitoring in this demonstration. "
            "They are not verified disease probabilities or live ML predictions."
        )

    elif any(word in normalized_question for word in ["disease", "fungal", "bacterial", "viral"]):
        guidance = (
            "Crop disease symptoms can include leaf spots, yellowing, "
            "wilting, lesions, and abnormal growth. These symptoms alone "
            "cannot confirm a disease. Inspect affected plants and seek "
            "expert confirmation before taking treatment decisions."
        )

    elif any(word in normalized_question for word in ["confidence", "accuracy"]):
        guidance = (
            "The displayed confidence values are demonstration values. "
            "They are not measured model confidence or validated accuracy. "
            "Reliable confidence estimates require a trained model and "
            "evaluation on independent data."
        )

    else:
        guidance = (
            "I can provide general guidance about crop monitoring, "
            "hyperspectral imaging, disease symptoms, and risk scores. "
            "Please ask a more specific question."
        )

    answer = (
        f"{zone_context}{guidance} "
        "Note: TerraSpectra currently uses demonstration data for these "
        "zone values. Its trained ML prediction pipeline is not yet configured."
    )

    return {
        "answer": answer,
        "source": "rule_based_assistant",
        "prediction_status": "not_available",
        "uses_demo_data": True,
    }
