"""
Fine-Grained Emotion Detection Using Transformer-Based NLP
Pretrained Model: j-hartmann/emotion-english-distilroberta-base
Academic Project: Final Year B.Tech Computer Science & Engineering
"""

import os
import re
import math
import json
from datetime import datetime
from typing import Dict, List, Any, Tuple, Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import torch
from transformers import pipeline

# -----------------------------------------------------------------------------
# 1. Page Configuration & Meta Information
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Fine-Grained Emotion Detection | Transformer NLP",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

MODEL_ID = "j-hartmann/emotion-english-distilroberta-base"
MODEL_NAME = "DistilRoBERTa Emotion Classifier (English)"
DEPARTMENT = "Department of Computer Science & Engineering"
ACADEMIC_TARGET = "Final Year B.Tech Capstone Project Demonstration"

# Emotion categories configuration: Exact labels returned by the pretrained model
EMOTION_CONFIG: Dict[str, Dict[str, str]] = {
    "joy": {
        "label": "Joy",
        "emoji": "😄",
        "color": "#F59E0B",
        "bg_gradient": "linear-gradient(135deg, #FFFBEB 0%, #FEF3C7 50%, #FFFFFF 100%)",
        "border_color": "#F59E0B",
        "badge_bg": "#FEF3C7",
        "valence": "Positive",
        "description": "Feelings of happiness, celebration, triumph, delight, and elation."
    },
    "surprise": {
        "label": "Surprise",
        "emoji": "😲",
        "color": "#10B981",
        "bg_gradient": "linear-gradient(135deg, #ECFDF5 0%, #D1FAE5 50%, #FFFFFF 100%)",
        "border_color": "#10B981",
        "badge_bg": "#D1FAE5",
        "valence": "Dynamic / Neutral",
        "description": "Reaction to unexpected news, sudden wonder, astonishment, or amazement."
    },
    "neutral": {
        "label": "Neutral",
        "emoji": "😐",
        "color": "#64748B",
        "bg_gradient": "linear-gradient(135deg, #F8FAFC 0%, #F1F5F9 50%, #FFFFFF 100%)",
        "border_color": "#94A3B8",
        "badge_bg": "#E2E8F0",
        "valence": "Neutral",
        "description": "Objective, factual, or balanced statement without overt emotional valence."
    },
    "sadness": {
        "label": "Sadness",
        "emoji": "😢",
        "color": "#3B82F6",
        "bg_gradient": "linear-gradient(135deg, #EFF6FF 0%, #DBEAFE 50%, #FFFFFF 100%)",
        "border_color": "#3B82F6",
        "badge_bg": "#DBEAFE",
        "valence": "Negative",
        "description": "Feelings of sorrow, melancholy, grief, heartbreak, disappointment, or loneliness."
    },
    "anger": {
        "label": "Anger",
        "emoji": "😡",
        "color": "#EF4444",
        "bg_gradient": "linear-gradient(135deg, #FEF2F2 0%, #FEE2E2 50%, #FFFFFF 100%)",
        "border_color": "#EF4444",
        "badge_bg": "#FEE2E2",
        "valence": "Negative",
        "description": "Feelings of frustration, irritation, outrage, injustice, or intense hostility."
    },
    "fear": {
        "label": "Fear",
        "emoji": "😨",
        "color": "#8B5CF6",
        "bg_gradient": "linear-gradient(135deg, #F5F3FF 0%, #EDE9FE 50%, #FFFFFF 100%)",
        "border_color": "#8B5CF6",
        "badge_bg": "#EDE9FE",
        "valence": "Negative",
        "description": "Feelings of anxiety, dread, apprehension, nervous distress, or impending threat."
    },
    "disgust": {
        "label": "Disgust",
        "emoji": "🤢",
        "color": "#84CC16",
        "bg_gradient": "linear-gradient(135deg, #F7FEE7 0%, #ECFCCB 50%, #FFFFFF 100%)",
        "border_color": "#84CC16",
        "badge_bg": "#ECFCCB",
        "valence": "Negative",
        "description": "Aversion, repulsion, physical revulsion, or deep distaste towards something offensive."
    }
}

# Curated benchmark sample gallery across domains
SAMPLE_GALLERY = [
    {
        "emotion": "Joy",
        "emoji": "😄",
        "domain": "Academic Achievement",
        "text": "I am beyond thrilled! We received the best project award for our machine learning research, and our entire team is celebrating tonight!",
        "expected_lead": "Joy"
    },
    {
        "emotion": "Sadness",
        "emoji": "😢",
        "domain": "Personal Loss",
        "text": "I feel completely devastated and lonely since my closest childhood friend moved away. The empty house reminds me of our fond memories.",
        "expected_lead": "Sadness"
    },
    {
        "emotion": "Anger",
        "emoji": "😡",
        "domain": "Consumer Grievance",
        "text": "Your company charged me three times for a service that never worked! Your support team is utterly incompetent and refuses to give me a refund!",
        "expected_lead": "Anger"
    },
    {
        "emotion": "Fear",
        "emoji": "😨",
        "domain": "Examination Anxiety",
        "text": "I am terrified about the final semester viva tomorrow morning. My heart is pounding, and I feel overwhelmed with dread that I might freeze.",
        "expected_lead": "Fear"
    },
    {
        "emotion": "Surprise",
        "emoji": "😲",
        "domain": "Unforeseen Event",
        "text": "Oh my goodness, I never in a million years anticipated that! The entire company gave me a standing ovation and gifted me a ticket to London!",
        "expected_lead": "Surprise"
    },
    {
        "emotion": "Disgust",
        "emoji": "🤢",
        "domain": "Hygiene & Service",
        "text": "The hotel room smelled of rotting mold and damp sewage. The dirty sheets and cockroach infestation were sickening and completely repulsive.",
        "expected_lead": "Disgust"
    },
    {
        "emotion": "Neutral",
        "emoji": "😐",
        "domain": "Administrative Notice",
        "text": "The computer science laboratory will remain open from 9:00 AM to 5:00 PM on weekdays for final-year project evaluations.",
        "expected_lead": "Neutral"
    },
    {
        "emotion": "Bittersweet (Complex)",
        "emoji": "🎭",
        "domain": "Graduation Milestone",
        "text": "Today we graduate from college. While I am immensely proud and happy about our achievements, I am heartbroken to say goodbye to everyone.",
        "expected_lead": "Joy / Sadness"
    }
]

