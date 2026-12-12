from app.ai.service import analyze_text_document, score_resume_against_job


def test_analyze_text_document_returns_summary_and_sentiment():
    result = analyze_text_document(
        "We are excited to launch the new AI platform. The team is motivated and the roadmap looks strong."
    )

    assert result["summary"]
    assert result["sentiment"] in {"positive", "neutral", "negative"}
    assert "confidence" in result


def test_resume_match_score_is_between_zero_and_hundred():
    resume = "Python, Flask, SQL, Kubernetes, machine learning, leadership, stakeholder management"
    job_description = "Looking for Python developer with Flask, SQL, Kubernetes, and leadership experience"

    score = score_resume_against_job(resume, job_description)

    assert 0 <= score <= 100
