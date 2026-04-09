"""
reader.py — Loads SH.txt and splits into exactly 5 sections.

Section boundaries are aligned to the story's natural chapter structure:
  - Story has 3 chapters (I, II, III) spread across ~1105 lines
  - We split into 5 narrative beats using line heuristics

Section map (1-indexed lines, inclusive):
  1: Lines 27-220   -- Watson visits Holmes; anonymous note; King arrives masked
  2: Lines 221-492  -- King reveals identity; Irene Adler backstory; the task
  3: Lines 493-660  -- Holmes in disguise; surveillance; wedding at St. Monica
  4: Lines 661-945  -- Smoke-rocket plan; fake injury; fire alarm; photo located
  5: Lines 946-1105 -- Morning confrontation; Briony Lodge empty; Irene's letter
"""
from __future__ import annotations

from typing import Optional, List
from pathlib import Path
from config import STORY_FILE

# Line boundaries for each section (1-indexed, inclusive)
SECTION_BOUNDARIES = [
    (1,  27, 220,  "Watson Visits Holmes"),
    (2, 221, 492,  "The King of Bohemia"),
    (3, 493, 660,  "Holmes in Disguise"),
    (4, 661, 945,  "The Smoke Rocket"),
    (5, 946, 1105, "The Letter"),
]


def load_story(path: Optional[str] = None) -> List[str]:
    """Load the story file and return lines as a list (1-indexed: lines[0] = line 1)."""
    story_path = Path(path or STORY_FILE).resolve()
    if not story_path.exists():
        raise FileNotFoundError(f"Story file not found: {story_path}")
    with open(story_path, "r", encoding="utf-8") as f:
        return f.readlines()


def split_sections(lines: List[str]) -> List[dict]:
    """
    Split story lines into 5 sections.

    Returns a list of dicts:
      {
        "number": int,
        "title": str,
        "text": str,
        "line_start": int,
        "line_end": int,
        "excerpt": str  (first 300 chars)
      }
    """
    sections = []
    for number, start, end, title in SECTION_BOUNDARIES:
        # lines list is 0-indexed; story lines are 1-indexed
        section_lines = lines[start - 1 : end]
        text = "".join(section_lines).strip()
        sections.append(
            {
                "number": number,
                "title": title,
                "text": text,
                "line_start": start,
                "line_end": end,
                "excerpt": text[:300].replace("\n", " ").strip(),
            }
        )
    return sections


def get_sections(path: Optional[str] = None) -> List[dict]:
    """Convenience function: load file and return split sections."""
    lines = load_story(path)
    return split_sections(lines)
