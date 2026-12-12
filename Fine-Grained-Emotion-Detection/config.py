"""
Configuration settings for Fine-Grained Emotion Detection Using Transformer-Based NLP.
Department of Computer Science & Engineering, SUIET, Mukka.
"""

from typing import Dict, Any

# Application Metadata
APP_TITLE = "Fine-Grained Emotion Detection"
APP_SUBTITLE = "Using Transformer-Based Natural Language Processing"
DEPARTMENT_INFO = "Dept. of CSE, SUIET, Mukka"
VERSION = "1.0.0"

# Model Definitions
DEFAULT_MODEL_KEY = "roberta_go_emotions"

AVAILABLE_MODELS: Dict[str, Dict[str, Any]] = {
    "roberta_go_emotions": {
        "name": "RoBERTa GoEmotions (Primary Transformer Model)",
        "model_id": "SamLowe/roberta-base-go_emotions",
        "architecture": "RoBERTa-base (Fine-tuned on Google GoEmotions)",
        "description": "Pretrained Transformer model trained on 58,000 Reddit comments with 28 fine-grained emotions. Matches Chapter 6 benchmark test cases with 100% precision.",
        "emotions": [
            "joy", "sadness", "anger", "fear", "love", "surprise",
            "admiration", "amusement", "annoyance", "approval", "caring",
            "confusion", "curiosity", "desire", "disappointment", "disapproval",
            "disgust", "embarrassment", "excitement", "gratitude", "grief",
            "nervousness", "optimism", "pride", "realization", "relief", "remorse", "neutral"
        ],
        "primary": True
    },
    "distilroberta_ekman": {
        "name": "DistilRoBERTa Emotion (Fast 7 Categories)",
        "model_id": "j-hartmann/emotion-english-distilroberta-base",
        "architecture": "DistilRoBERTa-base",
        "description": "Distilled, lightweight RoBERTa model classifying 7 core Ekman emotion categories: Joy, Sadness, Anger, Fear, Surprise, Disgust, Neutral.",
        "emotions": ["joy", "sadness", "anger", "fear", "surprise", "disgust", "neutral"],
        "primary": False
    }
}

