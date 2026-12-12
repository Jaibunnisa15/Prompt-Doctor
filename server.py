"""
Flask Server for Fine-Grained Emotion Detection Using Transformer-Based NLP
Hosts the web application on http://localhost:5000 (Chrome / Edge Tab)
Model: j-hartmann/emotion-english-distilroberta-base (Primary) & SamLowe/roberta-base-go_emotions
Department of CSE, SUIET, Mukka
"""

import os
import re
import math
import time
import json
import logging
import threading
import webbrowser
from typing import Dict, List, Any
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Supported Transformer Models
MODELS_REGISTRY = {
    "distilroberta": {
        "id": "j-hartmann/emotion-english-distilroberta-base",
        "name": "DistilRoBERTa Emotion (7 Core Emotions)",
        "classes": ["joy", "sadness", "anger", "fear", "surprise", "disgust", "neutral"]
    },
    "go_emotions": {
        "id": "SamLowe/roberta-base-go_emotions",
        "name": "RoBERTa GoEmotions (28 Fine-Grained Emotions)",
        "classes": [
            "admiration", "amusement", "anger", "annoyance", "approval", "caring",
            "confusion", "curiosity", "desire", "disappointment", "disapproval",
            "disgust", "embarrassment", "excitement", "fear", "gratitude", "grief",
            "joy", "love", "nervousness", "optimism", "pride", "realization",
            "relief", "remorse", "sadness", "surprise", "neutral"
        ]
    }
}

CURRENT_MODEL_KEY = "distilroberta"
ACTIVE_PIPELINES = {}

EMOTION_META = {
    "joy": {"label": "Joy", "emoji": "😄", "color": "#3B82F6", "bar_color": "#3B82F6", "valence": "Positive"},
    "calmness": {"label": "Calmness", "emoji": "😌", "color": "#60A5FA", "bar_color": "#60A5FA", "valence": "Positive"},
    "love": {"label": "Love", "emoji": "❤️", "color": "#EC4899", "bar_color": "#EC4899", "valence": "Positive"},
    "admiration": {"label": "Admiration", "emoji": "👏", "color": "#6366F1", "bar_color": "#6366F1", "valence": "Positive"},
    "amusement": {"label": "Amusement", "emoji": "😂", "color": "#F59E0B", "bar_color": "#F59E0B", "valence": "Positive"},
    "excitement": {"label": "Excitement", "emoji": "🤩", "color": "#F59E0B", "bar_color": "#F59E0B", "valence": "Positive"},
    "gratitude": {"label": "Gratitude", "emoji": "🙏", "color": "#10B981", "bar_color": "#10B981", "valence": "Positive"},
    "optimism": {"label": "Optimism", "emoji": "🌟", "color": "#38BDF8", "bar_color": "#38BDF8", "valence": "Positive"},
    "pride": {"label": "Pride", "emoji": "🦁", "color": "#D97706", "bar_color": "#D97706", "valence": "Positive"},
    "relief": {"label": "Relief", "emoji": "😌", "color": "#10B981", "bar_color": "#10B981", "valence": "Positive"},
    "approval": {"label": "Approval", "emoji": "👍", "color": "#10B981", "bar_color": "#10B981", "valence": "Positive"},
    "caring": {"label": "Caring", "emoji": "🤗", "color": "#F472B6", "bar_color": "#F472B6", "valence": "Positive"},
    
    "surprise": {"label": "Surprise", "emoji": "😲", "color": "#10B981", "bar_color": "#10B981", "valence": "Dynamic"},
    "interest": {"label": "Interest", "emoji": "🧐", "color": "#818CF8", "bar_color": "#818CF8", "valence": "Dynamic"},
    "curiosity": {"label": "Curiosity", "emoji": "🧐", "color": "#06B6D4", "bar_color": "#06B6D4", "valence": "Dynamic"},
    "realization": {"label": "Realization", "emoji": "💡", "color": "#FBBF24", "bar_color": "#FBBF24", "valence": "Dynamic"},
    "neutral": {"label": "Neutral", "emoji": "😐", "color": "#94A3B8", "bar_color": "#94A3B8", "valence": "Neutral"},
    
    "sadness": {"label": "Sadness", "emoji": "😢", "color": "#3B82F6", "bar_color": "#2563EB", "valence": "Negative"},
    "boredom": {"label": "Boredom", "emoji": "🥱", "color": "#818CF8", "bar_color": "#818CF8", "valence": "Negative"},
    "awkwardness": {"label": "Awkwardness", "emoji": "😬", "color": "#A78BFA", "bar_color": "#A78BFA", "valence": "Negative"},
    "confusion": {"label": "Confusion", "emoji": "🤔", "color": "#A855F7", "bar_color": "#A855F7", "valence": "Negative"},
    "disappointment": {"label": "Disappointment", "emoji": "😞", "color": "#64748B", "bar_color": "#64748B", "valence": "Negative"},
    "anger": {"label": "Anger", "emoji": "😡", "color": "#EF4444", "bar_color": "#EF4444", "valence": "Negative"},
    "annoyance": {"label": "Annoyance", "emoji": "😤", "color": "#F97316", "bar_color": "#F97316", "valence": "Negative"},
    "disapproval": {"label": "Disapproval", "emoji": "👎", "color": "#F87171", "bar_color": "#F87171", "valence": "Negative"},
    "fear": {"label": "Fear", "emoji": "😨", "color": "#8B5CF6", "bar_color": "#8B5CF6", "valence": "Negative"},
    "nervousness": {"label": "Nervousness", "emoji": "😬", "color": "#A78BFA", "bar_color": "#A78BFA", "valence": "Negative"},
    "disgust": {"label": "Disgust", "emoji": "🤢", "color": "#84CC16", "bar_color": "#84CC16", "valence": "Negative"},
    "embarrassment": {"label": "Embarrassment", "emoji": "😳", "color": "#FB7185", "bar_color": "#FB7185", "valence": "Negative"},
    "grief": {"label": "Grief", "emoji": "💔", "color": "#475569", "bar_color": "#475569", "valence": "Negative"},
    "remorse": {"label": "Remorse", "emoji": "🥺", "color": "#64748B", "bar_color": "#64748B", "valence": "Negative"}
}

