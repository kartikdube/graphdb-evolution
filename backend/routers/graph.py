from fastapi import APIRouter, HTTPException
from queries.graph import get_graph_at_section, get_diff_at_section
from queries.stats import get_stats

router = APIRouter()


def _validate_section(n: int):
    if n < 1 or n > 5:
        raise HTTPException(status_code=400, detail="Section must be between 1 and 5")


@router.get("/graph/{section_id}")
async def graph_state(section_id: int):
    """Full graph state (all nodes + edges) up to and including section N."""
    _validate_section(section_id)
    try:
        return get_graph_at_section(section_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/diff/{section_id}")
async def graph_diff(section_id: int):
    """Diff: new nodes, new edges, and strengthened edges introduced in section N."""
    _validate_section(section_id)
    try:
        return get_diff_at_section(section_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/{section_id}")
async def section_stats(section_id: int):
    """Aggregated stats for the sidebar (entity count, top connected, new entities, etc.)"""
    _validate_section(section_id)
    try:
        return get_stats(section_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sections")
async def list_sections():
    """Return metadata for all 5 sections."""
    from ingestion.reader import get_sections
    try:
        sections = get_sections()
        return [
            {
                "number": s["number"],
                "title": s["title"],
                "line_start": s["line_start"],
                "line_end": s["line_end"],
                "excerpt": s["excerpt"],
            }
            for s in sections
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
