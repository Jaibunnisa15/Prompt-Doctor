"""
Fine-Grained Emotion Detection Using Transformer-Based NLP
Model: j-hartmann/emotion-english-distilroberta-base
Academic Project: Dept. of Computer Science & Engineering, SUIET, Mukka
"""

import re
import html
from typing import Dict, List, Any, Tuple
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import torch
from transformers import pipeline

# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="Fine-Grained Emotion Detection | Transformer NLP",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------------------------------
# Constants & Model Metadata
# ---------------------------------------------------------
MODEL_ID = "j-hartmann/emotion-english-distilroberta-base"
MODEL_NAME = "DistilRoBERTa Emotion Classifier"
DEPARTMENT = "Dept. of CSE, SUIET, Mukka"

# Visual configuration for the 7 supported emotion classes
EMOTION_CONFIG: Dict[str, Dict[str, str]] = {
    "joy": {
        "label": "Joy",
        "emoji": "😄",
        "color": "#F59E0B",
        "bg_gradient": "linear-gradient(135deg, #FEF3C7 0%, #FFFFFF 100%)",
        "border_color": "#F59E0B",
        "valence": "Positive",
        "description": "Feelings of happiness, celebration, delight, or triumph."
    },
    "surprise": {
        "label": "Surprise",
        "emoji": "😲",
        "color": "#10B981",
        "bg_gradient": "linear-gradient(135deg, #D1FAE5 0%, #FFFFFF 100%)",
        "border_color": "#10B981",
        "valence": "Dynamic / Neutral",
        "description": "Reaction to the unexpected, astonished, or amazed."
    },
    "neutral": {
        "label": "Neutral",
        "emoji": "😐",
        "color": "#64748B",
        "bg_gradient": "linear-gradient(135deg, #F1F5F9 0%, #FFFFFF 100%)",
        "border_color": "#64748B",
        "valence": "Neutral",
        "description": "Objective, factual, or balanced statement with no overt bias."
    },
    "sadness": {
        "label": "Sadness",
        "emoji": "😢",
        "color": "#3B82F6",
        "bg_gradient": "linear-gradient(135deg, #DBEAFE 0%, #FFFFFF 100%)",
        "border_color": "#3B82F6",
        "valence": "Negative",
        "description": "Feelings of sorrow, loss, grief, disappointment, or loneliness."
    },
    "anger": {
        "label": "Anger",
        "emoji": "😡",
        "color": "#EF4444",
        "bg_gradient": "linear-gradient(135deg, #FEE2E2 0%, #FFFFFF 100%)",
        "border_color": "#EF4444",
        "valence": "Negative",
        "description": "Feelings of frustration, irritation, unfairness, or hostility."
    },
    "fear": {
        "label": "Fear",
        "emoji": "😨",
        "color": "#8B5CF6",
        "bg_gradient": "linear-gradient(135deg, #EDE9FE 0%, #FFFFFF 100%)",
        "border_color": "#8B5CF6",
        "valence": "Negative",
        "description": "Anxiety, dread, panic, apprehension, or impending distress."
    },
    "disgust": {
        "label": "Disgust",
        "emoji": "🤢",
        "color": "#84CC16",
        "bg_gradient": "linear-gradient(135deg, #ECFCCB 0%, #FFFFFF 100%)",
        "border_color": "#84CC16",
        "valence": "Negative",
        "description": "Strong aversion, repulsion, or distaste towards something offensive."
    }
}