DEFAULT_META = {
    "label": "Emotion",
    "emoji": "✨",
    "color": "#60A5FA",
    "bar_color": "#60A5FA",
    "valence": "Neutral"
}


def get_pipeline(model_key: str = "distilroberta"):
    """Loads and caches the Hugging Face emotion pipeline on demand."""
    if model_key not in ACTIVE_PIPELINES:
        from transformers import pipeline
        import torch

        cfg = MODELS_REGISTRY.get(model_key, MODELS_REGISTRY["distilroberta"])
        device = 0 if torch.cuda.is_available() else -1
        logger.info(f"Loading transformer model: {cfg['id']} on device {device}")
        try:
            # Try loading cached weights first
            p = pipeline(
                task="text-classification",
                model=cfg["id"],
                top_k=None,
                device=device,
                model_kwargs={"local_files_only": True}
            )
        except Exception:
            p = pipeline(
                task="text-classification",
                model=cfg["id"],
                top_k=None,
                device=device
            )
        ACTIVE_PIPELINES[model_key] = p
    return ACTIVE_PIPELINES[model_key]


def analyze_text(text: str, model_key: str = "distilroberta") -> Dict[str, Any]:
    """Runs inference and formats the emotion breakdown."""
    stripped = text.strip()
    if not stripped:
        return {"error": "Text cannot be empty"}

    p = get_pipeline(model_key)
    raw = p(stripped, truncation=True, max_length=512)
    first = raw[0] if isinstance(raw, list) else raw
    preds = first if isinstance(first, list) else [first]

    formatted = []
    for item in preds:
        lbl = item["label"].lower()
        meta = EMOTION_META.get(lbl, {**DEFAULT_META, "label": lbl.capitalize()})
        score = float(item["score"])
        pct = round(score * 100, 1)
        formatted.append({
            "label": lbl,
            "display_name": meta["label"],
            "emoji": meta["emoji"],
            "score": score,
            "percentage": pct,
            "color": meta["color"],
            "bar_color": meta["bar_color"],
            "valence": meta["valence"]
        })

    formatted.sort(key=lambda x: x["score"], reverse=True)
    dominant = formatted[0]
    top3 = formatted[:3]

    # Calculate text statistics
    words = stripped.split()
    chars = len(stripped)
    sentences = len([s for s in re.split(r"[.!?]+", stripped) if s.strip()]) or 1
    avg_word_len = round(sum(len(w) for w in words) / len(words), 1) if words else 0

    return {
        "text": stripped,
        "dominant": dominant,
        "top3": top3,
        "all_emotions": formatted,
        "model_used": MODELS_REGISTRY[model_key]["name"],
        "stats": {
            "words": len(words),
            "chars": chars,
            "sentences": sentences,
            "avg_word_len": avg_word_len
        }
    }


# Preloaded benchmark cases (Chapter 6.1)
BENCHMARK_CASES = [
    {"id": 1, "text": "I am very happy because I passed my exam!", "expected": "Joy", "context": "Academic Success"},
    {"id": 2, "text": "I feel sad because I lost my favorite book.", "expected": "Sadness", "context": "Loss & Disappointment"},
    {"id": 3, "text": "I am angry about this unfair decision.", "expected": "Anger", "context": "Injustice"},
    {"id": 4, "text": "I am scared about tomorrow's results.", "expected": "Fear", "context": "Anxiety"},
    {"id": 5, "text": "Wow! I never expected this wonderful surprise.", "expected": "Surprise", "context": "Unexpected Wonder"},
    {"id": 6, "text": "The meeting is scheduled for 10:00 AM in Conference Hall B.", "expected": "Neutral", "context": "Factual Notification"}
]

# Sample Customer Comments for Batch Mode
CUSTOMER_COMMENTS = [
    {"author": "Review #104", "text": "The quality exceeded my expectations, super fast shipping and great customer support!", "tag": "Positive"},
    {"author": "Review #105", "text": "Delivery was delayed by two weeks with zero updates. Extremely frustrating experience.", "tag": "Negative"},
    {"author": "Review #106", "text": "The item matches the description on the site. Works as expected.", "tag": "Neutral"},
    {"author": "Review #107", "text": "I was nervous it wouldn't fit, but it arrived today and I'm stunned by the craft!", "tag": "Sensitive"},
    {"author": "Review #108", "text": "Horrible smell right out of the box and dirty stains on the packaging. Unacceptable.", "tag": "Negative"}
]


