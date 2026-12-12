"""
Module 1: User Input Module
Handles text entry, input validation, sample preset loading, and batch file inputs.
Chapter 5.3 - User Input Module
"""

import json
import re
from pathlib import Path
from typing import Tuple, List, Dict, Optional, Any

DATA_PATH = Path(__file__).parent.parent / "data" / "sample_test_cases.json"


def load_sample_test_cases() -> List[Dict[str, Any]]:
    """Loads preconfigured sample test cases from Chapter 6.1 of the report."""
    if DATA_PATH.exists():
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("test_cases", [])
    return []


def validate_user_input(text: Optional[str]) -> Tuple[bool, str]:
    """
    Validates the text provided by the user.
    Functional Requirement 2: Check whether the entered text is empty before processing it.
    
    Returns:
        (is_valid, error_message)
    """
    if text is None:
        return False, "Input text is required."
    
    stripped = text.strip()
    if not stripped:
        return False, "Input cannot be empty or contain only whitespace. Please enter a valid sentence or paragraph."
    
    if len(stripped) < 2:
        return False, "Input text is too short to detect meaningful emotional context. Please enter at least 2 characters."
        
    return True, ""


def clean_input_text(text: str) -> str:
    """Standardizes whitespaces and line endings."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()

