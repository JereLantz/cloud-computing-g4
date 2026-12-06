"""Retrieval for the "Ask Company Brain" feature (RAG = retrieval-augmented generation).

This package does the *retrieval* half: given a question, find the passages
(record facts, agreement sections, guide sections) that an answer must be based on.
The *generation* half (sending those passages to a language model) is added later
in POST /api/ask, see docs/decisions.md ADR-011.
"""