# -----------------------------------------------------------------------------
# 2. Modern Custom CSS Styling
# -----------------------------------------------------------------------------
st.markdown("""
<style>
    /* Global font & clean spacing */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 3.5rem;
        max-width: 1200px;
    }

    /* Academic Header Banner */
    .dept-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 14px;
        background: linear-gradient(135deg, rgba(79, 70, 229, 0.08) 0%, rgba(99, 102, 241, 0.15) 100%);
        color: #4338CA;
        border: 1px solid rgba(99, 102, 241, 0.25);
        border-radius: 9999px;
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        margin-bottom: 10px;
    }

    .main-app-title {
        font-size: 2.35rem;
        font-weight: 800;
        color: #0F172A;
        letter-spacing: -0.025em;
        line-height: 1.2;
        margin-bottom: 6px;
    }

    .main-app-subtitle {
        font-size: 1.05rem;
        color: #475569;
        font-weight: 400;
        line-height: 1.5;
        margin-bottom: 24px;
    }

    /* Metric Stat Pill */
    .stat-pill {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 12px 14px;
        text-align: center;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .stat-pill:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
    }
    .stat-label {
        font-size: 0.72rem;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        font-weight: 700;
        margin-bottom: 3px;
    }
    .stat-value {
        font-size: 1.45rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.1;
    }

    /* Hero Dominant Emotion Card */
    .hero-emotion-card {
        border-radius: 18px;
        padding: 26px 30px;
        box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.06), 0 8px 10px -6px rgba(15, 23, 42, 0.04);
        margin: 20px 0 24px 0;
        position: relative;
        overflow: hidden;
    }

    .hero-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #FFFFFF;
        margin-bottom: 8px;
    }

    .hero-title {
        font-size: 2.3rem;
        font-weight: 800;
        color: #0F172A;
        margin: 0;
        line-height: 1.1;
    }

    .hero-score {
        font-size: 3.2rem;
        font-weight: 900;
        line-height: 1;
        letter-spacing: -0.03em;
    }

    /* Top 3 Emotion Cards */
    .top3-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 18px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        height: 100%;
        transition: transform 0.15s ease;
    }
    .top3-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.06);
    }

    /* Explanation Banner */
    .explanation-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #4F46E5;
        border-radius: 12px;
        padding: 18px 22px;
        margin-top: 22px;
        color: #1E293B;
        font-size: 0.95rem;
        line-height: 1.6;
    }
    .explanation-disclaimer {
        margin-top: 10px;
        padding-top: 10px;
        border-top: 1px dashed #CBD5E1;
        font-size: 0.78rem;
        color: #64748B;
        font-style: italic;
    }

    /* Quick Example Pill Buttons */
    div[data-testid="stHorizontalBlock"] .example-pill-btn {
        margin-bottom: 6px;
    }

    /* Sidebar Styling */
    .sidebar-section-title {
        font-size: 0.78rem;
        font-weight: 800;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin: 16px 0 8px 0;
    }
</style>
""", unsafe_allow_html=True)


# -----------------------------------------------------------------------------
# 3. Model Loading & Caching (Requirements 6 & 8)
# -----------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def load_emotion_model_pipeline():
    """
    Loads and caches the Hugging Face text classification pipeline
    for the pretrained DistilRoBERTa emotion model.
    Attempts local cache retrieval first to achieve instantaneous zero-latency startup,
    falling back to online Hugging Face download if required.
    Utilizes PyTorch device mapping (CUDA GPU if available, otherwise CPU).
    """
    device = 0 if torch.cuda.is_available() else -1
    device_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    
    # 1. First attempt: Load directly from local Hugging Face cache (instantaneous, offline-resilient)
    try:
        clf = pipeline(
            task="text-classification",
            model=MODEL_ID,
            top_k=None,
            device=device,
            model_kwargs={"local_files_only": True}
        )
        return clf, device_name, None
    except Exception:
        pass

    # 2. Second attempt: Online load / fetch from Hugging Face Hub
    try:
        clf = pipeline(
            task="text-classification",
            model=MODEL_ID,
            top_k=None,
            device=device
        )
        return clf, device_name, None
    except Exception as exc:
        error_msg = str(exc)
        return None, device_name, error_msg