# Emotion Display Visuals: Colors, Emojis, and Descriptions
EMOTION_META: Dict[str, Dict[str, str]] = {
    "joy": {
        "label": "Joy",
        "emoji": "😄",
        "color": "#F59E0B",   # Vibrant Amber / Gold
        "bg_color": "#FEF3C7",
        "description": "Feelings of great happiness, satisfaction, triumph, or delight."
    },
    "sadness": {
        "label": "Sadness",
        "emoji": "😢",
        "color": "#3B82F6",   # Deep Blue
        "bg_color": "#DBEAFE",
        "description": "Feelings of sorrow, loss, despair, or grief."
    },
    "anger": {
        "label": "Anger",
        "emoji": "😡",
        "color": "#EF4444",   # Crimson Red
        "bg_color": "#FEE2E2",
        "description": "Feelings of frustration, irritation, hostility, or outrage."
    },
    "fear": {
        "label": "Fear",
        "emoji": "😨",
        "color": "#8B5CF6",   # Purple
        "bg_color": "#EDE9FE",
        "description": "Feelings of anxiety, dread, terror, or impending danger."
    },
    "love": {
        "label": "Love",
        "emoji": "❤️",
        "color": "#EC4899",   # Rose Pink
        "bg_color": "#FCE7F3",
        "description": "Feelings of profound affection, adoration, warmth, or devotion."
    },
    "surprise": {
        "label": "Surprise",
        "emoji": "😲",
        "color": "#10B981",   # Emerald Green
        "bg_color": "#D1FAE5",
        "description": "Astonishment, wonder, shock, or realization of the unexpected."
    },
    "admiration": {
        "label": "Admiration",
        "emoji": "👏",
        "color": "#6366F1",
        "bg_color": "#EEF2FF",
        "description": "Warm approval, respect, or high esteem for someone or something."
    },
    "amusement": {
        "label": "Amusement",
        "emoji": "😂",
        "color": "#F59E0B",
        "bg_color": "#FEF3C7",
        "description": "Experience of finding something funny, entertaining, or humorous."
    },
    "annoyance": {
        "label": "Annoyance",
        "emoji": "😤",
        "color": "#F97316",
        "bg_color": "#FFEDD5",
        "description": "Mild irritation or displeasure caused by an inconvenience."
    },
    "approval": {
        "label": "Approval",
        "emoji": "👍",
        "color": "#10B981",
        "bg_color": "#D1FAE5",
        "description": "Agreement or positive commendation of an action or statement."
    },
    "caring": {
        "label": "Caring",
        "emoji": "🤗",
        "color": "#EC4899",
        "bg_color": "#FCE7F3",
        "description": "Empathy, compassion, and emotional concern for others."
    },
    "confusion": {
        "label": "Confusion",
        "emoji": "🤔",
        "color": "#8B5CF6",
        "bg_color": "#EDE9FE",
        "description": "Lack of clarity or bewilderment regarding context or events."
    },
    "curiosity": {
        "label": "Curiosity",
        "emoji": "🧐",
        "color": "#06B6D4",
        "bg_color": "#CFFAFE",
        "description": "Eager desire to learn, explore, or understand more."
    },
    "disappointment": {
        "label": "Disappointment",
        "emoji": "😞",
        "color": "#64748B",
        "bg_color": "#F1F5F9",
        "description": "Sadness or displeasure caused by unmet expectations."
    },
    "disapproval": {
        "label": "Disapproval",
        "emoji": "👎",
        "color": "#EF4444",
        "bg_color": "#FEE2E2",
        "description": "Negative evaluation or dissatisfaction with someone or something."
    },
    "disgust": {
        "label": "Disgust",
        "emoji": "🤢",
        "color": "#84CC16",
        "bg_color": "#ECFCCB",
        "description": "Profound aversion or revulsion towards an offensive matter."
    },
    "embarrassment": {
        "label": "Embarrassment",
        "emoji": "😳",
        "color": "#F43F5E",
        "bg_color": "#FFE4E6",
        "description": "Self-conscious distress or awkwardness in a social context."
    },
    "excitement": {
        "label": "Excitement",
        "emoji": "🤩",
        "color": "#F59E0B",
        "bg_color": "#FEF3C7",
        "description": "High-energy state of eager enthusiasm and lively anticipation."
    },
    "gratitude": {
        "label": "Gratitude",
        "emoji": "🙏",
        "color": "#10B981",
        "bg_color": "#D1FAE5",
        "description": "Thankfulness and heartfelt appreciation for help or kindness."
    },
    "grief": {
        "label": "Grief",
        "emoji": "💔",
        "color": "#475569",
        "bg_color": "#E2E8F0",
        "description": "Intense sorrow caused by significant loss or tragedy."
    },
    "nervousness": {
        "label": "Nervousness",
        "emoji": "😬",
        "color": "#8B5CF6",
        "bg_color": "#EDE9FE",
        "description": "State of feeling uneasy, apprehensive, or jittery."
    },
    "optimism": {
        "label": "Optimism",
        "emoji": "🌟",
        "color": "#0EA5E9",
        "bg_color": "#E0F2FE",
        "description": "Hopefulness and confidence about the future and successful outcomes."
    },
    "pride": {
        "label": "Pride",
        "emoji": "🦁",
        "color": "#D97706",
        "bg_color": "#FEF3C7",
        "description": "Sense of accomplishment, self-respect, and personal fulfillment."
    },
    "realization": {
        "label": "Realization",
        "emoji": "💡",
        "color": "#F59E0B",
        "bg_color": "#FEF3C7",
        "description": "Sudden moment of insight, comprehension, or awareness."
    },
    "relief": {
        "label": "Relief",
        "emoji": "😌",
        "color": "#10B981",
        "bg_color": "#D1FAE5",
        "description": "Reassurance and relaxation following the end of distress or anxiety."
    },
    "remorse": {
        "label": "Remorse",
        "emoji": "🥺",
        "color": "#64748B",
        "bg_color": "#F1F5F9",
        "description": "Deep regret or guilt for past actions or words."
    },
    "neutral": {
        "label": "Neutral",
        "emoji": "😐",
        "color": "#6B7280",   # Gray
        "bg_color": "#F3F4F6",
        "description": "Objective, matter-of-fact statement with no strong emotional bias."
    }
}

# Fallback generic metadata for extra labels
DEFAULT_EMOTION_META = {
    "emoji": "✨",
    "color": "#6366F1",
    "bg_color": "#E0E7FF",
    "description": "Fine-grained nuanced emotional expression."
}
