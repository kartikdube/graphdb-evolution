"""
pipeline.py -- Orchestrates the full ingestion pipeline.

Steps:
  1. Load + split SH.txt into 5 sections
  2. Call Ollama for each section -> entities + relationships
  3. Write everything to Neo4j
"""
from __future__ import annotations
from typing import Optional

from ingestion.reader import get_sections
from ingestion.extractor import extract_all_sections
from ingestion.writer import clear_graph, write_all


def run_pipeline(story_path: Optional[str] = None, clear: bool = True) -> dict:
    print("\n=== INGESTION PIPELINE START ===")

    if clear:
        print("[pipeline] Clearing existing graph...")
        clear_graph()

    print("[pipeline] Loading and splitting story...")
    sections = get_sections(story_path)
    print(f"[pipeline] {len(sections)} sections loaded.")

    for sec in sections:
        print(f"  Section {sec['number']}: {sec['title']} "
              f"(lines {sec['line_start']}–{sec['line_end']}, {len(sec['text'])} chars)")

    print("\n[pipeline] Extracting entities and relationships via Ollama...")
    extractions = extract_all_sections(sections)

    print("\n[pipeline] Writing to Neo4j...")
    write_all(sections, extractions)

    total_entities = sum(len(e["entities"]) for e in extractions)
    total_rels = sum(len(e["relationships"]) for e in extractions)

    print(f"\n=== INGESTION COMPLETE ===")
    print(f"  Sections:      {len(sections)}")
    print(f"  Entity mentions: {total_entities}")
    print(f"  Relationships:   {total_rels}")

    return {
        "sections": len(sections),
        "entity_mentions": total_entities,
        "relationships": total_rels,
    }
