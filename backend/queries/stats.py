"""
queries/stats.py -- Aggregated stats for a given section.
"""
from __future__ import annotations
from typing import Optional, List

from db import get_driver
from ingestion.reader import get_sections

_sections_cache: Optional[List[dict]] = None


def _get_sections():
    global _sections_cache
    if _sections_cache is None:
        _sections_cache = get_sections()
    return _sections_cache


ENTITY_COUNT_QUERY = """
MATCH (e:Entity)
WHERE e.first_seen_section <= $n
RETURN count(e) AS count
"""

EDGE_COUNT_QUERY = """
MATCH (a:Entity)-[r:RELATED_TO]-(b:Entity)
WHERE r.first_seen_section <= $n
  AND id(a) < id(b)
RETURN count(r) AS count
"""

TOP_CONNECTED_QUERY = """
MATCH (e:Entity)
WHERE e.first_seen_section <= $n
OPTIONAL MATCH (e)-[r:RELATED_TO]-(other:Entity)
WHERE r.first_seen_section <= $n
  AND other.first_seen_section <= $n
WITH e, count(r) AS degree
ORDER BY degree DESC
LIMIT 5
RETURN e.id AS id, e.name AS name, e.type AS type, degree
"""

NEW_ENTITIES_QUERY = """
MATCH (e:Entity)
WHERE e.first_seen_section = $n
RETURN e.id AS id, e.name AS name, e.type AS type
ORDER BY e.name
"""

NEW_RELATIONSHIPS_QUERY = """
MATCH (a:Entity)-[r:RELATED_TO]-(b:Entity)
WHERE r.first_seen_section = $n
  AND id(a) < id(b)
RETURN a.name AS from_name, b.name AS to_name, r.type AS rel_type, r.description AS description
ORDER BY a.name
"""


def get_stats(n: int) -> dict:
    """Return aggregated stats for section N (graph state up to N)."""
    driver = get_driver()
    sections = _get_sections()
    section_meta = next((s for s in sections if s["number"] == n), {})

    with driver.session() as session:
        entity_count = session.run(ENTITY_COUNT_QUERY, n=n).single()["count"]
        edge_count = session.run(EDGE_COUNT_QUERY, n=n).single()["count"]

        top_connected = [
            {"id": r["id"], "name": r["name"], "type": r["type"], "degree": r["degree"]}
            for r in session.run(TOP_CONNECTED_QUERY, n=n)
        ]
        new_entities = [
            {"id": r["id"], "name": r["name"], "type": r["type"]}
            for r in session.run(NEW_ENTITIES_QUERY, n=n)
        ]
        new_relationships = [
            {
                "from": r["from_name"],
                "to": r["to_name"],
                "type": r["rel_type"],
                "description": r["description"],
            }
            for r in session.run(NEW_RELATIONSHIPS_QUERY, n=n)
        ]

    return {
        "section_number": n,
        "section_title": section_meta.get("title", ""),
        "section_excerpt": section_meta.get("excerpt", ""),
        "total_entities": entity_count,
        "total_edges": edge_count,
        "top_connected": top_connected,
        "new_entities": new_entities,
        "new_relationships": new_relationships,
    }
