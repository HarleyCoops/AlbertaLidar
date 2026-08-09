"""Build the evidence-led Old Bow Fort forensic atlas."""

import json
from pathlib import Path
from typing import Sequence

from pyproj import Geod


ALLOWED_EVIDENCE_STATUSES = {
    "primary-confirmed",
    "published-account",
    "owner-derived",
    "measured",
    "interpretive",
    "unresolved",
    "cataloged",
}
REQUIRED_SOURCE_IDS = {
    "1eh0onu0yUnxspN_xa92huE2vIUlDAxzt",
    "1oT3arypAxobzaZwtKRSE4hrxBKtfZbug",
    "1Y6aKGNQenc3dyipSp3j38WYuXuna0Bp3",
    "1fZYvLF9IFfuxifizir4Bi9AnhJ9q0lp7",
    "18iGngBPVqz0ph1jezJ9qj3DoF4cg4bj3fOeHDikOnZU",
}
REQUIRED_ARTIFACT_ROLES = {
    "hero",
    "coordinates",
    "archaeology",
    "chronology",
    "modern_control",
}
REQUIRED_ARCHIVAL_ROLES = {
    "palliser_coordinate",
    "hector_arrival",
    "hector_departure",
    "macleod_description",
}
GEOD = Geod(ellps="WGS84")


def dms_to_decimal(
    degrees: int, minutes: int, seconds: float, hemisphere: str
) -> float:
    """Convert a cardinal DMS coordinate to signed decimal degrees."""
    cardinal = hemisphere.upper()
    if cardinal not in {"N", "S", "E", "W"}:
        raise ValueError("hemisphere must be N, S, E, or W")
    if minutes < 0 or minutes >= 60 or seconds < 0 or seconds >= 60:
        raise ValueError("minutes and seconds must be within a degree")
    decimal = abs(float(degrees)) + minutes / 60.0 + seconds / 3600.0
    return -decimal if cardinal in {"S", "W"} else decimal


def geodesic_distance_m(a: Sequence[float], b: Sequence[float]) -> float:
    """Return WGS84 geodesic distance between ``[lat, lon]`` pairs."""
    if len(a) != 2 or len(b) != 2:
        raise ValueError("coordinates must be [latitude, longitude]")
    _, _, distance = GEOD.inv(float(a[1]), float(a[0]), float(b[1]), float(b[0]))
    return abs(float(distance))


def validate_evidence(evidence: dict) -> None:
    """Validate the public claim, canonical sources, and artifact contract."""
    required = {
        "verdict",
        "coordinates",
        "sources",
        "observations",
        "lidar",
        "modern_land_use",
        "archival_assets",
        "artifacts",
    }
    missing = required - evidence.keys()
    if missing:
        raise ValueError(f"evidence manifest is missing: {sorted(missing)}")
    if evidence["verdict"].get("status") != "leading candidate":
        raise ValueError("Old Bow Fort public status must be leading candidate")

    qualification = evidence["coordinates"]["nesbitt_reported"].get(
        "qualification", ""
    )
    if "owner's research notes" not in qualification:
        raise ValueError(
            "Nesbitt coordinate must be qualified as reported in the owner's research notes"
        )

    source_ids = set()
    for source in evidence["sources"]:
        if not source.get("id") or not source.get("title"):
            raise ValueError("every source requires an id and title")
        if source.get("status") not in ALLOWED_EVIDENCE_STATUSES:
            raise ValueError(f"invalid source status for {source['title']}")
        source_ids.add(source["id"])
    missing_sources = REQUIRED_SOURCE_IDS - source_ids
    if missing_sources:
        raise ValueError(f"canonical source IDs missing: {sorted(missing_sources)}")

    if set(evidence["artifacts"]) != REQUIRED_ARTIFACT_ROLES:
        raise ValueError("evidence manifest must define the five atlas artifacts")
    for role, artifact in evidence["artifacts"].items():
        if not artifact.get("path", "").startswith("docs/images/"):
            raise ValueError(f"artifact {role} must be stored under docs/images")

    if set(evidence["archival_assets"]) != REQUIRED_ARCHIVAL_ROLES:
        raise ValueError("evidence manifest must define four archival assets")
    for role, asset in evidence["archival_assets"].items():
        if asset.get("display_mode") not in {"crop", "transcription"}:
            raise ValueError(f"archival asset {role} has an invalid display mode")
        for field in ("source_id", "page", "inspection_status", "rights"):
            if not asset.get(field):
                raise ValueError(f"archival asset {role} is missing {field}")
        if asset["inspection_status"] != "page-confirmed":
            raise ValueError(f"archival asset {role} must be page-confirmed")
        if asset["display_mode"] == "crop" and not asset.get("path", "").startswith(
            "docs/images/sources/old_bow_fort/"
        ):
            raise ValueError(f"archival crop {role} must be stored with provenance")
        if asset["display_mode"] == "transcription" and len(
            asset.get("transcription", "")
        ) < 20:
            raise ValueError(f"archival transcription {role} is too short")


def load_evidence(path: Path) -> dict:
    """Load, validate, and recompute coordinate comparisons."""
    evidence = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_evidence(evidence)
    coordinates = evidence["coordinates"]
    f1 = coordinates["f1_candidate"]["wgs84"]
    coordinates["nesbitt_to_f1_m"] = geodesic_distance_m(
        coordinates["nesbitt_reported"]["wgs84"], f1
    )
    coordinates["palliser_final_to_f1_km"] = geodesic_distance_m(
        coordinates["palliser_final"]["wgs84"], f1
    ) / 1000.0
    coordinates["palliser_individual_to_f1_km"] = geodesic_distance_m(
        coordinates["palliser_individual"]["wgs84"], f1
    ) / 1000.0
    return evidence
