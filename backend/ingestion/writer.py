"""
writer.py — Writes extracted graph data to Neo4j using Cypher.

Graph model:
  (:Story)          — the top-level story node
  (:Section)        — one per narrative section (1–5)
  (:Entity)         — named entities (people, places, etc.)

Relationships:
  (Story)-[:HAS_SECTION]->(Section)
  (Section)-[:NEXT]->(Section)
  (Entity)-[:APPEARS_IN { mention_count }]->(Section)
  (Entity)-[:RELATED_TO { type, weight, description, first_seen_section, last_seen_section, sections[] }]->(Entity)

Temporal model:
  - Entity.first_seen_section / last_seen_section tracks when each entity appears
  - RELATED_TO.weight increments with each re-occurrence
  - RELATED_TO.sections[] tracks which sections the relationship appears in
"""

from neo4j import Driver
from db import get_driver


# ---------------------------------------------------------------------------
# Schema / Constraints
# ---------------------------------------------------------------------------

CONSTRAINT_QUERIES = [
    "CREATE CONSTRAINT IF NOT EXISTS FOR (s:Story) REQUIRE s.id IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (s:Section) REQUIRE s.id IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE",
]


def create_constraints():
    driver = get_driver()
    with driver.session() as session:
        for q in CONSTRAINT_QUERIES:
            session.run(q)
    print("[writer] Constraints created.")


# ---------------------------------------------------------------------------
# Clear existing data (for re-ingestion)
# ---------------------------------------------------------------------------

def clear_graph():
    driver = get_driver()
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
    print("[writer] Graph cleared.")


# ---------------------------------------------------------------------------
# Story + Section nodes
# ---------------------------------------------------------------------------

STORY_UPSERT = """
MERGE (s:Story { id: $id })
SET s.title  = $title,
    s.author = $author
RETURN s
"""

SECTION_UPSERT = """
MERGE (sec:Section { id: $id })
SET sec.number     = $number,
    sec.title      = $title,
    sec.line_start = $line_start,
    sec.line_end   = $line_end,
    sec.excerpt    = $excerpt
"""

STORY_HAS_SECTION = """
MATCH (story:Story { id: $story_id })
MATCH (sec:Section { id: $section_id })
MERGE (story)-[:HAS_SECTION]->(sec)
"""

SECTION_NEXT = """
MATCH (a:Section { number: $n1 }), (b:Section { number: $n2 })
MERGE (a)-[:NEXT]->(b)
"""


def write_story(sections: list[dict]):
    driver = get_driver()

    story_id = "scandal_in_bohemia"
    story_title = "A Scandal in Bohemia"
    story_author = "Arthur Conan Doyle"

    with driver.session() as session:
        # Story node
        session.run(STORY_UPSERT, id=story_id, title=story_title, author=story_author)

        # Section nodes
        for sec in sections:
            section_id = f"section_{sec['number']}"
            session.run(
                SECTION_UPSERT,
                id=section_id,
                number=sec["number"],
                title=sec["title"],
                line_start=sec["line_start"],
                line_end=sec["line_end"],
                excerpt=sec["excerpt"],
            )
            session.run(STORY_HAS_SECTION, story_id=story_id, section_id=section_id)

        # NEXT chain: section 1→2→3→4→5
        for i in range(1, 5):
            session.run(SECTION_NEXT, n1=i, n2=i + 1)

    print(f"[writer] Story and {len(sections)} sections written.")


# ---------------------------------------------------------------------------
# Entity nodes
# ---------------------------------------------------------------------------

ENTITY_UPSERT = """
MERGE (e:Entity { id: $id })
ON CREATE SET
    e.name                = $name,
    e.type                = $type,
    e.first_seen_section  = $section,
    e.last_seen_section   = $section
ON MATCH SET
    e.last_seen_section   = CASE WHEN $section > e.last_seen_section
                                 THEN $section ELSE e.last_seen_section END,
    e.first_seen_section  = CASE WHEN $section < e.first_seen_section
                                 THEN $section ELSE e.first_seen_section END
"""

ENTITY_APPEARS_IN = """
MATCH (e:Entity { id: $entity_id })
MATCH (sec:Section { number: $section_number })
MERGE (e)-[r:APPEARS_IN]->(sec)
ON CREATE SET r.mention_count = 1
ON MATCH  SET r.mention_count = r.mention_count + 1
"""


def _entity_id(name: str) -> str:
    """Create a stable entity ID from its canonical name."""
    return name.lower().strip().replace(" ", "_").replace(".", "").replace("'", "")


def write_entities(extractions: list[dict]):
    """Write all entity nodes and APPEARS_IN edges for all sections."""
    driver = get_driver()

    with driver.session() as session:
        for result in extractions:
            sec_num = result["section_number"]
            for entity in result["entities"]:
                name = entity["name"].strip()
                etype = entity["type"]
                eid = _entity_id(name)

                session.run(
                    ENTITY_UPSERT,
                    id=eid,
                    name=name,
                    type=etype,
                    section=sec_num,
                )
                session.run(
                    ENTITY_APPEARS_IN,
                    entity_id=eid,
                    section_number=sec_num,
                )

    total = sum(len(r["entities"]) for r in extractions)
    print(f"[writer] {total} entity appearances written.")


# ---------------------------------------------------------------------------
# Relationship edges
# ---------------------------------------------------------------------------

RELATIONSHIP_UPSERT = """
MATCH (a:Entity { id: $id_a })
MATCH (b:Entity { id: $id_b })
MERGE (a)-[r:RELATED_TO { type: $rel_type }]-(b)
ON CREATE SET
    r.weight              = 1.0,
    r.description         = $description,
    r.first_seen_section  = $section,
    r.last_seen_section   = $section,
    r.sections            = [$section]
ON MATCH SET
    r.weight              = r.weight + 1.0,
    r.last_seen_section   = CASE WHEN $section > r.last_seen_section
                                 THEN $section ELSE r.last_seen_section END,
    r.sections            = CASE WHEN NOT $section IN r.sections
                                 THEN r.sections + [$section] ELSE r.sections END,
    r.description         = CASE WHEN r.description IS NULL OR r.description = ''
                                 THEN $description ELSE r.description END
"""


def write_relationships(extractions: list[dict]):
    """Write RELATED_TO edges between entities."""
    driver = get_driver()

    with driver.session() as session:
        for result in extractions:
            sec_num = result["section_number"]
            for rel in result["relationships"]:
                from_name = rel.get("from", "").strip()
                to_name = rel.get("to", "").strip()
                rel_type = rel.get("type", "RELATED_TO").strip().upper().replace(" ", "_")
                description = rel.get("description", "")

                if not from_name or not to_name:
                    continue

                id_a = _entity_id(from_name)
                id_b = _entity_id(to_name)

                if id_a == id_b:
                    continue  # Skip self-loops

                session.run(
                    RELATIONSHIP_UPSERT,
                    id_a=id_a,
                    id_b=id_b,
                    rel_type=rel_type,
                    description=description,
                    section=sec_num,
                )

    total = sum(len(r["relationships"]) for r in extractions)
    print(f"[writer] {total} relationship edges written.")


# ---------------------------------------------------------------------------
# Full write pipeline
# ---------------------------------------------------------------------------

def write_all(sections: list[dict], extractions: list[dict]):
    create_constraints()
    write_story(sections)
    write_entities(extractions)
    write_relationships(extractions)
    print("[writer] DONE - Full graph written to Neo4j.")
