"""
extractor.py — Uses local Ollama (gpt-oss:20b) to extract entities and relationships
from each story section.

The LLM is prompted once per section with a strict JSON schema.
temperature=0 ensures deterministic output.

Output schema per section:
{
  "entities": [
    { "name": str, "type": "PERSON|PLACE|ORG|OBJECT" }
  ],
  "relationships": [
    { "from": str, "to": str, "type": str, "description": str }
  ]
}

Relationship types extracted (non-exhaustive, LLM chooses appropriate ones):
  HIRED_BY, INVESTIGATES, THREATENS, MARRIED_TO, WORKS_FOR,
  SUSPECTS, DECEIVES, FOLLOWS, LOCATED_AT, OWNS, RELATED_TO, FEARS
"""

import json
import re
import httpx
from config import OLLAMA_BASE_URL, OLLAMA_MODEL

EXTRACTION_PROMPT = """\
Analyze the following excerpt from the Sherlock Holmes story "A Scandal in Bohemia".

Extract:
1. "entities": List of named entities (PERSON, PLACE, ORG, OBJECT)
2. "relationships": List of relationships between entities (from, to, type, description)

YOU MUST OUTPUT STRICT JSON ONLY. NO CONVERSATION. NO EXPLANATIONS. NO MARKDOWN.
Return ONLY a JSON object exactly matching this example schema:
{{
  "entities": [
    {{ "name": "Sherlock Holmes", "type": "PERSON" }}
  ],
  "relationships": [
    {{ "from": "Sherlock Holmes", "to": "Irene Adler", "type": "INVESTIGATES", "description": "Holmes is hired to investigate Irene" }}
  ]
}}

Story excerpt (Section {section_number} of 5 — "{section_title}"):
---
{section_text}
---
"""


def _call_ollama(prompt: str) -> str:
    """Send a prompt to Ollama and return the raw response text."""
    url = f"{OLLAMA_BASE_URL}/api/chat"
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": "You are a data extraction assistant. You output strict and valid JSON only. Do not provide any conversational prefix."},
            {"role": "user", "content": prompt}
        ],
        "stream": False,
        "options": {
            "temperature": 0,
            "num_ctx": 8192,
        },
        "format": "json"
    }
    response = httpx.post(url, json=payload, timeout=300.0)
    response.raise_for_status()
    data = response.json()
    return data.get("message", {}).get("content", "")


def _parse_response(raw: str) -> dict:
    """Parse LLM JSON output, with fallback cleanup for minor formatting issues."""
    raw = raw.strip()

    # Strip markdown code fences if the model ignores the format directive
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Try to extract the first JSON object from the response
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError(f"Could not parse LLM response as JSON:\n{raw[:500]}")


def _truncate_section(text: str, max_chars: int = 6000) -> str:
    """Truncate section text to fit within context window safely."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n[... truncated for context window ...]"


def extract_section(section: dict) -> dict:
    """
    Run LLM extraction on a single section.

    Returns:
      {
        "section_number": int,
        "entities": [...],
        "relationships": [...]
      }
    """
    truncated_text = _truncate_section(section["text"])
    prompt = EXTRACTION_PROMPT.format(
        section_number=section["number"],
        section_title=section["title"],
        section_text=truncated_text,
    )

    print(f"  [extractor] Calling Ollama for section {section['number']}...")
    raw = _call_ollama(prompt)
    parsed = _parse_response(raw)

    entities = parsed.get("entities", [])
    relationships = parsed.get("relationships", [])

    print(
        f"  [extractor] Section {section['number']}: "
        f"{len(entities)} entities, {len(relationships)} relationships"
    )

    # Validate and clean entity types
    valid_types = {"PERSON", "PLACE", "ORG", "OBJECT"}
    for e in entities:
        if e.get("type") not in valid_types:
            e["type"] = "PERSON"  # Safe default

    return {
        "section_number": section["number"],
        "entities": entities,
        "relationships": relationships,
    }


def extract_all_sections(sections: list[dict]) -> list[dict]:
    """Run extraction on all 5 sections sequentially."""
    results = []
    for section in sections:
        result = extract_section(section)
        results.append(result)
    return results
