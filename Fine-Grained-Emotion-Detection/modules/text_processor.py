"""
Module 2: Text Processing Module
Prepares the input text for analysis, converts text into tokens and numerical representations.
Chapter 5.3 - Text Processing Module
"""

import re
from typing import Dict, Any, List, Optional


class TextProcessor:
    """Handles text preprocessing, sanitization, and token inspection."""

    def __init__(self, max_length: int = 512):
        self.max_length = max_length

    def preprocess(self, text: str) -> str:
        """
        Cleans and normalizes text before feeding it to the tokenizer and Transformer model.
        Removes abnormal spacing, handles basic punctuation formatting while preserving emotion cues.
        """
        if not text:
            return ""
        # Collapse multiple spaces and trim
        cleaned = re.sub(r"\s+", " ", text).strip()
        return cleaned

    def get_text_statistics(self, text: str) -> Dict[str, Any]:
        """Calculates linguistic stats for analytical insight."""
        words = text.split()
        char_count = len(text)
        word_count = len(words)
        sentence_count = len([s for s in re.split(r"[.!?]+", text) if s.strip()]) or 1
        avg_word_length = round(sum(len(w) for w in words) / word_count, 2) if word_count else 0

        # Check for punctuation markers typical of emotional expression
        exclamations = text.count("!")
        questions = text.count("?")

        return {
            "char_count": char_count,
            "word_count": word_count,
            "sentence_count": sentence_count,
            "avg_word_length": avg_word_length,
            "exclamation_count": exclamations,
            "question_count": questions,
        }

    def inspect_tokens(self, text: str, tokenizer=None) -> Dict[str, Any]:
        """
        Converts text into tokens and token IDs if a transformer tokenizer is available.
        Provides educational visualization into transformer token representations.
        """
        cleaned = self.preprocess(text)
        if tokenizer is not None:
            try:
                encoded = tokenizer(
                    cleaned,
                    truncation=True,
                    max_length=self.max_length,
                    return_tensors=None
                )
                tokens = tokenizer.convert_ids_to_tokens(encoded["input_ids"])
                return {
                    "token_count": len(tokens),
                    "tokens": tokens,
                    "input_ids": encoded["input_ids"],
                    "attention_mask": encoded.get("attention_mask", [])
                }
            except Exception as e:
                # Fallback to whitespace tokens
                pass

        # Fallback whitespace tokens
        words = cleaned.split()
        return {
            "token_count": len(words),
            "tokens": words,
            "input_ids": [],
            "attention_mask": []
        }