# -----------------------------------------------------------------------------
# 4. Text Processing & Statistics Utilities
# -----------------------------------------------------------------------------
def analyze_text_statistics(text: str) -> Dict[str, Any]:
    """Calculates word count, character counts, sentence count, and reading time."""
    if not text or not text.strip():
        return {
            "words": 0,
            "chars_total": 0,
            "chars_no_spaces": 0,
            "sentences": 0,
            "avg_word_length": 0.0,
            "est_reading_sec": 0
        }
    
    words = text.split()
    word_count = len(words)
    chars_total = len(text)
    chars_no_spaces = len(text.replace(" ", "").replace("\n", "").replace("\t", ""))
    
    # Sentence splitting by punctuation delimiters
    raw_sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    sentence_count = len(raw_sentences) if raw_sentences else 1
    
    avg_len = round(chars_no_spaces / word_count, 1) if word_count > 0 else 0.0
    
    # Reading time based on average 200 WPM
    est_seconds = max(1, math.ceil((word_count / 200) * 60)) if word_count > 0 else 0
    
    return {
        "words": word_count,
        "chars_total": chars_total,
        "chars_no_spaces": chars_no_spaces,
        "sentences": sentence_count,
        "avg_word_length": avg_len,
        "est_reading_sec": est_seconds
    }


def compute_shannon_entropy(probabilities: List[float]) -> float:
    """
    Computes Shannon Entropy in bits: H = -sum(p * log2(p)).
    Low entropy indicates high certainty/dominance; high entropy indicates ambiguity.
    """
    entropy = 0.0
    for p in probabilities:
        if p > 0:
            entropy -= p * math.log2(p)
    return round(entropy, 3)


def generate_tone_explanation(top3: List[Dict[str, Any]], entropy: float) -> str:
    """
    Generates a descriptive explanation of the detected emotional tone based on model outputs.
    (Requirement 4.9: derived directly from model predictions, clearly non-speculative).
    """
    dominant = top3[0]
    dom_label = dominant["display_name"]
    dom_pct = dominant["percentage"]
    
    runner_up = top3[1] if len(top3) > 1 else None
    
    # Determine confidence level category
    if dom_pct >= 75.0:
        tone_str = (
            f"The analyzed text conveys a **strong, decisive tone of {dom_label}** "
            f"with a high model confidence of **{dom_pct:.1f}%**. The linguistic markers, "
            f"vocabulary, and syntax strongly align with {dom_label.lower()} patterns."
        )
    elif dom_pct >= 50.0:
        tone_str = (
            f"The analyzed text predominantly reflects **{dom_label}** with a confidence score of "
            f"**{dom_pct:.1f}%**, serving as the leading emotional signature."
        )
    else:
        tone_str = (
            f"The input exhibits a **nuanced, multi-layered emotional tone** where **{dom_label}** "
            f"leads at **{dom_pct:.1f}%**, reflecting subtle emotional blend or ambiguous sentiment."
        )
    
    # Assess secondary emotional signals
    if runner_up and runner_up["percentage"] >= 15.0:
        sec_label = runner_up["display_name"]
        sec_pct = runner_up["percentage"]
        tone_str += (
            f" Furthermore, observable secondary cues of **{sec_label}** ({sec_pct:.1f}%) "
            f"were identified, pointing toward a composite or bittersweet emotional expression."
        )
    else:
        tone_str += " There is little competing sentiment detected across the remaining emotion classes."
    
    # Entropy comment
    if entropy < 1.0:
        tone_str += f" The low prediction entropy ({entropy} bits) confirms sharp emotional focus."
    elif entropy > 2.0:
        tone_str += f" The elevated prediction entropy ({entropy} bits) highlights sentiment complexity across multiple categories."
        
    return tone_str


def create_horizontal_bar_chart(predictions: List[Dict[str, Any]]) -> go.Figure:
    """
    Builds an interactive Plotly horizontal bar chart showing confidence scores for all emotions
    sorted from highest to lowest (Requirement 4.8).
    """
    # Plotly renders bottom-to-top on horizontal bars, so reverse sorted list
    rev_preds = list(reversed(predictions))
    
    y_labels = [f"{p['emoji']} {p['display_name']}" for p in rev_preds]
    x_scores = [p["percentage"] for p in rev_preds]
    bar_colors = [p["color"] for p in rev_preds]
    hover_labels = [
        f"<b>{p['emoji']} {p['display_name']}</b><br>"
        f"Confidence: <b>{p['percentage']:.2f}%</b><br>"
        f"Raw Probability: {p['score']:.6f}<br>"
        f"Valence: {p['valence']}"
        for p in rev_preds
    ]
    
    fig = go.Figure(
        data=[
            go.Bar(
                x=x_scores,
                y=y_labels,
                orientation="h",
                marker=dict(
                    color=bar_colors,
                    line=dict(color="#0F172A", width=0.5)
                ),
                text=[f"  <b>{s:.1f}%</b>" for s in x_scores],
                textposition="auto",
                hoverinfo="text",
                hovertext=hover_labels
            )
        ]
    )
    
    max_score = max(x_scores) if x_scores else 100.0
    x_upper = min(100.0, max(max_score * 1.15, 30.0))
    
    fig.update_layout(
        title=dict(
            text="<b>Model Confidence Distribution Across Emotion Categories</b>",
            font=dict(size=16, color="#0F172A", family="Plus Jakarta Sans, sans-serif")
        ),
        xaxis=dict(
            title="Model Softmax Confidence Score (%)",
            range=[0, x_upper],
            gridcolor="#F1F5F9",
            zerolinecolor="#E2E8F0"
        ),
        yaxis=dict(
            title="",
            tickfont=dict(size=13, color="#0F172A", family="Plus Jakarta Sans, sans-serif")
        ),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        margin=dict(l=10, r=20, t=50, b=30),
        height=340
    )
    
    return fig


