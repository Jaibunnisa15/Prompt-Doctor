"""
Unit and Integration Tests for Fine-Grained Emotion Detection
Tests model loading, inference accuracy on test cases, text statistics, and entropy calculation.
"""

import math
from app import (
    load_emotion_model_pipeline,
    analyze_text_statistics,
    compute_shannon_entropy,
    generate_tone_explanation,
    MODEL_ID,
    EMOTION_CONFIG,
    SAMPLE_GALLERY
)

def test_pipeline_loading_and_inference():
    print("Testing pipeline loading...")
    classifier, device, err = load_emotion_model_pipeline()
    assert err is None, f"Model loading failed: {err}"
    assert classifier is not None, "Classifier pipeline is None"
    print(f"Model loaded successfully on {device}")

    # Test joyful sentence
    joy_text = "I am so happy and ecstatic! Everything is wonderful!"
    preds = classifier(joy_text, truncation=True, max_length=512)
    scores = preds[0] if isinstance(preds[0], list) else preds
    scores.sort(key=lambda x: x["score"], reverse=True)
    top_label = scores[0]["label"].lower()
    print(f"Inference on Joy text: Top emotion is '{top_label}' ({scores[0]['score']:.4f})")
    assert top_label == "joy", f"Expected joy, got {top_label}"

    # Test angry sentence
    anger_text = "I am furious, infuriated, and utterly outraged at this terrible treatment!"
    preds = classifier(anger_text, truncation=True, max_length=512)
    scores = preds[0] if isinstance(preds[0], list) else preds
    scores.sort(key=lambda x: x["score"], reverse=True)
    top_label = scores[0]["label"].lower()
    print(f"Inference on Anger text: Top emotion is '{top_label}' ({scores[0]['score']:.4f})")
    assert top_label == "anger", f"Expected anger, got {top_label}"

def test_text_statistics():
    print("Testing text statistics...")
    sample = "Hello world! This is a test sentence. Is it working?"
    stats = analyze_text_statistics(sample)
    assert stats["words"] == 10, f"Expected 10 words, got {stats['words']}"
    assert stats["sentences"] == 3, f"Expected 3 sentences, got {stats['sentences']}"
    assert stats["chars_total"] == len(sample)
    print("Text statistics passed:", stats)

def test_entropy_and_explanation():
    print("Testing entropy and tone explanation...")
    # Decisive distribution (low entropy)
    decisive_probs = [0.95, 0.02, 0.01, 0.01, 0.005, 0.003, 0.002]
    h_low = compute_shannon_entropy(decisive_probs)
    assert h_low < 1.0, f"Expected low entropy < 1.0, got {h_low}"
    
    top3 = [
        {"display_name": "Joy", "percentage": 95.0},
        {"display_name": "Surprise", "percentage": 2.0},
        {"display_name": "Neutral", "percentage": 1.0}
    ]
    explanation = generate_tone_explanation(top3, h_low)
    assert "strong, decisive tone of Joy" in explanation
    print("Entropy & explanation test passed. Explanation snippet:", explanation[:80])

if __name__ == "__main__":
    print("=" * 60)
    print("Running Fine-Grained Emotion Detection Automated Test Suite")
    print("=" * 60)
    test_pipeline_loading_and_inference()
    test_text_statistics()
    test_entropy_and_explanation()
    print("=" * 60)
    print("ALL TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)
