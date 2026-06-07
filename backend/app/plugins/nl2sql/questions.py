"""Conversational slot-filling questions for NL2SQL agents."""

from typing import Any

NL2SQL_SLOT_QUESTIONS = [
    {
        "field": "database_description",
        "question": "What does this database contain? Describe the business domain and what kind of data it holds.",
        "type": "text",
        "required": True,
        "hint": "e.g., 'This database contains customer orders, products, and inventory for our e-commerce store.'",
    },
    {
        "field": "target_audience",
        "question": "Who will be querying this database using natural language?",
        "type": "select",
        "options": ["Business Analysts", "Executives", "Sales Team", "Customer Support", "Engineers", "General Employees"],
        "required": True,
        "hint": "This helps set the right level of detail in responses.",
    },
    {
        "field": "response_style",
        "question": "What style should the responses use?",
        "type": "select",
        "options": ["Professional & Formal", "Conversational", "Technical & Detailed", "Executive Summary"],
        "required": True,
        "hint": "Executives prefer summaries; analysts want details.",
    },
    {
        "field": "database_file",
        "question": "Please upload your SQLite database file (.db). I'll inspect the schema and set up the agent.",
        "type": "file_upload",
        "required": True,
        "hint": "Upload a .db or .sqlite file. The database is only used for setup — not exposed to end users.",
    },
]

QUESTION_SEQUENCE = ["database_description", "target_audience", "response_style", "database_file"]


def get_next_unanswered(collected: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the next question(s) that haven't been answered yet."""
    for field in QUESTION_SEQUENCE:
        if field not in collected or collected[field] is None:
            for q in NL2SQL_SLOT_QUESTIONS:
                if q["field"] == field:
                    return [q]
    return []
