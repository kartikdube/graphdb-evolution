"""
queries/graph.py — Returns graph state at a given section.

Two queries:
  1. Full graph state up to section N (all nodes + edges where first_seen <= N)
  2. Diff: what is new in exactly section N
"""

from db import get_driver

# ---------------------------------------------------------------------------
# Full graph state up to section N
# ---------------------------------------------------------------------------

GRAPH_STATE_QUERY = """
MATCH (e:Entity)
WHERE e.first_seen_section <= $n

OPTIONAL MATCH (e)-[r:RELATED_TO]-(e2:Entity)
WHERE r.first_seen_section <= $n
  AND e2.first_seen_section <= $n
  AND id(e) < id(e2)

RETURN
  e.id               AS source_id,
  e.name             AS source_name,
  e.type             AS source_type,
  e.first_seen_section AS source_first_seen,
  e2.id              AS target_id,
  e2.name            AS target_name,
  e2.type            AS target_type,
  e2.first_seen_section AS target_first_seen,
  r.type             AS rel_type,
  r.weight           AS weight,
  r.first_seen_section AS rel_first_seen,
  r.description      AS description,
  r.sections         AS sections
"""

# ---------------------------------------------------------------------------
# Diff: new nodes + new edges + strengthened edges in section N
# ---------------------------------------------------------------------------

NEW_NODES_QUERY = """
MATCH (e:Entity)
WHERE e.first_seen_section = $n
RETURN e.id AS id, e.name AS name, e.type AS type
"""

NEW_EDGES_QUERY = """
MATCH (a:Entity)-[r:RELATED_TO]-(b:Entity)
WHERE r.first_seen_section = $n
  AND a.first_seen_section <= $n
  AND b.first_seen_section <= $n
  AND id(a) < id(b)
RETURN
  a.id AS source_id, a.name AS source_name,
  b.id AS target_id, b.name AS target_name,
  r.type AS rel_type, r.weight AS weight, r.description AS description
"""

STRENGTHENED_EDGES_QUERY = """
MATCH (a:Entity)-[r:RELATED_TO]-(b:Entity)
WHERE r.first_seen_section < $n
  AND $n IN r.sections
  AND id(a) < id(b)
RETURN
  a.id AS source_id, a.name AS source_name,
  b.id AS target_id, b.name AS target_name,
  r.type AS rel_type, r.weight AS weight, r.description AS description
"""


def get_graph_at_section(n: int) -> dict:
    """Return all nodes and edges visible at section N."""
    driver = get_driver()
    nodes = {}
    edges = []

    with driver.session() as session:
        result = session.run(GRAPH_STATE_QUERY, n=n)
        for record in result:
            # Source node
            sid = record["source_id"]
            if sid and sid not in nodes:
                nodes[sid] = {
                    "id": sid,
                    "name": record["source_name"],
                    "type": record["source_type"],
                    "first_seen_section": record["source_first_seen"],
                }
            # Target node (may be None if no edges)
            tid = record["target_id"]
            if tid and tid not in nodes:
                nodes[tid] = {
                    "id": tid,
                    "name": record["target_name"],
                    "type": record["target_type"],
                    "first_seen_section": record["target_first_seen"],
                }
            # Edge
            if tid:
                edges.append(
                    {
                        "source": sid,
                        "target": tid,
                        "rel_type": record["rel_type"],
                        "weight": record["weight"] or 1.0,
                        "first_seen_section": record["rel_first_seen"],
                        "description": record["description"] or "",
                        "sections": record["sections"] or [],
                    }
                )

    return {"nodes": list(nodes.values()), "edges": edges}


def get_diff_at_section(n: int) -> dict:
    """Return diff: new nodes, new edges, and strengthened edges at section N."""
    driver = get_driver()

    with driver.session() as session:
        new_nodes = [
            {"id": r["id"], "name": r["name"], "type": r["type"]}
            for r in session.run(NEW_NODES_QUERY, n=n)
        ]
        new_edges = [
            {
                "source": r["source_id"],
                "target": r["target_id"],
                "rel_type": r["rel_type"],
                "weight": r["weight"] or 1.0,
                "description": r["description"] or "",
            }
            for r in session.run(NEW_EDGES_QUERY, n=n)
        ]
        strengthened = [
            {
                "source": r["source_id"],
                "target": r["target_id"],
                "rel_type": r["rel_type"],
                "weight": r["weight"] or 1.0,
                "description": r["description"] or "",
            }
            for r in session.run(STRENGTHENED_EDGES_QUERY, n=n)
        ]

    return {
        "section": n,
        "new_nodes": new_nodes,
        "new_edges": new_edges,
        "strengthened_edges": strengthened,
    }