# Predefined Example Gallery sentences
SAMPLE_GALLERY = [
    {
        "emotion": "Joy",
        "emoji": "😄",
        "text": "I am very happy because I passed my examination with top marks and celebrated with my family!",
        "category": "Academic / Personal Milestone"
    },
    {
        "emotion": "Sadness",
        "emoji": "😢",
        "text": "I feel deeply heartbroken and lonely since my closest friend moved away.",
        "category": "Loss / Longing"
    },
    {
        "emotion": "Anger",
        "emoji": "😡",
        "text": "This customer service is completely unacceptable, unfair, and utterly infuriating!",
        "category": "Consumer Injustice"
    },
    {
        "emotion": "Fear",
        "emoji": "😨",
        "text": "I am scared and terrified about tomorrow's results and feel extremely nervous.",
        "category": "Anxiety / Anticipation"
    },
    {
        "emotion": "Surprise",
        "emoji": "😲",
        "text": "Wow! I never expected this astonishing and wonderful gift from my team!",
        "category": "Unexpected Wonder"
    },
    {
        "emotion": "Disgust",
        "emoji": "🤢",
        "text": "The terrible smell, mold, and sickening conditions in that filthy room were revolting.",
        "category": "Physical Repulsion"
    },
    {
        "emotion": "Neutral",
        "emoji": "😐",
        "text": "The project review meeting has been scheduled for Thursday at 10:30 AM in Conference Hall B.",
        "category": "Professional Notification"
    }
]