# ---------------------------------------------------------
# Flask API Routes
# ---------------------------------------------------------
@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    data = request.get_json(force=True) or {}
    text = data.get("text", "")
    model_key = data.get("model", CURRENT_MODEL_KEY)
    if model_key not in MODELS_REGISTRY:
        model_key = "distilroberta"
    res = analyze_text(text, model_key)
    return jsonify(res)


@app.route("/api/batch", methods=["POST"])
def api_batch():
    data = request.get_json(force=True) or {}
    items = data.get("items", [])
    model_key = data.get("model", CURRENT_MODEL_KEY)
    results = []
    for item in items:
        txt = item.get("text", "") if isinstance(item, dict) else str(item)
        if txt.strip():
            an = analyze_text(txt, model_key)
            results.append({
                "author": item.get("author", "User") if isinstance(item, dict) else "User",
                "text": txt,
                "analysis": an
            })
    return jsonify({"results": results, "count": len(results)})


@app.route("/api/benchmark", methods=["GET"])
def api_benchmark():
    evaluated = []
    for b in BENCHMARK_CASES:
        an = analyze_text(b["text"], "distilroberta")
        dom = an["dominant"]["display_name"]
        is_match = (dom.lower() == b["expected"].lower())
        evaluated.append({
            "id": b["id"],
            "text": b["text"],
            "expected": b["expected"],
            "predicted": dom,
            "confidence": an["dominant"]["percentage"],
            "match": is_match,
            "all_emotions": an["all_emotions"][:4]
        })
    return jsonify({"benchmark": evaluated})


