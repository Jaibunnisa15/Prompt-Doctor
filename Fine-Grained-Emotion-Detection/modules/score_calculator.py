"""
Module 4: Confidence Score Module
Processes and formats raw model confidence scores, certainty metrics, and emotion distributions.
Chapter 5.3 - Confidence Score Module
"""

from typing import List, Dict, Any, Optional
import math


def process_confidence_scores(
    predictions: List[Dict[str, Any]],
    top_k: Optional[int] = None
) -> Dict[str, Any]:
    """
    Normalizes and computes comparative metrics on the model's output scores.
    
    Args:
        predictions: List of dicts with 'label' and 'score'.
        top_k: Limit to top K results if specified.
        
    Returns:
        Structured dictionary with dominant emotion, formatted scores, certainty metrics.
    """
    if not predictions:
        return {
            "dominant": None,
            "all_scores": [],
            "top_scores": [],
            "certainty": "Unknown",
            "margin": 0.0,
            "entropy": 0.0
        }

    # Ensure sorted descending
    sorted_preds = sorted(predictions, key=lambda x: x["score"], reverse=True)
    
    formatted_scores = []
    for item in sorted_preds:
        label = item["label"].lower()
        score = float(item["score"])
        percentage = round(score * 100, 2)
        formatted_scores.append({
            "label": label,
            "display_name": label.capitalize(),
            "score": score,
            "percentage": percentage,
            "formatted": f"{percentage:.2f}%"
        })

    dominant = formatted_scores[0]
    
    # Calculate confidence margin between top 1 and top 2
    if len(formatted_scores) > 1:
        margin = round((dominant["score"] - formatted_scores[1]["score"]) * 100, 2)
    else:
        margin = round(dominant["score"] * 100, 2)

    # Calculate Shannon entropy (measuring prediction ambiguity)
    entropy = 0.0
    for item in sorted_preds:
        p = item["score"]
        if p > 1e-9:
            entropy -= p * math.log2(p)
    entropy = round(entropy, 3)

    # Classify Certainty Level
    if dominant["percentage"] >= 75.0:
        certainty = "High Confidence"
        certainty_badge = "success"
    elif dominant["percentage"] >= 45.0:
        certainty = "Moderate Confidence"
        certainty_badge = "warning"
    else:
        certainty = "Ambiguous / Mixed Emotions"
        certainty_badge = "info"

    top_scores = formatted_scores[:top_k] if top_k else formatted_scores

    return {
        "dominant": dominant,
        "all_scores": formatted_scores,
        "top_scores": top_scores,
        "margin": margin,
        "entropy": entropy,
        "certainty": certainty,
        "certainty_badge": certainty_badge
    }


def categorize_valence(dominant_emotion: str) -> Dict[str, str]:
    """
    Categorizes the fine-grained emotion into broader emotional valence (Positive, Negative, Ambivalent).
    """
    positive = {"joy", "love", "admiration", "amusement", "approval", "caring", "excitement", "gratitude", "optimism", "pride", "relief"}
    negative = {"sadness", "anger", "fear", "annoyance", "disappointment", "disapproval", "disgust", "embarrassment", "grief", "nervousness", "remorse"}
    
    dom = dominant_emotion.lower()
    if dom in positive:
        return {"valence": "Positive", "color": "#10B981", "desc": "Reflects constructive, affirming emotional energy."}
    elif dom in negative:
        return {"valence": "Negative", "color": "#EF4444", "desc": "Reflects distress, tension, or adverse feelings."}
    else:
        return {"valence": "Neutral / Dynamic", "color": "#6366F1", "desc": "Context-dependent or surprise-driven reaction."}