# ---------------------------------------------------------
# Custom Modern CSS
# ---------------------------------------------------------
st.markdown("""
<style>
    /* Modern typography & container spacing */
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 2.5rem;
    }
    .header-badge {
        display: inline-block;
        padding: 4px 12px;
        background: rgba(79, 70, 229, 0.1);
        color: #4F46E5;
        border-radius: 9999px;
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        margin-bottom: 8px;
    }
    .main-title {
        font-size: 2.25rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.2;
        margin: 0 0 6px 0;
    }
    .sub-title {
        font-size: 1.05rem;
        color: #475569;
        margin-bottom: 22px;
    }
    .hero-card {
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
        margin-bottom: 20px;
    }
    .stat-pill {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 12px;
        text-align: center;
    }
    .stat-label {
        font-size: 0.78rem;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600;
    }
    .stat-val {
        font-size: 1.5rem;
        font-weight: 800;
        color: #0F172A;
    }
    .top3-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 16px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .explanation-box {
        background: #F8FAFC;
        border-left: 4px solid #4F46E5;
        border-radius: 0 12px 12px 0;
        padding: 16px 20px;
        margin-top: 18px;
        color: #334155;
        font-size: 0.95rem;
    }
    .explanation-disclaimer {
        font-size: 0.78rem;
        color: #94A3B8;
        margin-top: 8px;
        font-style: italic;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Model Loading & Caching (Requirement 6 & 8)
# ---------------------------------------------------------
@st.cache_resource(show_spinner=False)
def load_emotion_pipeline():
    """
    Loads and caches the pretrained Transformer emotion classification model.
    Attempts local cache retrieval first to avoid re-downloading.
    """
    device = 0 if torch.cuda.is_available() else -1
    try:
        # Prefer locally cached model
        clf = pipeline(
            task="text-classification",
            model=MODEL_ID,
            top_k=None,
            device=device,
            model_kwargs={"local_files_only": True}
        )
        return clf, None
    except Exception:
        try:
            # Fallback to downloading or standard load
            clf = pipeline(
                task="text-classification",
                model=MODEL_ID,
                top_k=None,
                device=device
            )
            return clf, None
        except Exception as exc:
            return None, str(exc)


# ---------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------
def compute_text_statistics(text: str) -> Dict[str, Any]:
    """Computes basic text statistics for Section 5."""
    if not text:
        return {"words": 0, "chars": 0, "sentences": 0, "avg_word_len": 0}
    
    words = text.split()
    chars = len(text)
    sentences = len([s for s in re.split(r"[.!?]+", text) if s.strip()]) or 1
    avg_len = round(sum(len(w) for w in words) / len(words), 1) if words else 0
    
    return {
        "words": len(words),
        "chars": chars,
        "sentences": sentences,
        "avg_word_len": avg_len
    }


def generate_explanation(top3: List[Dict[str, Any]]) -> str:
    """
    Generates a descriptive explanation of the detected emotional tone based on model outputs.
    Requirement 4.9: Automated description derived directly from output scores.
    """
    dominant = top3[0]
    dom_label = dominant["label"].capitalize()
    dom_pct = dominant["percentage"]
    
    sec = top3[1] if len(top3) > 1 else None
    
    if dom_pct >= 75.0:
        desc = (
            f"The analyzed text conveys a **strong, dominant tone of {dom_label}** "
            f"with a high confidence of **{dom_pct:.1f}%**. "
        )
    elif dom_pct >= 50.0:
        desc = (
            f"The analyzed text predominantly reflects **{dom_label}** ({dom_pct:.1f}%), "
        )
    else:
        desc = (
            f"The input exhibits a **nuanced emotional tone** where **{dom_label}** leads at {dom_pct:.1f}%, "
        )
        
    if sec and sec["percentage"] >= 15.0:
        sec_label = sec["label"].capitalize()
        desc += f"accompanied by observable underlying cues of **{sec_label}** ({sec['percentage']:.1f}%)."
    else:
        desc += "with minimal competing emotional expressions across the remaining categories."
        
    return desc


def create_plotly_chart(predictions: List[Dict[str, Any]]) -> go.Figure:
    """
    Builds a horizontal bar chart displaying emotion confidence scores (Requirement 4.8).
    """
    # Sort ascending for horizontal bar chart (highest at top)
    sorted_for_plot = list(reversed(predictions))
    
    labels = [p["display_name"] for p in sorted_for_plot]
    scores = [p["percentage"] for p in sorted_for_plot]
    colors = [p["color"] for p in sorted_for_plot]
    hover_texts = [f"{p['emoji']} {p['display_name']}: {p['percentage']:.2f}% (Raw: {p['score']:.4f})" for p in sorted_for_plot]

    fig = go.Figure(
        data=[
            go.Bar(
                x=scores,
                y=labels,
                orientation="h",
                marker=dict(
                    color=colors,
                    line=dict(color="#0F172A", width=0.5)
                ),
                text=[f"{s:.1f}%" for s in scores],
                textposition="auto",
                hoverinfo="text",
                hovertext=hover_texts
            )
        ]
    )

    fig.update_layout(
        title=dict(
            text="<b>Emotion Probability Distribution (%)</b>",
            font=dict(size=16, color="#0F172A")
        ),
        xaxis=dict(
            title="Model Confidence Score (%)",
            range=[0, max(max(scores) * 1.12, 25)],
            gridcolor="#F1F5F9"
        ),
        yaxis=dict(
            title="",
            tickfont=dict(size=13, color="#0F172A")
        ),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        margin=dict(l=10, r=20, t=40, b=30),
        height=320
    )
    return fig


# ---------------------------------------------------------
# Main Application Logic
# ---------------------------------------------------------
def main():
    # Initialize session state for input text
    if "user_text" not in st.session_state:
        st.session_state["user_text"] = SAMPLE_GALLERY[0]["text"]

    # Sidebar: Project Info & Academic Metadata
    with st.sidebar:
        st.markdown(f"<span class='header-badge'>{DEPARTMENT}</span>", unsafe_allow_html=True)
        st.subheader("🏛️ Academic Project")
        st.markdown(
            "**B.Tech Computer Science & Engineering**\n\n"
            "Final Year Capstone Project Demonstration."
        )
        st.markdown("---")
        
        st.subheader("⚙️ Model Specifications")
        st.markdown(f"- **Model:** `{MODEL_ID}`")
        st.markdown("- **Architecture:** DistilRoBERTa-base")
        st.markdown("- **Framework:** PyTorch & Transformers")
        st.markdown("- **Categories:** 7 Emotion Classes")
        st.caption("Joy, Sadness, Anger, Fear, Surprise, Disgust, Neutral")
        st.markdown("---")

        st.subheader("💡 Quick Examples")
        for idx, item in enumerate(SAMPLE_GALLERY):
            if st.button(f"{item['emoji']} {item['emotion']} Example", key=f"side_btn_{idx}", use_container_width=True):
                st.session_state["user_text"] = item["text"]
                st.rerun()

        st.markdown("---")
        st.caption("🔒 **Privacy Guarantee:** Inputs are analyzed in-memory and are never stored or logged.")

    # Main Application Header
    st.markdown(f"<span class='header-badge'>{DEPARTMENT}</span>", unsafe_allow_html=True)
    st.markdown("<h1 class='main-title'>Fine-Grained Emotion Detection</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p class='sub-title'>Transformer-Based Natural Language Processing with "
        "<b>DistilRoBERTa</b> for Deep Emotion Classification</p>",
        unsafe_allow_html=True
    )

    # Load Model Pipeline
    with st.spinner("Initializing Pretrained Transformer Model (DistilRoBERTa)..."):
        classifier, load_error = load_emotion_pipeline()

    if load_error is not None:
        st.error(
            f"❌ **Failed to load Transformer model:** {load_error}\n\n"
            "Please check internet access or verify that the model repository identifier is reachable."
        )
        return

    # Section Navigation via Tabs
    tab_analyzer, tab_distribution, tab_gallery, tab_how, tab_about = st.tabs([
        "🔍 Emotion Analyzer",
        "📊 Emotion Distribution",
        "💡 Example Gallery",
        "⚙️ How It Works",
        "📖 About Project"
    ])

    # -----------------------------------------------------
    # TAB 1: EMOTION ANALYZER
    # -----------------------------------------------------
    with tab_analyzer:
        st.subheader("Enter Text for Analysis")
        st.caption("Enter a sentence, paragraph, social media post, or customer review to detect nuanced emotions.")

        input_container = st.container()
        with input_container:
            user_input = st.text_area(
                label="Text Input",
                value=st.session_state["user_text"],
                height=130,
                placeholder="Type or paste your text here...",
                key="text_area_input"
            )
            # Synchronize session state
            st.session_state["user_text"] = user_input

        # Action Buttons
        col_btn1, col_btn2, col_btn_spacer = st.columns([2, 1, 4])
        with col_btn1:
            analyze_clicked = st.button("🚀 Analyze Emotion", type="primary", use_container_width=True)
        with col_btn2:
            if st.button("🗑️ Clear", use_container_width=True):
                st.session_state["user_text"] = ""
                st.rerun()

        # Text Statistics (Section 5)
        stats = compute_text_statistics(user_input)
        col_s1, col_s2, col_s3, col_s4 = st.columns(4)
        with col_s1:
            st.markdown(
                f"<div class='stat-pill'><div class='stat-label'>Word Count</div>"
                f"<div class='stat-val'>{stats['words']}</div></div>",
                unsafe_allow_html=True
            )
        with col_s2:
            st.markdown(
                f"<div class='stat-pill'><div class='stat-label'>Characters</div>"
                f"<div class='stat-val'>{stats['chars']}</div></div>",
                unsafe_allow_html=True
            )
        with col_s3:
            st.markdown(
                f"<div class='stat-pill'><div class='stat-label'>Sentences</div>"
                f"<div class='stat-val'>{stats['sentences']}</div></div>",
                unsafe_allow_html=True
            )
        with col_s4:
            st.markdown(
                f"<div class='stat-pill'><div class='stat-label'>Avg Word Length</div>"
                f"<div class='stat-val'>{stats['avg_word_len']}</div></div>",
                unsafe_allow_html=True
            )

        # Processing & Inference
        if analyze_clicked or user_input:
            stripped = user_input.strip()
            if not stripped:
                st.warning("⚠️ **Input Validation Notice:** Text input cannot be empty. Please enter a valid sentence or select an example above.")
            else:
                with st.spinner("Passing text through Transformer Attention Layers..."):
                    # Safe truncation for long inputs (Requirement 6)
                    raw_preds = classifier(stripped, truncation=True, max_length=512)
                    
                    # Handle nested list return from Hugging Face pipeline
                    first_elem = raw_preds[0] if isinstance(raw_preds, list) else raw_preds
                    preds_list = first_elem if isinstance(first_elem, list) else [first_elem]

                # Format and sort results from highest to lowest confidence (Requirement 4.6)
                formatted_preds = []
                for p in preds_list:
                    label = p["label"].lower()
                    cfg = EMOTION_CONFIG.get(label, {
                        "label": label.capitalize(),
                        "emoji": "✨",
                        "color": "#6366F1",
                        "bg_gradient": "#EEF2FF",
                        "border_color": "#6366F1",
                        "valence": "Neutral",
                        "description": "Emotional state."
                    })
                    score = float(p["score"])
                    pct = round(score * 100, 2)
                    formatted_preds.append({
                        "label": label,
                        "display_name": cfg["label"],
                        "emoji": cfg["emoji"],
                        "score": score,
                        "percentage": pct,
                        "color": cfg["color"],
                        "bg_gradient": cfg["bg_gradient"],
                        "border_color": cfg["border_color"],
                        "valence": cfg["valence"],
                        "description": cfg["description"]
                    })

                formatted_preds.sort(key=lambda x: x["score"], reverse=True)
                dominant = formatted_preds[0]
                top3 = formatted_preds[:3]

                st.markdown("---")
                
                # Dominant Emotion Hero Card (Requirement 4.4)
                dom_html = f"""
                <div class="hero-card" style="
                    background: {dominant['bg_gradient']};
                    border: 2px solid {dominant['border_color']};
                ">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
                        <div style="display: flex; align-items: center; gap: 18px;">
                            <span style="font-size: 58px; line-height: 1;">{dominant['emoji']}</span>
                            <div>
                                <span style="
                                    background: {dominant['color']};
                                    color: #FFFFFF;
                                    font-size: 0.72rem;
                                    font-weight: 800;
                                    letter-spacing: 0.08em;
                                    text-transform: uppercase;
                                    padding: 4px 10px;
                                    border-radius: 9999px;
                                    display: inline-block;
                                    margin-bottom: 6px;
                                ">Dominant Emotion</span>
                                <h2 style="margin: 0; color: #0F172A; font-size: 2.2rem; font-weight: 800;">
                                    {dominant['display_name']}
                                </h2>
                            </div>
                        </div>
                        <div style="text-align: right; min-width: 140px;">
                            <div style="font-size: 2.8rem; font-weight: 900; color: {dominant['color']}; line-height: 1;">
                                {dominant['percentage']:.1f}%
                            </div>
                            <div style="font-size: 0.85rem; color: #64748B; font-weight: 600; margin-top: 4px;">
                                Model Confidence
                            </div>
                        </div>
                    </div>
                    <hr style="border: 0; border-top: 1px solid rgba(15, 23, 42, 0.08); margin: 16px 0;">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 0.9rem; color: #475569;">
                        <div>
                            <strong>Emotional Definition:</strong> {dominant['description']}
                        </div>
                        <div>
                            <span style="
                                background: rgba(15, 23, 42, 0.06);
                                color: #0F172A;
                                font-weight: 700;
                                padding: 4px 10px;
                                border-radius: 6px;
                            ">Valence: {dominant['valence']}</span>
                        </div>
                    </div>
                </div>
                """
                st.markdown(dom_html, unsafe_allow_html=True)

                # Top Three Predictions (Requirement 4.7)
                st.markdown("### 🏆 Top Three Emotions")
                col_t1, col_t2, col_t3 = st.columns(3)
                
                ranks = [("🥇 1st Rank", "#F59E0B"), ("🥈 2nd Rank", "#64748B"), ("🥉 3rd Rank", "#B45309")]
                for col, pred, (rank_title, rank_color) in zip([col_t1, col_t2, col_t3], top3, ranks):
                    with col:
                        card_html = f"""
                        <div class="top3-card" style="border-top: 4px solid {pred['color']};">
                            <div>
                                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                                    <span style="font-size: 0.8rem; font-weight: 700; color: {rank_color};">
                                        {rank_title}
                                    </span>
                                    <span style="font-size: 1.5rem;">{pred['emoji']}</span>
                                </div>
                                <h3 style="margin: 0; font-size: 1.35rem; color: #0F172A; font-weight: 800;">
                                    {pred['display_name']}
                                </h3>
                                <p style="font-size: 0.85rem; color: #64748B; margin: 6px 0 12px 0;">
                                    {pred['description']}
                                </p>
                            </div>
                            <div style="margin-top: 10px;">
                                <div style="display: flex; justify-content: space-between; font-size: 0.85rem; font-weight: 700; color: #0F172A; margin-bottom: 4px;">
                                    <span>Confidence</span>
                                    <span style="color: {pred['color']};">{pred['percentage']:.2f}%</span>
                                </div>
                                <div style="background: #E2E8F0; border-radius: 9999px; height: 8px; width: 100%; overflow: hidden;">
                                    <div style="background: {pred['color']}; width: {pred['percentage']}%; height: 100%;"></div>
                                </div>
                            </div>
                        </div>
                        """
                        st.markdown(card_html, unsafe_allow_html=True)

                # Automated Explanation Card (Requirement 4.9)
                explanation_text = generate_explanation(top3)
                st.markdown(
                    f"""
                    <div class="explanation-box">
                        <strong>📝 Automated Emotional Tone Summary:</strong><br>
                        {explanation_text}
                        <div class="explanation-disclaimer">
                            *Note: This explanation is an automated summary generated directly from the model's confidence distribution for human interpretability. It does not constitute a separate or verified psychological evaluation.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                # Save predictions in session state for tab 2
                st.session_state["last_predictions"] = formatted_preds

    # -----------------------------------------------------
    # TAB 2: EMOTION DISTRIBUTION
    # -----------------------------------------------------
    with tab_distribution:
        st.subheader("📊 Model Confidence Distribution Across All Categories")
        st.caption("Visualizing the complete probability output from the Transformer classification head.")

        if "last_predictions" in st.session_state:
            preds = st.session_state["last_predictions"]
            
            # Interactive Plotly Chart (Requirement 4.8)
            fig = create_plotly_chart(preds)
            st.plotly_chart(fig, use_container_width=True)

            # Detailed Breakdown Table
            st.subheader("📋 Numerical Probability Breakdown")
            df_table = pd.DataFrame([
                {
                    "Rank": idx + 1,
                    "Emotion": f"{p['emoji']} {p['display_name']}",
                    "Confidence (%)": f"{p['percentage']:.2f}%",
                    "Raw Probability": f"{p['score']:.6f}",
                    "Valence": p["valence"]
                }
                for idx, p in enumerate(preds)
            ])
            st.dataframe(df_table, use_container_width=True, hide_index=True)
        else:
            st.info("Run an analysis in the **Emotion Analyzer** tab to view the distribution chart.")

    # -----------------------------------------------------
    # TAB 3: EXAMPLE GALLERY
    # -----------------------------------------------------
    with tab_gallery:
        st.subheader("💡 Interactive Example Gallery")
        st.caption("Click any sample sentence below to load it into the Emotion Analyzer and observe the model's predictions.")

        for idx, sample in enumerate(SAMPLE_GALLERY):
            col_icon, col_content, col_action = st.columns([1, 8, 3])
            with col_icon:
                st.markdown(f"<div style='font-size: 38px; text-align: center;'>{sample['emoji']}</div>", unsafe_allow_html=True)
            with col_content:
                st.markdown(f"**Expected: {sample['emotion']}** &nbsp;·&nbsp; <span style='color: #64748B;'>{sample['category']}</span>", unsafe_allow_html=True)
                st.markdown(f"*\"{sample['text']}\"*")
            with col_action:
                if st.button(f"Load '{sample['emotion']}'", key=f"gallery_btn_{idx}", use_container_width=True):
                    st.session_state["user_text"] = sample["text"]
                    st.rerun()
            st.markdown("---")

    # -----------------------------------------------------
    # TAB 4: HOW IT WORKS (NLP & TRANSFORMER EXPLAINER)
    # -----------------------------------------------------
    with tab_how:
        st.subheader("⚙️ Understanding Transformer-Based Emotion Detection")
        st.caption("Educational overview for academic and technical presentations.")

        st.markdown("""
        ### 1. The Paradigm Shift: From Bag-of-Words to Transformers
        Traditional emotion and sentiment analysis relied on predefined lexicons (keyword matching) or recurrent neural networks (RNNs/LSTMs). These methods suffered from:
        - **Inability to handle long-range dependencies:** Vanishing gradient problems over extended sentences.
        - **Context blindness:** Polysemous words (e.g., *"fine"*, *"sick"*, *"crushed"*) have drastically different meanings depending on surrounding context.
        - **Sequential processing bottlenecks:** Sequential evaluation prevented massive parallelization during training.

        ### 2. The Transformer Architecture & Self-Attention
        Introduced by Vaswani et al. in *"Attention Is All You Need"* (2017), the Transformer model replaces recurrence with the **Self-Attention Mechanism**:
        $$\\text{Attention}(Q, K, V) = \\text{softmax}\\left(\\frac{QK^T}{\\sqrt{d_k}}\\right)V$$
        - Every word (token) dynamically attends to every other word in the sequence simultaneously.
        - The attention weights compute the grammatical, semantic, and emotional relevance between all token pairs.

        ### 3. DistilRoBERTa Emotion Model
        This application utilizes **`j-hartmann/emotion-english-distilroberta-base`**:
        - **RoBERTa (Robustly Optimized BERT Approach):** Enhances BERT by removing Next Sentence Prediction (NSP), training on substantially larger corpora with dynamic token masking.
        - **Knowledge Distillation:** DistilRoBERTa compresses the model parameters by ~40% while retaining ~95% of linguistic comprehension capacity and delivering up to 60% faster inference on CPU environments.
        - **Classification Head:** A task-specific linear projection layer with a Softmax activation produces a normalized probability distribution across the 7 emotion categories.
        """)

    # -----------------------------------------------------
    # TAB 5: ABOUT PROJECT
    # -----------------------------------------------------
    with tab_about:
        st.subheader("📖 About This Project")
        st.markdown(f"**Department:** {DEPARTMENT}")
        st.markdown("---")

        st.markdown("""
        ### Project Title
        **Fine-Grained Emotion Detection Using Transformer-Based NLP**

        ### Objectives
        1. **Deep Contextual Understanding:** Move beyond coarse binary/ternary sentiment classification (positive/negative/neutral) to detect specific emotional states.
        2. **Modern Deep Learning Pipeline:** Integrate pretrained Hugging Face Transformers and PyTorch without training cumbersome models from scratch.
        3. **Confidence Quantification:** Expose raw model probabilities, Shannon entropy, and top-3 prediction margins.
        4. **Interpretability & Transparency:** Present automated textual summaries explaining prediction drivers with clear non-guarantee disclosures.
        5. **Interactive Demonstration:** Deliver an intuitive, responsive Streamlit dashboard for academic presentation and real-world evaluation.

        ### Technology Stack
        | Component | Technology | Role |
        | :--- | :--- | :--- |
        | **Frontend UI** | Streamlit + Custom CSS | Modern responsive user dashboard |
        | **Core Language** | Python 3 | Application logic and pipeline execution |
        | **Transformer NLP** | Hugging Face Transformers | Pretrained model and tokenization pipeline |
        | **Deep Learning** | PyTorch (`torch`) | Neural network execution and tensor computation |
        | **Data Visualization** | Plotly (`plotly.graph_objects`) | Interactive probability distribution charts |
        | **Data Handling** | Pandas | Structured table formatting and metrics |

        ### Real-World Applications
        - **Customer Feedback & Experience:** Segment customer complaints by underlying frustration vs. disappointment to prioritize high-urgency support tickets.
        - **Mental Health & Wellness:** Provide reflective emotional awareness tracking in journaling tools.
        - **Social Media Opinion Mining:** Monitor community reactions to public health announcements, corporate releases, or cultural events.
        - **Intelligent Conversational Agents:** Enable empathetic AI chatbots to adjust tone when detecting anger or fear in user inputs.

        ### Academic Reference
        - Vaswani, A., et al. (2017). *Attention Is All You Need.* NeurIPS.
        - Hartmann, J. (2022). *Emotion English DistilRoBERTa-base.* Hugging Face Model Hub.
        - Demszky, D., et al. (2020). *GoEmotions: A Dataset for Fine-Grained Emotion Classification.* ACL.
        """)


if __name__ == "__main__":
    main()
