"""Journal list loader with ABS=5 filter."""
import json
from pathlib import Path
from typing import Dict, List, Tuple

from .config import RAW_DIR
from .logger import logger


def load_journal_list(
    path: Path = None,
    abs_rank: str = "5",
) -> Tuple[List[str], Dict[str, dict]]:
    """
    Load journal list and filter by ABS rank.

    Returns:
        (openalex_ids, journal_info_map)
    """
    default_path = RAW_DIR / "journal_list.sample.json"
    journal_file = path or default_path

    if not journal_file.exists():
        logger.warning(f"Journal list not found: {journal_file}")
        return [], {}

    with open(journal_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    source_ids: List[str] = []
    journal_info_map: Dict[str, dict] = {}
    seen = set()

    for item in data if isinstance(data, list) else []:
        if str(item.get("abs_rank", "")).strip() != str(abs_rank):
            continue
        openalex_id = item.get("openalex_id", "").strip()
        if not openalex_id or openalex_id in seen:
            continue
        seen.add(openalex_id)
        source_ids.append(openalex_id)
        journal_info_map[openalex_id] = {
            "abs_rank": item.get("abs_rank", ""),
            "cufe_rank": item.get("cufe_rank", ""),
            "uibe_rank": item.get("uibe_rank", ""),
            "topics": item.get("topics", ""),
            "title": item.get("title", ""),
        }

    logger.info(f"Loaded {len(source_ids)} journals (ABS={abs_rank})")
    return source_ids, journal_info_map
