# Fine-Grained Emotion Detection Using Transformer-Based NLP

**Department of Computer Science & Engineering**  
*Final Year B.Tech Capstone Project Demonstration*

[![Python Version](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0%2B-orange.svg)](https://pytorch.org/)
[![Transformers](https://img.shields.io/badge/Hugging%20Face-Transformers-yellow.svg)](https://huggingface.co/)
[![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-red.svg)](https://streamlit.io/)
[![Plotly](https://img.shields.io/badge/Visualization-Plotly-purple.svg)](https://plotly.com/)
[![License](https://img.shields.io/badge/Academic-Open%20Research-green.svg)]()

---

## 📌 1. Project Overview & Objective

Traditional sentiment analysis categorizes textual data into broad, coarse buckets: **Positive**, **Negative**, or **Neutral**. While useful for broad polarity checks, sentiment analysis is fundamentally blind to specific affective states:
- A customer expressing **Anger** requires urgent escalation, whereas a customer expressing **Sadness** warrants empathetic support—yet traditional sentiment analysis marks both as merely *"Negative"*.
- A user expressing **Surprise** conveys discovery or astonishment, whereas **Joy** signifies delight or celebration—yet both are lumped under *"Positive"*.

This application implements **Fine-Grained Emotion Detection** using deep Transformer representations to identify specific, discrete human emotions from user-supplied sentences, customer reviews, and social media posts.

The application leverages the state-of-the-art pretrained **`j-hartmann/emotion-english-distilroberta-base`** model, classifying text across the seven universal emotional states defined in affective computing (Ekman's taxonomy + neutral):
1. 😄 **Joy** (Happiness, celebration, delight, elation)
2. 😲 **Surprise** (Astonishment, unexpected discovery, wonder)
3. 😐 **Neutral** (Objective, factual, balanced statements)
4. 😢 **Sadness** (Sorrow, grief, melancholy, loneliness)
5. 😡 **Anger** (Frustration, outrage, irritation, hostility)
6. 😨 **Fear** (Anxiety, panic, dread, apprehension)
7. 🤢 **Disgust** (Revulsion, aversion, strong distaste)

---

## 🏗️ 2. System Architecture & Workflow

```mermaid
flowchart TD
    A["Raw User Text Input"] --> B["Input Validation & Sanitization"]
    B --> C["Byte-Pair Encoding Tokenizer\n(BPE Vocab: 50,265 tokens)"]
    C --> D["Truncation / Padding\n(Max 512 Tokens)"]
    D --> E["DistilRoBERTa Encoder Stack\n(6 Layers, 12 Attention Heads, 768 Hidden Dim)"]
    E --> F["Pooled Representation\n(<s> Token Embedding)"]
    F --> G["Classification Head\n(Linear Dense Layer)"]
    G --> H["Softmax Activation Layer\n(7-Class Probability Vector)"]
    H --> I["Score Aggregation & Sorting\n(Highest to Lowest Confidence)"]
    I --> J["Streamlit Reactive UI Dashboard"]
    J --> K["Dominant Emotion Hero Card"]
    J --> L["Top 3 Emotion Ranked Cards"]
    J --> M["Plotly Horizontal Distribution Chart"]
    J --> N["Shannon Entropy & Statistics"]
    J --> O["Automated Tone Synthesis"]
```

---

## 💻 3. Technology Stack

| Layer | Component | Specification / Version | Function |
| :--- | :--- | :--- | :--- |
| **Frontend UI** | Streamlit | `>=1.35.0` | Modern, responsive reactive web dashboard |
| **Styling** | Custom CSS | Plus Jakarta Sans | Typography, glassmorphism cards, emotion badges |
| **Core Backend** | Python | `3.9+` | Runtime environment and application logic |
| **Deep Learning** | PyTorch (`torch`) | `>=2.0.0` | Tensor calculations and neural network inference |
| **Transformer NLP** | Hugging Face Transformers | `>=4.40.0` | Pretrained pipeline, tokenization, model weights |
| **Pretrained Model** | DistilRoBERTa | `j-hartmann/emotion-english-distilroberta-base` | 6 Transformer layers, 82M parameters, 7 emotion classes |
| **Visualization** | Plotly Graph Objects | `>=5.18.0` | Interactive horizontal probability distribution chart |
| **Data Structures** | Pandas | `>=2.0.0` | Tabular data manipulation and score structuring |

---

## 🌟 4. Comprehensive Dashboard Features

### 🔍 Section 1: Emotion Analyzer
- **Interactive Text Input:** Large text area accepting sentences, paragraphs, feedback, or tweets.
- **⚡ 1-Click Benchmark Chips:** Quick test buttons for all 7 emotion classes immediately populate and run the model.
- **Dominant Emotion Hero Card:**
  - High-contrast visual card dynamically themed to the predicted emotion.
  - Large emotion emoji (64px) and bold title.
  - Model confidence percentage (e.g., `94.6%`).
  - Valence badge (`Positive`, `Negative`, `Neutral`, or `Dynamic`).
  - Semantic emotional definition.
- **Top 3 Predicted Emotions Grid:**
  - Ranked cards (🥇 1st Rank, 🥈 2nd Rank, 🥉 3rd Rank).
  - Individual progress bars visually demonstrating probability share.
- **📝 Automated Tone Synthesis:**
  - Generated dynamically from the Softmax confidence distribution.
  - Highlights dominant intensity, secondary nuances, and prediction entropy.
  - Includes a clear interpretability disclosure.
- **📥 Download Structured Report (JSON):** Export complete analysis data including timestamps, text stats, dominant emotion, and all 7 class scores for project documentation.

### 📊 Section 2: Emotion Distribution
- **Interactive Plotly Horizontal Bar Chart:** Visualizes all 7 emotion probabilities sorted from highest to lowest with custom color coding.
- **Prediction Shannon Entropy ($H$):** Measures emotional certainty vs ambiguity ($H = -\sum p_i \log_2(p_i)$).
- **Dominant Lead Margin:** Percentage margin between 1st and 2nd ranked emotions.
- **Numerical Breakdown Table:** Structured table with rank, emotion name, confidence %, raw float probability, and valence.

### 📈 Section 3: Text Statistics
- **Word Count**
- **Character Count** (total and without spaces)
- **Sentence Count**
- **Average Word Length**
- **Estimated Reading Time** (seconds based on 200 WPM)

### 💡 Section 4: Example Gallery
- Curated real-world sentences across diverse domains:
  - 🎓 Academic Success (Joy)
  - 💔 Personal Separation (Sadness)
  - 🛑 Consumer Outrage (Anger)
  - ⚡ Exam Dread (Fear)
  - 🎁 Unexpected Celebration (Surprise)
  - 🤢 Contaminated Environment (Disgust)
  - 📅 Administrative Schedule (Neutral)
  - 🎭 Complex Bittersweet Sentence (Mixed Joy/Sadness)
- One-click *"Load & Analyze"* buttons.

### ⚙️ Section 5: How It Works
- Educational walkthrough of NLP, Transformers, Multi-Head Scaled Dot-Product Attention:
  $$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V$$
- DistilRoBERTa Knowledge Distillation mechanics.
- Softmax probability distribution and classification head.

### 📖 Section 6: About Project
- Academic project presentation format for B.Tech Computer Science & Engineering.
- Real-world applications (Customer Service Escalation, Mental Health Well-Being Tracking, Brand Reputation Mining, Empathetic Chatbots).
- Privacy and ethical AI governance statement.

---

## 🚀 5. Installation & Execution Guide

### Prerequisites
- Python 3.9, 3.10, 3.11, 3.12, 3.13, or 3.14.
- Internet connectivity on first run to download model weights (~329 MB) from Hugging Face Hub (subsequent runs use local cache).

### Step 1: Clone or Navigate to Project
```bash
cd "PROMPT DOCTOR PRO"
```

### Step 2: Install Required Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Launch the Streamlit Application
Start the application using:
```bash
streamlit run app.py
```
*Or, on Windows, simply double-click **`run_app.bat`**.*

The dashboard will open automatically in your default web browser at:
```
http://localhost:8501
```

---

## 🔬 6. Pretrained Model Information

- **Model Identifier:** `j-hartmann/emotion-english-distilroberta-base`
- **Base Architecture:** `distilroberta-base` (Sanh et al., 2019)
- **Training Corpora:** Fine-tuned on 6 diverse emotion datasets (including GoEmotions, DailyDialog, Emotion-stimulus, ISEAR, and Twitter emotion datasets) mapped into Ekman's 6 basic emotions + neutral.
- **Parameters:** ~82 Million parameters.
- **Efficiency:** ~40% fewer parameters and ~60% faster inference than standard RoBERTa-base while retaining ~95% performance.
- **Max Sequence Length:** 512 tokens (safe truncation is enforced in `app.py`).

---

## 🔒 7. Privacy & Responsible AI Disclosure

1. **Zero Data Retention:** User-submitted text is processed transiently in volatile memory during the active session. No inputs or outputs are stored to disk, databases, or remote telemetry servers.
2. **Model Confidence Disclaimer:** Probability scores represent statistical associations learned by the neural network on benchmark data. They do not constitute guaranteed psychological truth or certified clinical assessment of a person's actual feelings.
3. **No Hardcoded Predictions:** All inferences are generated live by the PyTorch model pipeline.

---

## 🏛️ 8. Academic Project Metadata

- **Institution:** Department of Computer Science & Engineering
- **Demonstration:** Final Year B.Tech Computer Science Capstone Project
- **Primary Model:** `j-hartmann/emotion-english-distilroberta-base`
- **Application Entry Point:** `app.py`