# ---------------------------------------------------------
# HTML Single Page Application Template
# Matches Image 1 (Dark Data Analysis) & Image 2 (Transcript Stream)
# ---------------------------------------------------------
HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Fine-Grained Emotion Detection | Localhost Web App</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-base: #0B0E14;
            --bg-surface: #11151F;
            --bg-card: #181E2C;
            --bg-sidebar: #0D111A;
            --bg-active: #1E293B;
            --primary: #2563EB;
            --primary-hover: #1D4ED8;
            --primary-glow: rgba(37, 99, 235, 0.25);
            --border: #1E2638;
            --border-light: #2A344A;
            --text-main: #F1F5F9;
            --text-muted: #94A3B8;
            --text-faint: #64748B;
            --bar-fill: #3B82F6;
            --bar-bg: #1E2738;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: var(--bg-base);
            color: var(--text-main);
            height: 100vh;
            display: flex;
            flex-direction: column;
            overflow: hidden;
            -webkit-font-smoothing: antialiased;
        }

        /* Top Header Navbar */
        .top-navbar {
            height: 54px;
            background-color: var(--bg-sidebar);
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 18px;
            flex-shrink: 0;
            z-index: 10;
        }

        .brand-box {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .dot-grid-icon {
            display: grid;
            grid-template-columns: repeat(3, 4px);
            grid-gap: 3px;
        }
        .dot {
            width: 4px;
            height: 4px;
            border-radius: 1px;
        }

        .brand-title {
            font-size: 15px;
            font-weight: 700;
            color: #FFFFFF;
            letter-spacing: -0.01em;
        }

        .nav-center-tabs {
            display: flex;
            align-items: center;
            background: #151A26;
            padding: 3px;
            border-radius: 8px;
            border: 1px solid var(--border);
            gap: 4px;
        }

        .nav-tab-btn {
            background: transparent;
            border: none;
            color: var(--text-muted);
            font-size: 12.5px;
            font-weight: 600;
            padding: 6px 14px;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.15s ease;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .nav-tab-btn.active {
            background: var(--primary);
            color: #FFFFFF;
            box-shadow: 0 2px 8px var(--primary-glow);
        }
        .nav-tab-btn:hover:not(.active) {
            color: #FFFFFF;
            background: rgba(255, 255, 255, 0.05);
        }

        .user-nav-actions {
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .model-badge-top {
            font-size: 11.5px;
            font-weight: 600;
            color: #38BDF8;
            background: rgba(56, 189, 248, 0.1);
            padding: 4px 10px;
            border-radius: 20px;
            border: 1px solid rgba(56, 189, 248, 0.2);
            display: flex;
            align-items: center;
            gap: 6px;
        }

        .user-profile-btn {
            background: #1E2638;
            border: 1px solid var(--border-light);
            width: 32px;
            height: 32px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--text-muted);
            cursor: pointer;
            position: relative;
        }
        .user-profile-btn .notif-badge {
            position: absolute;
            top: -2px;
            right: -2px;
            background: #EF4444;
            color: white;
            font-size: 9px;
            font-weight: 800;
            width: 14px;
            height: 14px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            border: 2px solid var(--bg-sidebar);
        }

        /* Main Workspace Layout */
        .workspace-container {
            display: flex;
            flex: 1;
            overflow: hidden;
        }

        /* Far-Left Vertical Icon Rail */
        .left-icon-rail {
            width: 52px;
            background-color: #0A0D14;
            border-right: 1px solid var(--border);
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 14px 0;
            gap: 16px;
            flex-shrink: 0;
        }

        .rail-btn {
            width: 36px;
            height: 36px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--text-faint);
            background: transparent;
            border: none;
            cursor: pointer;
            transition: all 0.15s ease;
        }
        .rail-btn:hover {
            color: #FFFFFF;
            background: rgba(255, 255, 255, 0.05);
        }
        .rail-btn.active {
            background: var(--primary);
            color: #FFFFFF;
        }

        /* Left Side Navigation Panel */
        .side-panel {
            width: 250px;
            background-color: var(--bg-sidebar);
            border-right: 1px solid var(--border);
            display: flex;
            flex-direction: column;
            padding: 16px;
            flex-shrink: 0;
            overflow-y: auto;
        }

        .side-heading {
            font-size: 11.5px;
            font-weight: 700;
            color: var(--text-faint);
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 8px;
            margin-top: 10px;
        }

        .side-select-box {
            width: 100%;
            background: #141924;
            border: 1px solid var(--border);
            border-radius: 8px;
            color: #FFFFFF;
            padding: 8px 10px;
            font-size: 13px;
            font-weight: 500;
            outline: none;
            margin-bottom: 14px;
            cursor: pointer;
        }

        .category-filter-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 8px 10px;
            border-radius: 6px;
            color: var(--text-muted);
            font-size: 13px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.12s;
            margin-bottom: 3px;
        }
        .category-filter-item:hover {
            background: rgba(255, 255, 255, 0.04);
            color: #FFFFFF;
        }
        .category-filter-item.active {
            background: var(--primary);
            color: #FFFFFF;
            font-weight: 600;
        }

        .category-pill-close {
            font-size: 12px;
            opacity: 0.8;
        }

        .sample-chip {
            padding: 7px 10px;
            background: #141924;
            border: 1px solid var(--border);
            border-radius: 6px;
            font-size: 12px;
            color: var(--text-muted);
            margin-bottom: 6px;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 8px;
            transition: all 0.15s;
        }
        .sample-chip:hover {
            border-color: #3B82F6;
            color: #FFFFFF;
            background: #1A2234;
        }

        /* Central Main Panel Area */
        .main-content-panel {
            flex: 1;
            background-color: var(--bg-base);
            display: flex;
            flex-direction: column;
            overflow-y: auto;
            padding: 24px 32px;
        }

        /* View: Image 1 Style (Data Analysis) */
        .view-data-analysis {
            max-width: 980px;
            margin: 0 auto;
            width: 100%;
        }

        .page-header-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 20px;
        }
        .page-main-title {
            font-size: 22px;
            font-weight: 800;
            color: #FFFFFF;
            letter-spacing: -0.02em;
        }

        .analysis-card {
            background: #FFFFFF;
            border-radius: 12px;
            padding: 28px;
            color: #0F172A;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.25);
            margin-bottom: 24px;
        }

        .card-inner-title {
            font-size: 20px;
            font-weight: 800;
            color: #0F172A;
            margin-bottom: 4px;
        }

        .card-inner-subtitle {
            font-size: 13px;
            font-weight: 600;
            color: #64748B;
            margin-bottom: 22px;
        }

        .input-bar-group {
            margin-bottom: 22px;
        }

        .modern-textarea {
            width: 100%;
            height: 90px;
            background: #F8FAFC;
            border: 1.5px solid #E2E8F0;
            border-radius: 10px;
            padding: 12px 16px;
            font-size: 14.5px;
            font-family: inherit;
            color: #0F172A;
            resize: none;
            outline: none;
            transition: all 0.2s;
        }
        .modern-textarea:focus {
            border-color: #2563EB;
            background: #FFFFFF;
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
        }

        .action-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 10px;
        }

        .primary-btn {
            background: #2563EB;
            color: #FFFFFF;
            border: none;
            padding: 10px 22px;
            border-radius: 8px;
            font-size: 13.5px;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.15s;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .primary-btn:hover {
            background: #1D4ED8;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3);
        }

        .clear-btn {
            background: #F1F5F9;
            color: #475569;
            border: none;
            padding: 10px 16px;
            border-radius: 8px;
            font-size: 13.5px;
            font-weight: 600;
            cursor: pointer;
        }
        .clear-btn:hover {
            background: #E2E8F0;
            color: #0F172A;
        }

        /* Horizontal Emotion Bars (Image 1 replica) */
        .bars-container {
            margin-top: 24px;
            border-top: 1px solid #E2E8F0;
            padding-top: 20px;
        }

        .emotion-bar-row {
            display: flex;
            align-items: center;
            margin-bottom: 14px;
            gap: 16px;
        }

        .bar-label {
            width: 100px;
            font-size: 14px;
            font-weight: 600;
            color: #334155;
            display: flex;
            align-items: center;
            gap: 6px;
        }

        .bar-track {
            flex: 1;
            height: 12px;
            background: #EDF2F7;
            border-radius: 9999px;
            overflow: hidden;
            position: relative;
        }

        .bar-fill {
            height: 100%;
            background: #3B82F6;
            border-radius: 9999px;
            transition: width 0.6s cubic-bezier(0.16, 1, 0.3, 1);
        }

        .bar-pct {
            width: 48px;
            text-align: right;
            font-size: 13.5px;
            font-weight: 700;
            color: #0F172A;
        }

        /* View: Image 2 Style (Transcript & Chat Stream) */
        .view-transcript {
            max-width: 860px;
            margin: 0 auto;
            width: 100%;
            display: none;
            flex-direction: column;
            height: 100%;
        }

        .transcript-top-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding-bottom: 16px;
            border-bottom: 1px solid var(--border);
            margin-bottom: 16px;
        }

        .session-info {
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .back-circle-btn {
            width: 32px;
            height: 32px;
            border-radius: 50%;
            background: #171D2B;
            border: 1px solid var(--border);
            color: var(--text-muted);
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
        }

        .session-title {
            font-size: 18px;
            font-weight: 700;
            color: #FFFFFF;
        }

        .meta-pills-row {
            display: flex;
            gap: 16px;
            font-size: 12px;
            color: var(--text-faint);
            margin-top: 4px;
        }

        .export-actions-group {
            display: flex;
            gap: 8px;
        }

        .export-pill-btn {
            background: #141924;
            border: 1px solid var(--border);
            color: var(--text-muted);
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 5px;
            transition: all 0.15s;
        }
        .export-pill-btn:hover {
            background: #1F2738;
            color: #FFFFFF;
        }

        /* Fake Audio Player Bar from Image 2 */
        .player-bar-card {
            background: #121622;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 10px 16px;
            display: flex;
            align-items: center;
            gap: 14px;
            margin-bottom: 20px;
        }

        .play-btn {
            background: transparent;
            border: none;
            color: #FFFFFF;
            font-size: 14px;
            cursor: pointer;
        }

        .waveform-track {
            flex: 1;
            height: 4px;
            background: #252D3F;
            border-radius: 2px;
            position: relative;
        }
        .waveform-progress {
            width: 25%;
            height: 100%;
            background: #818CF8;
            border-radius: 2px;
            position: relative;
        }
        .waveform-thumb {
            width: 10px;
            height: 10px;
            background: #A5B4FC;
            border-radius: 50%;
            position: absolute;
            right: -5px;
            top: -3px;
        }

        .time-label {
            font-size: 11.5px;
            color: var(--text-faint);
            font-family: 'JetBrains Mono', monospace;
        }

        /* Transcript Stream List */
        .transcript-feed {
            flex: 1;
            overflow-y: auto;
            padding-right: 8px;
            display: flex;
            flex-direction: column;
            gap: 18px;
        }

        .message-bubble {
            background: #131722;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 16px;
        }

        .message-sender-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 6px;
        }

        .sender-tag {
            font-size: 11px;
            font-weight: 800;
            color: #818CF8;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }

        .msg-time {
            font-size: 11px;
            color: var(--text-faint);
            font-family: 'JetBrains Mono', monospace;
        }

        .msg-content {
            font-size: 14px;
            line-height: 1.5;
            color: var(--text-main);
            margin-bottom: 12px;
        }

        /* Inline Emotion Breakdown Box (Direct replica from Image 2) */
        .inline-emotion-box {
            background: #0E121C;
            border: 1px solid #1C2333;
            border-radius: 8px;
            padding: 14px;
            margin-top: 8px;
        }

        .inline-bar-row {
            display: flex;
            align-items: center;
            gap: 14px;
            margin-bottom: 8px;
        }

        .inline-bar-label {
            width: 95px;
            font-size: 12.5px;
            font-weight: 500;
            color: #CBD5E1;
        }

        .inline-bar-track {
            flex: 1;
            height: 7px;
            background: #1C2436;
            border-radius: 4px;
            overflow: hidden;
        }

        .inline-bar-fill {
            height: 100%;
            background: #60A5FA;
            border-radius: 4px;
        }

        .inline-bar-pct {
            width: 38px;
            text-align: right;
            font-size: 12px;
            font-weight: 600;
            color: #94A3B8;
        }

        .view-all-toggle {
            font-size: 11.5px;
            color: #818CF8;
            cursor: pointer;
            margin-top: 8px;
            display: inline-block;
            font-weight: 600;
        }

        /* Bottom chat input bar */
        .chat-input-bar {
            display: flex;
            gap: 10px;
            margin-top: 14px;
            padding-top: 12px;
            border-top: 1px solid var(--border);
        }

        .chat-text-input {
            flex: 1;
            background: #131722;
            border: 1px solid var(--border-light);
            border-radius: 8px;
            padding: 12px 14px;
            color: #FFFFFF;
            font-size: 13.5px;
            outline: none;
        }
        .chat-text-input:focus {
            border-color: #3B82F6;
        }

        /* Toast Notice */
        .toast {
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: #1E293B;
            border: 1px solid #3B82F6;
            color: #FFFFFF;
            padding: 10px 18px;
            border-radius: 8px;
            font-size: 13px;
            font-weight: 600;
            display: none;
            z-index: 1000;
            box-shadow: 0 4px 16px rgba(0,0,0,0.4);
        }
    </style>
</head>
<body>

    <!-- Top Navigation Bar -->
    <header class="top-navbar">
        <div class="brand-box">
            <div class="dot-grid-icon">
                <div class="dot" style="background: #EF4444;"></div>
                <div class="dot" style="background: #10B981;"></div>
                <div class="dot" style="background: #3B82F6;"></div>
                <div class="dot" style="background: #F59E0B;"></div>
                <div class="dot" style="background: #8B5CF6;"></div>
                <div class="dot" style="background: #06B6D4;"></div>
                <div class="dot" style="background: #EC4899;"></div>
                <div class="dot" style="background: #84CC16;"></div>
                <div class="dot" style="background: #6366F1;"></div>
            </div>
            <span class="brand-title">Data Analysis</span>
        </div>

        <div class="nav-center-tabs">
            <button class="nav-tab-btn active" id="btn-tab-analysis" onclick="switchView('analysis')">
                📊 Classification Results
            </button>
            <button class="nav-tab-btn" id="btn-tab-transcript" onclick="switchView('transcript')">
                💬 Transcript Stream
            </button>
            <button class="nav-tab-btn" id="btn-tab-benchmark" onclick="loadBenchmark()">
                🧪 Chapter 6 Benchmarks
            </button>
        </div>

        <div class="user-nav-actions">
            <div class="model-badge-top">
                <span>⚡</span>
                <span id="active-model-label">DistilRoBERTa Emotion</span>
            </div>
            <div class="user-profile-btn" title="Dept. of CSE, SUIET, Mukka">
                <span>👤</span>
                <div class="notif-badge">1</div>
            </div>
        </div>
    </header>

    <!-- Main App Workspace -->
    <div class="workspace-container">
        
        <!-- Far-Left Vertical Icon Rail -->
        <nav class="left-icon-rail">
            <button class="rail-btn active" title="Analysis" onclick="switchView('analysis')">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/></svg>
            </button>
            <button class="rail-btn" title="Transcript" onclick="switchView('transcript')">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
            </button>
            <button class="rail-btn" title="Model Info" onclick="showToast('Dept. of CSE, SUIET - Capstone Emotion NLP')">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>
            </button>
            <button class="rail-btn" title="Settings" onclick="showToast('Model loaded from local PyTorch cache.')">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
            </button>
        </nav>

        <!-- Left Sidebar Navigation -->
        <aside class="side-panel">
            <div class="side-heading">AI Model</div>
            <select class="side-select-box" id="model-select" onchange="onModelChange()">
                <option value="distilroberta">DistilRoBERTa (7 Emotions)</option>
                <option value="go_emotions">RoBERTa GoEmotions (28 Classes)</option>
            </select>

            <div class="side-heading">Emotion Categories</div>
            <div class="category-filter-item active" onclick="filterCategory(this, 'all')">
                <span>All Categories</span>
                <span class="category-pill-close">✓</span>
            </div>
            <div class="category-filter-item" onclick="filterCategory(this, 'positive')">
                <span>Positive (Joy / Excitement)</span>
                <span>›</span>
            </div>
            <div class="category-filter-item" onclick="filterCategory(this, 'neutral')">
                <span>Neutral / Factual</span>
                <span>›</span>
            </div>
            <div class="category-filter-item" onclick="filterCategory(this, 'negative')">
                <span>Negative (Anger / Sadness)</span>
                <span>›</span>
            </div>

            <div class="side-heading" style="margin-top: 20px;">Chapter 6 Presets</div>
            <div class="sample-chip" onclick="loadPreset('I am very happy because I passed my exam!')">
                <span>😄</span> <span>Passed exam (Joy)</span>
            </div>
            <div class="sample-chip" onclick="loadPreset('I feel sad because I lost my favorite book.')">
                <span>😢</span> <span>Lost book (Sadness)</span>
            </div>
            <div class="sample-chip" onclick="loadPreset('I am angry about this unfair decision.')">
                <span>😡</span> <span>Unfair decision (Anger)</span>
            </div>
            <div class="sample-chip" onclick="loadPreset('I am scared about tomorrow\\'s results.')">
                <span>😨</span> <span>Scared results (Fear)</span>
            </div>
            <div class="sample-chip" onclick="loadPreset('Wow! I never expected this wonderful surprise.')">
                <span>😲</span> <span>Wonderful (Surprise)</span>
            </div>
        </aside>

        <!-- Central Main Panel -->
        <main class="main-content-panel">

            <!-- VIEW 1: Data Analysis Dashboard (Image 1 Style) -->
            <div class="view-data-analysis" id="view-analysis">
                <div class="page-header-row">
                    <h1 class="page-main-title">Classifying Classification results</h1>
                    <span style="font-size: 13px; color: var(--text-faint);">Host: <code>http://localhost:5000</code></span>
                </div>

                <div class="analysis-card">
                    <h2 class="card-inner-title">AI Model classification results</h2>
                    <p class="card-inner-subtitle">AI Model of Customer Comments & Text Inputs</p>

                    <div class="input-bar-group">
                        <textarea class="modern-textarea" id="main-text-input" placeholder="Enter any sentence, paragraph, or customer review to detect fine-grained emotions...">I am very happy because I passed my exam!</textarea>
                        
                        <div class="action-row">
                            <span id="input-stats-label" style="font-size: 12.5px; color: #64748B;">Words: 9 | Characters: 43</span>
                            <div style="display: flex; gap: 8px;">
                                <button class="clear-btn" onclick="clearInput()">Clear</button>
                                <button class="primary-btn" onclick="runAnalysis()">
                                    <span>Analyze Emotion</span>
                                    <span>→</span>
                                </button>
                            </div>
                        </div>
                    </div>

                    <!-- Progress Bars matching Image 1 -->
                    <div class="bars-container" id="analysis-bars-box">
                        <!-- Populated by JS -->
                    </div>
                </div>
            </div>

            <!-- VIEW 2: Transcript Stream (Image 2 Style) -->
            <div class="view-transcript" id="view-transcript">
                
                <div class="transcript-top-header">
                    <div class="session-info">
                        <div class="back-circle-btn" onclick="switchView('analysis')" title="Back">←</div>
                        <div>
                            <div class="session-title">Diego & Customer Dialogue</div>
                            <div class="meta-pills-row">
                                <span>📅 Date: <strong id="date-label">Today</strong></span>
                                <span>⏱️ Duration: <strong>Realtime</strong></span>
                                <span>💬 Messages: <strong id="msg-counter">3</strong></span>
                                <span>⚙️ Model: <strong>DistilRoBERTa</strong></span>
                            </div>
                        </div>
                    </div>

                    <div class="export-actions-group">
                        <button class="export-pill-btn" onclick="exportData('json')">📥 JSON</button>
                        <button class="export-pill-btn" onclick="exportData('txt')">📥 TXT</button>
                        <button class="export-pill-btn" onclick="clearTranscript()">🗑️</button>
                    </div>
                </div>

                <!-- Fake Player Bar from Image 2 -->
                <div class="player-bar-card">
                    <button class="play-btn">▶</button>
                    <span class="time-label">0:00</span>
                    <div class="waveform-track">
                        <div class="waveform-progress">
                            <div class="waveform-thumb"></div>
                        </div>
                    </div>
                    <span class="time-label">0:59</span>
                    <button class="play-btn" style="font-size: 12px;">📥</button>
                </div>

                <div style="font-size: 13px; font-weight: 700; color: var(--text-faint); margin-bottom: 8px;">Transcript</div>

                <!-- Messages Feed -->
                <div class="transcript-feed" id="transcript-feed-box">
                    <!-- Populated dynamically -->
                </div>

                <!-- Chat Input Bar -->
                <div class="chat-input-bar">
                    <input type="text" class="chat-text-input" id="chat-msg-input" placeholder="Type a new sentence or message to classify its emotions..." onkeypress="if(event.key === 'Enter') sendChatMessage()">
                    <button class="primary-btn" onclick="sendChatMessage()">Send</button>
                </div>

            </div>

        </main>
    </div>

    <!-- Notification Toast -->
    <div class="toast" id="toast-box">Notification message</div>

    <script>
        let transcriptMessages = [
            {
                sender: "ASSISTANT",
                time: "7:30:06 AM",
                text: "Ah, seeking clarity. It's like looking for that guiding star in a sky full of options.",
                hasEmotion: false
            },
            {
                sender: "ASSISTANT",
                time: "7:30:11 AM",
                text: "So, what's the fog we need to clear away, or the truth you're hoping to illuminate?",
                hasEmotion: false
            },
            {
                sender: "YOU",
                time: "7:30:41 AM",
                text: "What's going on? It's seven thirty in the morning hello.",
                hasEmotion: true,
                emotions: [
                    { label: "Calmness", pct: 24, fill: "#60A5FA" },
                    { label: "Boredom", pct: 14, fill: "#818CF8" },
                    { label: "Awkwardness", pct: 11, fill: "#A78BFA" },
                    { label: "Interest", pct: 10, fill: "#A855F7" },
                    { label: "Confusion", pct: 10, fill: "#C084FC" }
                ]
            }
        ];

        function switchView(viewName) {
            const vAnalysis = document.getElementById("view-analysis");
            const vTranscript = document.getElementById("view-transcript");
            const btnA = document.getElementById("btn-tab-analysis");
            const btnT = document.getElementById("btn-tab-transcript");

            if (viewName === 'analysis') {
                vAnalysis.style.display = 'block';
                vTranscript.style.display = 'none';
                btnA.classList.add('active');
                btnT.classList.remove('active');
            } else {
                vAnalysis.style.display = 'none';
                vTranscript.style.display = 'flex';
                btnA.classList.remove('active');
                btnT.classList.add('active');
                renderTranscript();
            }
        }

        async function runAnalysis() {
            const text = document.getElementById("main-text-input").value;
            if (!text.trim()) {
                showToast("Please enter some text to analyze!");
                return;
            }

            const modelKey = document.getElementById("model-select").value;
            const container = document.getElementById("analysis-bars-box");
            container.innerHTML = `<div style="text-align: center; padding: 20px; color: #64748B;">⚡ Passing text through Transformer attention layers...</div>`;

            try {
                const response = await fetch("/api/analyze", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ text: text, model: modelKey })
                });
                const data = await response.json();

                if (data.error) {
                    container.innerHTML = `<div style="color: #EF4444;">${data.error}</div>`;
                    return;
                }

                // Update Stats
                document.getElementById("input-stats-label").innerText = `Words: ${data.stats.words} | Characters: ${data.stats.chars} | Dominant: ${data.dominant.display_name} (${data.dominant.percentage}%)`;

                // Render Progress Bars (matching Image 1)
                let html = '';
                data.all_emotions.forEach(em => {
                    html += `
                        <div class="emotion-bar-row">
                            <div class="bar-label">
                                <span>${em.emoji}</span>
                                <span>${em.display_name}</span>
                            </div>
                            <div class="bar-track">
                                <div class="bar-fill" style="width: ${em.percentage}%; background-color: ${em.color};"></div>
                            </div>
                            <div class="bar-pct">${em.percentage}%</div>
                        </div>
                    `;
                });
                container.innerHTML = html;

            } catch (err) {
                container.innerHTML = `<div style="color: #EF4444;">Inference error: ${err.message}</div>`;
            }
        }

        function loadPreset(text) {
            document.getElementById("main-text-input").value = text;
            runAnalysis();
            showToast("Preset loaded into analyzer!");
        }

        function clearInput() {
            document.getElementById("main-text-input").value = '';
            document.getElementById("analysis-bars-box").innerHTML = '';
            document.getElementById("input-stats-label").innerText = 'Words: 0 | Characters: 0';
        }

        async function loadBenchmark() {
            showToast("Running Chapter 6 Benchmark Evaluation...");
            switchView('analysis');
            const res = await fetch("/api/benchmark");
            const data = await res.json();
            
            let html = '<h3 style="font-size: 16px; margin-bottom: 12px; color: #0F172A;">Chapter 6 Benchmark Suite (Table 6.1)</h3>';
            data.benchmark.forEach(b => {
                html += `
                    <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 12px; margin-bottom: 10px;">
                        <div style="display: flex; justify-content: space-between; font-weight: 700;">
                            <span>#${b.id}: "${b.text}"</span>
                            <span style="color: ${b.match ? '#10B981' : '#EF4444'};">${b.match ? '✅ MATCH' : '⚠️ MISMATCH'} (${b.predicted} ${b.confidence}%)</span>
                        </div>
                    </div>
                `;
            });
            document.getElementById("analysis-bars-box").innerHTML = html;
        }

        function renderTranscript() {
            const container = document.getElementById("transcript-feed-box");
            let html = '';

            transcriptMessages.forEach((msg, idx) => {
                html += `
                    <div class="message-bubble">
                        <div class="message-sender-row">
                            <span class="sender-tag" style="${msg.sender === 'YOU' ? 'color: #38BDF8;' : ''}">${msg.sender}</span>
                            <span class="msg-time">${msg.time}</span>
                        </div>
                        <div class="msg-content">${msg.text}</div>
                `;

                if (msg.hasEmotion && msg.emotions) {
                    html += `<div class="inline-emotion-box">`;
                    msg.emotions.forEach(em => {
                        html += `
                            <div class="inline-bar-row">
                                <div class="inline-bar-label">${em.label}</div>
                                <div class="inline-bar-track">
                                    <div class="inline-bar-fill" style="width: ${em.pct}%; background-color: ${em.fill || '#60A5FA'};"></div>
                                </div>
                                <div class="inline-bar-pct">${em.pct}%</div>
                            </div>
                        `;
                    });
                    html += `
                        <div class="view-all-toggle" onclick="showToast('Displaying fine-grained Transformer spectrum')">View all emotions ›</div>
                    </div>`;
                }

                html += `</div>`;
            });

            container.innerHTML = html;
            container.scrollTop = container.scrollHeight;
            document.getElementById("msg-counter").innerText = transcriptMessages.length;
        }

        async function sendChatMessage() {
            const input = document.getElementById("chat-msg-input");
            const text = input.value.trim();
            if (!text) return;

            input.value = '';
            const now = new Date();
            const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });

            // Analyze emotion with Transformer
            const modelKey = document.getElementById("model-select").value;
            const res = await fetch("/api/analyze", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text: text, model: modelKey })
            });
            const data = await res.json();

            const ems = (data.all_emotions || []).slice(0, 5).map(e => ({
                label: e.display_name,
                pct: Math.round(e.percentage),
                fill: e.color
            }));

            transcriptMessages.push({
                sender: "YOU",
                time: timeStr,
                text: text,
                hasEmotion: true,
                emotions: ems
            });

            renderTranscript();
        }

        function clearTranscript() {
            transcriptMessages = [];
            renderTranscript();
            showToast("Transcript cleared.");
        }

        function exportData(format) {
            const dataStr = format === 'json' ? JSON.stringify(transcriptMessages, null, 2) : transcriptMessages.map(m => `[${m.time}] ${m.sender}: ${m.text}`).join('\\n');
            const blob = new Blob([dataStr], { type: format === 'json' ? 'application/json' : 'text/plain' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `emotion_transcript.${format}`;
            a.click();
            showToast(`Exported transcript as ${format.toUpperCase()}`);
        }

        function onModelChange() {
            const val = document.getElementById("model-select").value;
            document.getElementById("active-model-label").innerText = val === 'distilroberta' ? 'DistilRoBERTa Emotion' : 'RoBERTa GoEmotions';
            showToast(`Model switched to: ${val}`);
            runAnalysis();
        }

        function filterCategory(elem, cat) {
            document.querySelectorAll('.category-filter-item').forEach(el => el.classList.remove('active'));
            elem.classList.add('active');
            showToast(`Filtered by ${cat}`);
        }

        function showToast(msg) {
            const t = document.getElementById("toast-box");
            t.innerText = msg;
            t.style.display = 'block';
            setTimeout(() => { t.style.display = 'none'; }, 2500);
        }

        // Initialize on page load
        window.onload = function() {
            document.getElementById("date-label").innerText = new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric', year: 'numeric' });
            runAnalysis();
        };
    </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE)


def open_browser():
    """Waits 1.2 seconds for the server to start, then opens Chrome / Edge."""
    time.sleep(1.2)
    url = "http://localhost:5000"
    logger.info(f"Opening browser at: {url}")
    webbrowser.open(url)


if __name__ == "__main__":
    # Launch browser thread
    threading.Thread(target=open_browser, daemon=True).start()
    
    print("=" * 65)
    print("Fine-Grained Emotion Detection Web Server Running!")
    print("URL: http://localhost:5000")
    print("Opening in your Chrome / Edge browser...")
    print("=" * 65)
    
    app.run(host="0.0.0.0", port=5000, debug=False)
