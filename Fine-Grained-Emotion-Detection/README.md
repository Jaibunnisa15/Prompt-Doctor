# Fine-Grained Emotion Detection Using Transformer-Based NLP
**Department of Computer Science & Engineering, SUIET, Mukka**

An end-to-end Natural Language Processing system that detects fine-grained emotions (Joy, Sadness, Anger, Fear, Love, Surprise) from textual sentences, customer feedback, and social media posts using pretrained Transformer language models and Streamlit.

---

## 🌟 Key Features
- **Transformer NLP Architecture:** Integrates state-of-the-art pretrained Hugging Face Transformers (`DistilBERT` and `RoBERTa GoEmotions`).
- **5-Module Modular Design (Chapter 5.3):**
  1. *User Input Module:* Text area, input sanitization, and empty text validation.
  2. *Text Processing Module:* Linguistic statistics, token extraction, and preprocessing.
  3. *Emotion Detection Module:* Deep learning transformer pipeline with fallback support.
  4. *Confidence Score Module:* Probability calculation, certainty classification, and Shannon entropy.
  5. *Output Display Module:* Dominant emotion card with emojis, bar charts, and data tables.
- **Pre-Loaded Benchmark Evaluation (Chapter 6.1):** 1-click execution for all 6 official benchmark test cases.
- **Batch Processing & Opinion Mining (Chapter 1.3 & 7):** Upload `.csv` or `.txt` files to analyze social media comments or customer reviews with downloadable reports.
- **Interactive Academic Documentation:** Embedded documentation with System Architecture diagrams and Use Case specifications right inside the app.

---

## 🚀 Quick Start Guide

### 1. Requirements
Ensure Python 3.9+ is installed. Install required packages:
```bash
pip install -r requirements.txt
```

### 2. Launch the Web Interface
Double-click `run_app.bat` on Windows or execute:
```bash
python -m streamlit run app.py
```
Open your browser at `http://localhost:8501`.

### 3. Run Automated Tests
```bash
python tests/test_pipeline.py
```

---

## 🧪 Benchmark Test Cases (Chapter 6.1)
| Sl. No. | Input Text | Expected Emotion |
| :---: | :--- | :---: |
| 1 | I am very happy because I passed my exam! | **Joy** |
| 2 | I feel sad because I lost my favorite book. | **Sadness** |
| 3 | I am angry about this unfair decision. | **Anger** |
| 4 | I am scared about tomorrow's results. | **Fear** |
| 5 | I love spending time with my family. | **Love** |
| 6 | Wow! I never expected this wonderful surprise. | **Surprise** |

---

## 📂 Project Structure
```text
Fine-Grained-Emotion-Detection/
│
├── app.py                     # Main Streamlit web application
├── config.py                  # Model configs, emotion labels, color palette
├── requirements.txt           # Project dependencies
├── run_app.bat                # 1-click batch launcher
│
├── modules/
│   ├── __init__.py
│   ├── input_handler.py       # Module 1: User input & validation
│   ├── text_processor.py      # Module 2: Text processing & tokens
│   ├── model_loader.py        # Module 3: Transformer emotion detection
│   ├── score_calculator.py    # Module 4: Confidence score generation
│   └── visualizer.py          # Module 5: Output display & charts
│
├── data/
│   └── sample_test_cases.json # Chapter 6 benchmark test cases
│
├── docs/
│   └── project_report.md      # Full 8-chapter project report
│
└── tests/
    └── test_pipeline.py       # Unit tests for verification
```

---

## 🏛️ Academic Context
- **Institution:** Srinivas University Institute of Engineering & Technology (SUIET), Mukka
- **Department:** Department of Computer Science & Engineering
