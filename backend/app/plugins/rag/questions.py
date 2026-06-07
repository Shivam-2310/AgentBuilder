"""Conversational slot-filling questions for RAG agents."""

from typing import Any

RAG_SLOT_QUESTIONS = [
    {
        "field": "business_domain",
        "question": "What domain or department will this chatbot serve? (e.g., HR, Legal, Customer Support, IT Helpdesk)",
        "type": "text",
        "required": True,
        "hint": "This helps me understand the context and tailor responses appropriately.",
    },
    {
        "field": "knowledge_description",
        "question": "What types of documents or knowledge sources will the chatbot use? (e.g., employee handbooks, product manuals, FAQs, company policies)",
        "type": "text",
        "required": True,
        "hint": "Describe the kind of information the chatbot should know about.",
    },
    {
        "field": "target_audience",
        "question": "Who will be the primary users of this chatbot?",
        "type": "select",
        "options": ["Employees", "Customers", "Partners", "General Public", "Internal Team"],
        "required": True,
        "hint": "This helps set the right tone and access level.",
    },
    {
        "field": "response_style",
        "question": "What style of responses should the chatbot use?",
        "type": "select",
        "options": ["Professional & Formal", "Friendly & Casual", "Technical & Detailed", "Concise & Direct"],
        "required": True,
        "hint": "This affects how the chatbot communicates.",
    },
    {
        "field": "include_citations",
        "question": "Should the chatbot include source citations in its answers?",
        "type": "boolean",
        "required": True,
        "hint": "Citations show where the information came from. Recommended for compliance-heavy domains.",
    },
    {
        "field": "documents",
        "question": "Please upload the documents that will form the chatbot's knowledge base (PDF, DOCX, TXT, CSV). You can upload multiple files.",
        "type": "file_upload",
        "required": True,
        "hint": "These documents will be processed and used to answer questions.",
    },
]

QUESTION_SEQUENCE = ["business_domain", "knowledge_description", "target_audience", "response_style", "include_citations", "documents"]


def get_next_unanswered(collected: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the next question(s) that haven't been answered yet."""
    for field in QUESTION_SEQUENCE:
        if field not in collected or collected[field] is None:
            for q in RAG_SLOT_QUESTIONS:
                if q["field"] == field:
                    return [q]
    return []
