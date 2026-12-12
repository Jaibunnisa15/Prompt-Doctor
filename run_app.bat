@echo off
title Fine-Grained Emotion Detection Using Transformer-Based NLP
echo ======================================================================
echo Fine-Grained Emotion Detection Using Transformer-Based NLP
echo Department of Computer Science & Engineering
echo Model: j-hartmann/emotion-english-distilroberta-base
echo Framework: PyTorch, Hugging Face Transformers, Streamlit
echo ======================================================================
echo.
echo Launching Streamlit Web Application at http://localhost:8501...
echo.

if exist .venv\Scripts\streamlit.exe (
    start http://localhost:8501
    .\.venv\Scripts\streamlit.exe run app.py
) else (
    start http://localhost:8501
    streamlit run app.py
)

pause
