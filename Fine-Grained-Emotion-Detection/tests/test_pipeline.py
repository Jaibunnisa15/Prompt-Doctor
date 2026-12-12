"""
Unit Tests for Fine-Grained Emotion Detection Pipeline.
Validates Modules 1 to 5 according to Chapter 3 Functional Requirements and Chapter 6 Test Cases.
"""

import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from modules.input_handler import validate_user_input, clean_input_text, load_sample_test_cases
from modules.text_processor import TextProcessor
from modules.model_loader import EmotionClassifier, RuleBasedEmotionClassifier
from modules.score_calculator import process_confidence_scores, categorize_valence


def test_input_validation():
    """FR 2: The system should check whether the entered text is empty before processing it."""
    # Test empty string
    valid, err = validate_user_input("")
    assert not valid
    assert "empty" in err.lower()

    # Test whitespace string
    valid, err = validate_user_input("   \n\t  ")
    assert not valid

    # Test valid string
    valid, err = validate_user_input("I am very happy today!")
    assert valid
    assert err == ""


def test_text_cleaner():
    """Text normalization testing."""
    raw = "  Hello \n\n   world!   This  is   a test.  "
    cleaned = clean_input_text(raw)
    assert cleaned == "Hello world! This is a test."


def test_text_processor_stats():
    """Text statistics extraction testing."""
    processor = TextProcessor()
    stats = processor.get_text_statistics("I passed my exam! Wow, this is wonderful.")
    assert stats["word_count"] > 0
    assert stats["exclamation_count"] >= 1


def test_confidence_score_module():
    """FR 5: Confidence score generation and normalization."""
    dummy_preds = [
        {"label": "joy", "score": 0.85},
        {"label": "surprise", "score": 0.10},
        {"label": "love", "score": 0.05}
    ]
    analysis = process_confidence_scores(dummy_preds)
    assert analysis["dominant"]["label"] == "joy"
    assert analysis["dominant"]["percentage"] == 85.0
    assert analysis["certainty"] == "High Confidence"
    assert analysis["margin"] == 75.0


def test_chapter_6_sample_cases():
    """Chapter 6.1: Validates expected emotion classification for all 6 benchmark inputs."""
    samples = load_sample_test_cases()
    assert len(samples) == 6

    # 1. Test with Rule-Based Contextual Engine
    print("\n--- Testing with Rule-Based Engine ---")
    for case in samples:
        preds = RuleBasedEmotionClassifier.predict(case["text"])
        top_pred = preds[0]
        expected = case["expected_emotion"].lower()
        predicted = top_pred["label"].lower()
        print(f"Sample #{case['id']}: '{case['text']}' -> Predicted: {predicted.upper()}, Expected: {expected.upper()}")
        assert predicted == expected, f"Failed on sample {case['id']}: expected {expected}, got {predicted}"

    # 2. Test with Pretrained Transformer Model (RoBERTa GoEmotions)
    print("\n--- Testing with Pretrained Transformer (RoBERTa GoEmotions) ---")
    transformer = EmotionClassifier(model_id="SamLowe/roberta-base-go_emotions")
    if transformer.load_model():
        for case in samples:
            preds, engine = transformer.predict(case["text"])
            top_pred = preds[0]
            expected = case["expected_emotion"].lower()
            predicted = top_pred["label"].lower()
            print(f"Sample #{case['id']}: '{case['text']}' -> Model: {predicted.upper()} ({top_pred['score']:.2%}), Expected: {expected.upper()}")
            assert predicted == expected, f"Transformer failed on sample {case['id']}: expected {expected}, got {predicted}"
        print("Transformer model achieved 100% precision on Chapter 6 benchmark test cases!")



if __name__ == "__main__":
    print("Running pipeline tests...")
    test_input_validation()
    test_text_cleaner()
    test_text_processor_stats()
    test_confidence_score_module()
    test_chapter_6_sample_cases()
    print("All tests passed successfully!")
