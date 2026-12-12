"""Validated adapter from physical map sites to coarse strategic regions.

The strategic model has ten regions but no authored boundary polygons. The versioned JSON
crosswalk is therefore explicit hand-curated data, not a claim that strategic regions are
physical site ownership or adjacency. Its named anchors are deliberate correspondences; other
assignments are provisional and should remain visibly reviewable in consumers.
"""

from __future__ import annotations

import json
from pathlib import Path

from .data import REGIONS
from .geography import load_regions

CROSSWALK_PATH = Path(__file__).resolve().parents[1] / "research/geography/site_strategic_regions.json"
_CROSSWALK = json.loads(CROSSWALK_PATH.read_text())
CROSSWALK_SCHEMA_VERSION = _CROSSWALK.get("schema_version")
if CROSSWALK_SCHEMA_VERSION != 1:
    raise ValueError(f"unsupported site/strategic crosswalk schema: {CROSSWALK_SCHEMA_VERSION!r}")

STRATEGIC_REGION_ANCHORS = {
    row["id"]: row["anchor_site"] for row in _CROSSWALK["regions"]
}
_ASSIGNMENTS = _CROSSWALK["assignments"]
SITE_TO_STRATEGIC_REGION = {row["site"]: row["region"] for row in _ASSIGNMENTS}
SITE_REGION_BASIS = {row["site"]: row["basis"] for row in _ASSIGNMENTS}
PROVISIONAL_SITES = frozenset(
    site_name for site_name, basis in SITE_REGION_BASIS.items() if basis == "provisional"
)


def validate_site_region_adapter(sites: list[dict] | None = None) -> None:
    """Raise ValueError unless the hand-edited crosswalk covers the live source inventories."""
    physical_sites = sites if sites is not None else load_regions()[0]
    site_names = {site["name"] for site in physical_sites}
    strategic_ids = {region["id"] for region in REGIONS}
    assignment_names = [row["site"] for row in _ASSIGNMENTS]
    region_ids = [row["id"] for row in _CROSSWALK["regions"]]

    if len(assignment_names) != len(set(assignment_names)):
        raise ValueError("duplicate physical-site assignment")
    if len(region_ids) != len(set(region_ids)):
        raise ValueError("duplicate strategic-region entry")
    if any(row["basis"] not in {"anchor", "provisional"} for row in _ASSIGNMENTS):
        raise ValueError("site assignment basis must be 'anchor' or 'provisional'")

    missing = site_names - SITE_TO_STRATEGIC_REGION.keys()
    extra = SITE_TO_STRATEGIC_REGION.keys() - site_names
    invalid_regions = set(SITE_TO_STRATEGIC_REGION.values()) - strategic_ids
    if missing or extra or invalid_regions:
        raise ValueError(
            "invalid site-to-strategic-region crosswalk: "
            f"unassigned={sorted(missing)}, unknown_sites={sorted(extra)}, "
            f"unknown_regions={sorted(invalid_regions)}"
        )
    if set(STRATEGIC_REGION_ANCHORS) != strategic_ids:
        raise ValueError("every strategic region must have exactly one named anchor")

    anchors = set(STRATEGIC_REGION_ANCHORS.values())
    if len(anchors) != len(STRATEGIC_REGION_ANCHORS):
        raise ValueError("a physical site cannot anchor more than one strategic region")
    anchor_rows = {row["site"]: row for row in _ASSIGNMENTS if row["basis"] == "anchor"}
    if set(anchor_rows) != anchors:
        raise ValueError("the anchor list and anchor assignments must match exactly")
    for region_id, anchor in STRATEGIC_REGION_ANCHORS.items():
        if SITE_TO_STRATEGIC_REGION.get(anchor) != region_id or anchor_rows[anchor]["region"] != region_id:
            raise ValueError(f"invalid anchor {anchor!r} for strategic region {region_id!r}")


validate_site_region_adapter()