# -----------------------------------------------------------------------------
# 5. Application Main Function
# -----------------------------------------------------------------------------
def main():
    # Session State Initialization
    if "input_text" not in st.session_state:
        st.session_state["input_text"] = SAMPLE_GALLERY[0]["text"]
    if "last_results" not in st.session_state:
        st.session_state["last_results"] = None
    if "active_example_title" not in st.session_state:
        st.session_state["active_example_title"] = SAMPLE_GALLERY[0]["emotion"]
    if "trigger_analysis" not in st.session_state:
        st.session_state["trigger_analysis"] = True

    # -------------------------------------------------------------------------
    # Sidebar: Model Specs, Hardware, and Navigation
    # -------------------------------------------------------------------------
    with st.sidebar:
        st.markdown(f"<div class='dept-badge'>🏛️ {DEPARTMENT}</div>", unsafe_allow_html=True)
        st.subheader("🎓 Capstone Project")
        st.caption(
            f"**{ACADEMIC_TARGET}**\n\n"
            "An academic exploration into deep transformer representations for granular affective computing."
        )
        st.markdown("---")

        st.markdown("<div class='sidebar-section-title'>⚙️ Model Specifications</div>", unsafe_allow_html=True)
        st.markdown(f"• **Identifier:** `{MODEL_ID}`")
        st.markdown("• **Architecture:** DistilRoBERTa-base (6 layers, 12 heads, 768 hidden)")
        st.markdown("• **Parameters:** ~82 Million")
        st.markdown("• **Taxonomy:** 7 Classes (Ekman 6 Basic + Neutral)")
        st.markdown("• **Framework:** PyTorch & Hugging Face")
        st.markdown("---")

        st.markdown("<div class='sidebar-section-title'>💡 Quick Benchmark Inputs</div>", unsafe_allow_html=True)
        for idx, sample in enumerate(SAMPLE_GALLERY[:7]):
            if st.button(
                f"{sample['emoji']} {sample['emotion']}",
                key=f"sidebar_sample_{idx}",
                use_container_width=True
            ):
                st.session_state["input_text"] = sample["text"]
                st.session_state["active_example_title"] = sample["emotion"]
                st.session_state["trigger_analysis"] = True
                st.rerun()

        st.markdown("---")
        st.markdown("<div class='sidebar-section-title'>🔒 Privacy Guarantee</div>", unsafe_allow_html=True)
        st.caption("Submitted inputs are processed in volatile memory only and are never saved to disk, databases, or external servers.")

    # -------------------------------------------------------------------------
    # Main Header
    # -------------------------------------------------------------------------
    st.markdown(f"<div class='dept-badge'>🏛️ {DEPARTMENT}</div>", unsafe_allow_html=True)
    st.markdown("<h1 class='main-app-title'>Fine-Grained Emotion Detection</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p class='main-app-subtitle'>Deep Natural Language Processing with "
        "<b>DistilRoBERTa Transformers</b> & PyTorch for Granular Emotional Intelligence</p>",
        unsafe_allow_html=True
    )

    # Load Model Pipeline with Caching
    with st.spinner("Initializing Hugging Face Transformer Pipeline (DistilRoBERTa)..."):
        classifier, device_name, load_error = load_emotion_model_pipeline()

    if load_error is not None:
        st.error(
            f"❌ **Transformer Model Initialization Error:**\n\n"
            f"```{load_error}```\n\n"
            "**Troubleshooting Advice:** Verify active internet connectivity to download pretrained weights "
            "from Hugging Face Hub, or check that local cached weights are valid."
        )
        return

    # Section Tabs (Requirement 5)
    tab_analyzer, tab_distribution, tab_gallery, tab_how, tab_about = st.tabs([
        "🔍 Emotion Analyzer",
        "📊 Emotion Distribution",
        "💡 Example Gallery",
        "⚙️ How It Works",
        "📖 About Project"
    ])

    # -------------------------------------------------------------------------
    # TAB 1: EMOTION ANALYZER
    # -------------------------------------------------------------------------
    with tab_analyzer:
        st.subheader("Input Text for Fine-Grained Analysis")
        st.caption(
            "Enter any English sentence, paragraph, social media post, or customer review to compute fine-grained emotional valence."
        )

        # Quick Example Chips Row
        st.markdown("<div style='font-size: 0.85rem; font-weight: 600; color: #475569; margin-bottom: 6px;'>⚡ Quick Test Benchmarks:</div>", unsafe_allow_html=True)
        col_c1, col_c2, col_c3, col_c4, col_c5, col_c6, col_c7 = st.columns(7)
        chip_cols = [col_c1, col_c2, col_c3, col_c4, col_c5, col_c6, col_c7]
        for col, s in zip(chip_cols, SAMPLE_GALLERY[:7]):
            with col:
                if st.button(f"{s['emoji']} {s['emotion']}", key=f"chip_{s['emotion']}", use_container_width=True):
                    st.session_state["input_text"] = s["text"]
                    st.session_state["active_example_title"] = s["emotion"]
                    st.session_state["trigger_analysis"] = True
                    st.rerun()

        # Text Area Input
        text_input = st.text_area(
            label="Input Text Area",
            value=st.session_state["input_text"],
            height=130,
            placeholder="Type or paste your text here (e.g., 'I am so excited for our upcoming trip to the mountains!')...",
            label_visibility="collapsed"
        )
        st.session_state["input_text"] = text_input

        # Action Buttons
        col_btn_a, col_btn_c, col_btn_space = st.columns([2, 1, 4])
        with col_btn_a:
            analyze_button = st.button("🚀 Analyze Emotion", type="primary", use_container_width=True)
        with col_btn_c:
            if st.button("🗑️ Clear", use_container_width=True):
                st.session_state["input_text"] = ""
                st.session_state["last_results"] = None
                st.session_state["trigger_analysis"] = False
                st.rerun()

        # Text Statistics Section (Section 5)
        stats = analyze_text_statistics(text_input)
        col_s1, col_s2, col_s3, col_s4, col_s5 = st.columns(5)
        with col_s1:
            st.markdown(
                f"<div class='stat-pill'><div class='stat-label'>Word Count</div>"
                f"<div class='stat-value'>{stats['words']}</div></div>",
                unsafe_allow_html=True
            )
        with col_s2:
            st.markdown(
                f"<div class='stat-pill'><div class='stat-label'>Characters</div>"
                f"<div class='stat-value'>{stats['chars_total']}</div></div>",
                unsafe_allow_html=True
            )
        with col_s3:
            st.markdown(
                f"<div class='stat-pill'><div class='stat-label'>Sentences</div>"
                f"<div class='stat-value'>{stats['sentences']}</div></div>",
                unsafe_allow_html=True
            )
        with col_s4:
            st.markdown(
                f"<div class='stat-pill'><div class='stat-label'>Avg Word Length</div>"
                f"<div class='stat-value'>{stats['avg_word_length']}</div></div>",
                unsafe_allow_html=True
            )
        with col_s5:
            st.markdown(
                f"<div class='stat-pill'><div class='stat-label'>Reading Time</div>"
                f"<div class='stat-value'>{stats['est_reading_sec']}s</div></div>",
                unsafe_allow_html=True
            )

        # Trigger Inference Logic
        should_run = analyze_button or st.session_state.get("trigger_analysis", False)
        
        if should_run:
            st.session_state["trigger_analysis"] = False
            stripped_text = text_input.strip()
            
            if not stripped_text:
                st.warning("⚠️ **Input Validation Warning:** The text field is empty. Please enter text or click a benchmark sample above.")
                st.session_state["last_results"] = None
            else:
                with st.spinner("🧠 Passing tokens through DistilRoBERTa Multi-Head Attention layers..."):
                    # Safe truncation for sequences exceeding 512 tokens (Requirement 6)
                    raw_predictions = classifier(stripped_text, truncation=True, max_length=512)
                    
                    # Unpack output list
                    if isinstance(raw_predictions, list) and len(raw_predictions) > 0 and isinstance(raw_predictions[0], list):
                        scores_list = raw_predictions[0]
                    elif isinstance(raw_predictions, list):
                        scores_list = raw_predictions
                    else:
                        scores_list = [raw_predictions]

                # Format and sort results descending (Requirement 4.6)
                formatted_list = []
                prob_values = []
                for item in scores_list:
                    label = item["label"].lower()
                    cfg = EMOTION_CONFIG.get(label, {
                        "label": label.capitalize(),
                        "emoji": "✨",
                        "color": "#6366F1",
                        "bg_gradient": "linear-gradient(135deg, #EEF2FF 0%, #FFFFFF 100%)",
                        "border_color": "#6366F1",
                        "badge_bg": "#EEF2FF",
                        "valence": "Neutral",
                        "description": "Emotional state."
                    })
                    score_val = float(item["score"])
                    prob_values.append(score_val)
                    pct = round(score_val * 100, 2)
                    
                    formatted_list.append({
                        "label": label,
                        "display_name": cfg["label"],
                        "emoji": cfg["emoji"],
                        "score": score_val,
                        "percentage": pct,
                        "color": cfg["color"],
                        "bg_gradient": cfg["bg_gradient"],
                        "border_color": cfg["border_color"],
                        "badge_bg": cfg["badge_bg"],
                        "valence": cfg["valence"],
                        "description": cfg["description"]
                    })

                formatted_list.sort(key=lambda x: x["score"], reverse=True)
                entropy_score = compute_shannon_entropy(prob_values)
                
                # Save to session state
                st.session_state["last_results"] = {
                    "text": stripped_text,
                    "predictions": formatted_list,
                    "entropy": entropy_score,
                    "stats": stats,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }

        # Render Results If Available
        if st.session_state.get("last_results") is not None:
            results = st.session_state["last_results"]
            preds = results["predictions"]
            dominant = preds[0]
            top3 = preds[:3]
            entropy = results["entropy"]

            st.markdown("---")

            # Dominant Emotion Hero Card (Requirement 4.4 & 4.7)
            dom_html = f"""
            <div class="hero-emotion-card" style="
                background: {dominant['bg_gradient']};
                border: 2px solid {dominant['border_color']};
            ">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px;">
                    <div style="display: flex; align-items: center; gap: 20px;">
                        <span style="font-size: 64px; line-height: 1; filter: drop-shadow(0 4px 6px rgba(0,0,0,0.1));">
                            {dominant['emoji']}
                        </span>
                        <div>
                            <span class="hero-badge" style="background: {dominant['color']};">
                                Dominant Emotion
                            </span>
                            <h2 class="hero-title">{dominant['display_name']}</h2>
                        </div>
                    </div>
                    <div style="text-align: right; min-width: 140px;">
                        <div class="hero-score" style="color: {dominant['color']};">
                            {dominant['percentage']:.1f}%
                        </div>
                        <div style="font-size: 0.85rem; color: #64748B; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;">
                            Model Softmax Confidence
                        </div>
                    </div>
                </div>
                <hr style="border: 0; border-top: 1px solid rgba(15, 23, 42, 0.08); margin: 18px 0;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; font-size: 0.92rem; color: #334155;">
                    <div>
                        <strong>Semantic Definition:</strong> {dominant['description']}
                    </div>
                    <div>
                        <span style="
                            background: rgba(15, 23, 42, 0.06);
                            color: #0F172A;
                            font-weight: 700;
                            padding: 4px 12px;
                            border-radius: 8px;
                            font-size: 0.85rem;
                        ">Valence: {dominant['valence']}</span>
                    </div>
                </div>
            </div>
            """
            st.markdown(dom_html, unsafe_allow_html=True)

            # Top Three Predictions Grid (Requirement 4.7)
            st.markdown("### 🏆 Top Three Predicted Emotions")
            col_t1, col_t2, col_t3 = st.columns(3)
            rank_meta = [
                ("🥇 1st Rank (Lead)", "#F59E0B"),
                ("🥈 2nd Rank (Secondary)", "#64748B"),
                ("🥉 3rd Rank (Tertiary)", "#B45309")
            ]
            
            for col, pred, (rank_lbl, rank_col) in zip([col_t1, col_t2, col_t3], top3, rank_meta):
                with col:
                    card_markup = f"""
                    <div class="top3-card" style="border-top: 4px solid {pred['color']};">
                        <div>
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                                <span style="font-size: 0.8rem; font-weight: 700; color: {rank_col}; text-transform: uppercase;">
                                    {rank_lbl}
                                </span>
                                <span style="font-size: 1.6rem;">{pred['emoji']}</span>
                            </div>
                            <h3 style="margin: 0; font-size: 1.35rem; color: #0F172A; font-weight: 800;">
                                {pred['display_name']}
                            </h3>
                            <p style="font-size: 0.84rem; color: #64748B; margin: 6px 0 14px 0; line-height: 1.4;">
                                {pred['description']}
                            </p>
                        </div>
                        <div>
                            <div style="display: flex; justify-content: space-between; font-size: 0.88rem; font-weight: 700; color: #0F172A; margin-bottom: 5px;">
                                <span>Confidence</span>
                                <span style="color: {pred['color']};">{pred['percentage']:.2f}%</span>
                            </div>
                            <div style="background: #F1F5F9; border-radius: 9999px; height: 8px; width: 100%; overflow: hidden;">
                                <div style="background: {pred['color']}; width: {pred['percentage']}%; height: 100%; border-radius: 9999px;"></div>
                            </div>
                        </div>
                    </div>
                    """
                    st.markdown(card_markup, unsafe_allow_html=True)

            # Automated Tone Explanation Box (Requirement 4.9)
            explanation_str = generate_tone_explanation(top3, entropy)
            st.markdown(
                f"""
                <div class="explanation-card">
                    <div style="font-weight: 800; color: #1E293B; margin-bottom: 6px;">
                        📝 Automated Emotional Tone Synthesis:
                    </div>
                    <div>{explanation_str}</div>
                    <div class="explanation-disclaimer">
                        *<strong>Interpretability Disclosure:</strong> This summary is an automated linguistic synthesis derived mathematically from the Softmax output distribution. It serves as an assistive analytical metric and does not represent a certified psychological evaluation.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            # Export Analysis Report
            st.markdown("<br>", unsafe_allow_html=True)
            export_payload = {
                "project_title": "Fine-Grained Emotion Detection Using Transformer-Based NLP",
                "academic_department": DEPARTMENT,
                "model_identifier": MODEL_ID,
                "timestamp": results["timestamp"],
                "input_text": results["text"],
                "text_statistics": results["stats"],
                "prediction_entropy_bits": entropy,
                "dominant_emotion": {
                    "label": dominant["display_name"],
                    "confidence_percentage": dominant["percentage"],
                    "raw_score": dominant["score"],
                    "valence": dominant["valence"]
                },
                "all_emotion_scores": [
                    {
                        "rank": idx + 1,
                        "emotion": p["display_name"],
                        "confidence_percentage": p["percentage"],
                        "raw_probability": p["score"],
                        "valence": p["valence"]
                    }
                    for idx, p in enumerate(preds)
                ]
            }
            json_report = json.dumps(export_payload, indent=2)
            st.download_button(
                label="📥 Download Structured Report (JSON)",
                data=json_report,
                file_name=f"emotion_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )

    # -------------------------------------------------------------------------
    # TAB 2: EMOTION DISTRIBUTION
    # -------------------------------------------------------------------------
    with tab_distribution:
        st.subheader("Model Probability Distribution Across All Emotion Classes")
        st.caption(
            "Visualizing the complete 7-dimensional probability vector emitted by the DistilRoBERTa classification head."
        )

        if st.session_state.get("last_results") is not None:
            active_preds = st.session_state["last_results"]["predictions"]
            entropy_val = st.session_state["last_results"]["entropy"]
            
            # Interactive Horizontal Bar Chart (Requirement 4.8)
            chart_fig = create_horizontal_bar_chart(active_preds)
            st.plotly_chart(chart_fig, use_container_width=True)

            # Metrics Row: Shannon Entropy and Dominance Margin
            lead_pct = active_preds[0]["percentage"]
            second_pct = active_preds[1]["percentage"] if len(active_preds) > 1 else 0.0
            margin = round(lead_pct - second_pct, 2)
            
            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                st.metric(
                    label="Dominant Lead Margin",
                    value=f"{margin}%",
                    help="Margin of probability between the 1st and 2nd ranked emotions."
                )
            with col_m2:
                st.metric(
                    label="Prediction Shannon Entropy",
                    value=f"{entropy_val} bits",
                    help="Measure of uncertainty. Lower values indicate single dominant emotion; higher values indicate affective ambiguity."
                )
            with col_m3:
                st.metric(
                    label="Hardware Acceleration",
                    value=device_name,
                    help="Execution device leveraged by PyTorch for tensor calculations."
                )

            # Complete Tabular Breakdown
            st.markdown("### 📋 Full Numerical Score Breakdown")
            df_distribution = pd.DataFrame([
                {
                    "Rank": idx + 1,
                    "Emotion Category": f"{p['emoji']} {p['display_name']}",
                    "Confidence (%)": f"{p['percentage']:.2f}%",
                    "Softmax Probability": f"{p['score']:.6f}",
                    "Emotional Valence": p["valence"],
                    "Semantic Description": p["description"]
                }
                for idx, p in enumerate(active_preds)
            ])
            st.dataframe(df_distribution, use_container_width=True, hide_index=True)
        else:
            st.info("ℹ️ Please enter text and click **'🚀 Analyze Emotion'** in the Emotion Analyzer tab to populate distribution metrics.")

    # -------------------------------------------------------------------------
    # TAB 3: EXAMPLE GALLERY
    # -------------------------------------------------------------------------
    with tab_gallery:
        st.subheader("💡 Interactive Benchmark Gallery")
        st.caption("Select any benchmark sentence below to load it into the Emotion Analyzer and observe real-time model inferences.")

        for idx, sample in enumerate(SAMPLE_GALLERY):
            col_icon, col_body, col_act = st.columns([1, 8, 3])
            with col_icon:
                st.markdown(
                    f"<div style='font-size: 42px; text-align: center; margin-top: 4px;'>{sample['emoji']}</div>",
                    unsafe_allow_html=True
                )
            with col_body:
                st.markdown(
                    f"**{sample['emotion']}** &nbsp;•&nbsp; "
                    f"<span style='color: #64748B; font-size: 0.85rem; font-weight: 600;'>{sample['domain']}</span>",
                    unsafe_allow_html=True
                )
                st.markdown(f"*{sample['text']}*")
            with col_act:
                if st.button(f"Load & Analyze", key=f"gallery_load_{idx}", use_container_width=True):
                    st.session_state["input_text"] = sample["text"]
                    st.session_state["active_example_title"] = sample["emotion"]
                    st.session_state["trigger_analysis"] = True
                    st.rerun()
            st.markdown("<hr style='border: 0; border-top: 1px solid #F1F5F9; margin: 12px 0;'>", unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # TAB 4: HOW IT WORKS (NLP & TRANSFORMER EXPLAINER)
    # -------------------------------------------------------------------------
    with tab_how:
        st.subheader("⚙️ How Transformer-Based Emotion Detection Works")
        st.caption("Technical, algorithmic, and theoretical foundations for academic presentations.")

        st.markdown(r"""
        ### 1. Fine-Grained Emotion Detection vs. Traditional Sentiment Analysis
        Traditional sentiment analysis relies on coarse classification into three polarities: **Positive, Negative, or Neutral**. 
        While helpful for basic monitoring, sentiment analysis obscures critical distinctions:
        - Both **Anger** and **Sadness** are labeled *"Negative"*, yet anger indicates frustration demanding immediate intervention, while sadness indicates disappointment or grief.
        - Both **Joy** and **Surprise** might register as *"Positive"*, yet surprise indicates an unexpected event or discovery.

        **Fine-grained emotion classification** adopts affective psychology taxonomies (such as Paul Ekman's 6 basic universal emotions + neutral state) to detect nuanced mental and emotional states:
        """)

        col_ek1, col_ek2, col_ek3 = st.columns(3)
        with col_ek1:
            st.markdown("""
            **Positive Emotions:**
            - 😄 **Joy:** Elation, celebration, satisfaction
            - 😲 **Surprise:** Astonishment, unexpected awe
            """)
        with col_ek2:
            st.markdown("""
            **Negative Emotions:**
            - 😢 **Sadness:** Grief, sorrow, loneliness
            - 😡 **Anger:** Irritation, fury, unfairness
            - 😨 **Fear:** Anxiety, panic, apprehension
            - 🤢 **Disgust:** Repulsion, distaste, aversion
            """)
        with col_ek3:
            st.markdown("""
            **Neutral Baseline:**
            - 😐 **Neutral:** Factual, objective notification, balanced statement
            """)

        st.markdown(r"""
        ---
        ### 2. The Transformer Architecture & Self-Attention
        Unlike recurrent neural networks (RNNs/LSTMs) that parse tokens sequentially, the **Transformer architecture** (Vaswani et al., 2017) processes entire sequences in parallel using the **Scaled Dot-Product Self-Attention Mechanism**:

        $$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V$$

        Where:
        - **$Q$ (Query):** Represents the token asking for context.
        - **$K$ (Key):** Represents other tokens offering context.
        - **$V$ (Value):** Represents the contextual information of each token.
        - **$d_k$:** Dimension of the keys, scaling the dot-product to stabilize gradients.

        **Multi-Head Attention** projects queries, keys, and values into multiple representation subspaces simultaneously, enabling the model to capture syntax, emotional cues, negation, and long-range semantic dependencies in parallel.

        ---
        ### 3. Model Architecture: DistilRoBERTa Emotion
        This application integrates **`j-hartmann/emotion-english-distilroberta-base`**:
        - **RoBERTa (Robustly Optimized BERT Approach):** Trains with dynamic token masking, removes next-sentence prediction (NSP), and utilizes larger mini-batches on diverse corpora.
        - **Knowledge Distillation:** A compact *student* network is trained to reproduce the behavior of a larger *teacher* model. DistilRoBERTa reduces parameter size by **~40%** (from 125M to 82M) and accelerates CPU inference by **~60%**, while preserving over **95%** of linguistic accuracy.
        - **Classification Head:** The pooled embedding token `<s>` (`[CLS]` equivalent) is passed through a linear projection layer followed by a **Softmax function** to produce a normalized 7-class probability distribution:

        $$\text{Softmax}(z_i) = \frac{e^{z_i}}{\sum_{j=1}^{7} e^{z_j}}$$
        """)

        st.markdown("### 4. End-to-End System Workflow")
        st.markdown("""
```
┌─────────────────┐       ┌────────────────────┐       ┌──────────────────────┐
│  Raw User Text  │  ──>  │ Byte-Pair Encoding │  ──>  │ DistilRoBERTa Layers │
│   (Max 512 Tks) │       │   (BPE Tokenizer)  │       │ (Self-Attention x12) │
└─────────────────┘       └────────────────────┘       └──────────────────────┘
                                                                   │
                                                                   ▼
┌─────────────────┐       ┌────────────────────┐       ┌──────────────────────┐
│ Streamlit UI &  │  <──  │ Normalized Softmax │  <──  │ Linear Classification│
│ Plotly Insights │       │  7 Emotion Classes │       │      Head Layer      │
└─────────────────┘       └────────────────────┘       └──────────────────────┘
```
        """)

    # -------------------------------------------------------------------------
    # TAB 5: ABOUT PROJECT
    # -------------------------------------------------------------------------
    with tab_about:
        st.subheader("📖 Academic Capstone Project Overview")
        st.markdown(f"**Host Institution:** {DEPARTMENT}")
        st.markdown(f"**Project Target:** {ACADEMIC_TARGET}")
        st.markdown("---")

        st.markdown("""
        ### Project Objectives
        1. **Granular Affective Computing:** Overcome the limitations of binary sentiment analysis by detecting specific discrete human emotions in English text.
        2. **Pretrained Transformer Integration:** Leverage state-of-the-art Hugging Face models (`j-hartmann/emotion-english-distilroberta-base`) with PyTorch backend execution.
        3. **Confidence & Entropy Transparency:** Provide clear probability distributions, dominant rank margins, and Shannon entropy scores to quantify prediction certainty.
        4. **Assistive Explainability:** Generate automated linguistic summaries derived directly from output logits without presenting them as clinical or unverified inferences.
        5. **Production-Grade Dashboard:** Deliver an interactive, responsive Streamlit application designed for academic demonstrations and technical vivas.

        ### Technology Stack Matrix
        | Component | Technology | Version / Specification | Academic Role |
        | :--- | :--- | :--- | :--- |
        | **User Interface** | Streamlit | 1.35+ | Reactive dashboard, widgets, and state management |
        | **Styling & Theme** | Custom CSS | Plus Jakarta Sans typography | Modern aesthetic, high-contrast badges & cards |
        | **Deep Learning** | PyTorch (`torch`) | 2.0+ (CPU/CUDA) | Tensor computation and neural network execution |
        | **NLP Framework** | Hugging Face Transformers | 4.40+ | Tokenization, pipeline orchestration, model weights |
        | **Pretrained Model** | DistilRoBERTa | `j-hartmann/emotion-english-distilroberta-base` | 6 Transformer layers, 82M parameters, 7 emotion classes |
        | **Data Visualization** | Plotly | 5.18+ | Interactive horizontal probability distribution chart |
        | **Data Structure** | Pandas | 2.0+ | Tabular probability metrics and export management |

        ### Real-World Applications
        - **Customer Support Optimization:** Prioritize customer service tickets by triaging angry or frustrated users for urgent intervention versus disappointed users for empathetic follow-up.
        - **Mental Health & Well-Being Monitoring:** Enable journaling applications to detect prolonged patterns of fear or sadness, recommending wellness check-ins.
        - **Brand & Product Reputation Mining:** Move beyond "positive vs negative" product reviews to assess genuine joy versus surprise or disgust.
        - **Empathetic Conversational AI:** Power intelligent voice assistants and customer service bots that adapt their conversational tone based on real-time emotional cues.

        ### Ethical AI & Privacy Disclosure
        - **No Data Retention:** User inputs are processed transiently in server memory and are never persisted to disk, external databases, or third-party analytics.
        - **Model Confidence Disclaimer:** Probability scores reflect Transformer pattern-matching across training benchmarks and should not be construed as clinical psychoanalysis or infallible certainty of an author's internal emotional state.
        """)


if __name__ == "__main__":
    main()
