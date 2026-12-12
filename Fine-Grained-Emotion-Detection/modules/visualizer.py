"""
Module 5: Output Display Module
Generates visual components, metric badges, charts, and test evaluation tables.
Chapter 5.3 - Output Display Module
"""

import pandas as pd
import streamlit as st
from typing import Dict, Any, List
from config import EMOTION_META, DEFAULT_EMOTION_META


def get_emotion_meta(label: str) -> Dict[str, str]:
    """Retrieves visual metadata (emoji, color, bg_color) for an emotion."""
    return EMOTION_META.get(label.lower(), {
        "label": label.capitalize(),
        **DEFAULT_EMOTION_META
    })


def render_dominant_emotion_card(dominant: Dict[str, Any], engine_name: str, valence_info: Dict[str, str]):
    """Renders an attractive hero card for the predicted primary emotion."""
    meta = get_emotion_meta(dominant["label"])
    
    html = f"""
    <div style="
        background: linear-gradient(135deg, {meta['bg_color']} 0%, #FFFFFF 100%);
        border: 2px solid {meta['color']};
        border-radius: 14px;
        padding: 24px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);
        margin-bottom: 20px;
    ">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
            <div style="display: flex; align-items: center; gap: 16px;">
                <span style="font-size: 54px; line-height: 1;">{meta['emoji']}</span>
                <div>
                    <span style="
                        background-color: {meta['color']};
                        color: white;
                        font-weight: 700;
                        font-size: 11px;
                        letter-spacing: 0.08em;
                        text-transform: uppercase;
                        padding: 4px 10px;
                        border-radius: 20px;
                        display: inline-block;
                        margin-bottom: 6px;
                    ">PRIMARY PREDICTION</span>
                    <h2 style="margin: 0; color: #1E293B; font-size: 32px; font-weight: 800;">
                        {meta['label']}
                    </h2>
                </div>
            </div>
            <div style="text-align: right; min-width: 140px;">
                <div style="font-size: 38px; font-weight: 900; color: {meta['color']};">
                    {dominant['formatted']}
                </div>
                <div style="font-size: 13px; color: #64748B; font-weight: 600;">Model Confidence</div>
            </div>
        </div>
        <hr style="border: 0; border-top: 1px solid rgba(0,0,0,0.08); margin: 16px 0;">
        <div style="display: flex; justify-content: space-between; align-items: center; font-size: 13px; color: #475569;">
            <div>
                <strong>Description:</strong> {meta.get('description', '')}
            </div>
            <div>
                <span style="
                    background: {valence_info.get('color', '#6366F1')}20;
                    color: {valence_info.get('color', '#6366F1')};
                    font-weight: 700;
                    padding: 4px 10px;
                    border-radius: 6px;
                ">Valence: {valence_info.get('valence', 'Neutral')}</span>
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_confidence_chart(scores_list: List[Dict[str, Any]]):
    """Renders a clean horizontal bar chart using Streamlit native dataframe & progress."""
    df = pd.DataFrame([
        {
            "Emotion": item["display_name"],
            "Confidence (%)": item["percentage"],
            "Score": item["score"],
            "Label": item["label"]
        }
        for item in scores_list
    ])
    
    st.subheader("📊 Emotion Confidence Distribution")
    
    # Render progress bars for visual clarity
    for _, row in df.iterrows():
        meta = get_emotion_meta(row["Label"])
        col1, col2, col3 = st.columns([2, 6, 2])
        with col1:
            st.markdown(f"**{meta['emoji']} {row['Emotion']}**")
        with col2:
            st.progress(float(row["Score"]))
        with col3:
            st.markdown(f"**{row['Confidence (%)']:.2f}%**")


def render_metrics_row(analysis: Dict[str, Any], text_stats: Dict[str, Any]):
    """Renders high-level overview metrics."""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="Certainty Level",
            value=analysis["certainty"],
            help="Degree of distinction between dominant and secondary emotions."
        )
    with col2:
        st.metric(
            label="Confidence Margin",
            value=f"+{analysis['margin']:.2f}%",
            help="Gap between top prediction and runner-up prediction."
        )
    with col3:
        st.metric(
            label="Word Count",
            value=text_stats.get("word_count", 0),
            help="Total words analyzed in the input text."
        )
    with col4:
        st.metric(
            label="Punctuation Cues",
            value=f"{text_stats.get('exclamation_count', 0)}!",
            help="Number of exclamation marks detected in input."
        )
