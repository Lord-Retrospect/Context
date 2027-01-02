"""Verified, historical-only naval asset catalogue and map data adapter.

No real-time military tracking is supported. Positions must carry explicit
source provenance and be at least 24 hours old. Built-in examples are historical
identity/formation records only and intentionally have no map coordinates.
"""
from __future__ import annotations

import gzip
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from typing import Any

POSITION_MIN_AGE_HOURS = 24

CLASSIFICATIONS = [
    {"key": "aircraft-carriers", "label": "Aircraft Carriers",
     "items": [{"key": "aircraft-carrier", "label": "Aircraft Carriers", "icon": "aircraft-carrier"}]},
    {"key": "surface-combatants", "label": "Surface Combatants",
     "items": [{"key": "cruiser", "label": "Cruisers", "icon": "cruiser"},
               {"key": "destroyer", "label": "Destroyers", "icon": "destroyer"},
               {"key": "frigate", "label": "Frigates", "icon": "frigate"},
               {"key": "corvette", "label": "Corvettes", "icon": "corvette"}]},
    {"key": "amphibious-warfare", "label": "Amphibious Warfare",
     "items": [{"key": "amphibious-assault-ship", "label": "Amphibious Assault Ships", "icon": "amphibious-assault-ship"},
               {"key": "landing-helicopter-dock", "label": "Landing Helicopter Docks", "icon": "landing-helicopter-dock"},
               {"key": "landing-platform-dock", "label": "Landing Platform Docks", "icon": "landing-platform-dock"},
               {"key": "landing-ship", "label": "Landing Ships", "icon": "landing-ship"}]},
    {"key": "patrol-coastal-warfare", "label": "Patrol and Coastal Warfare",
     "items": [{"key": "offshore-patrol-vessel", "label": "Offshore Patrol Vessels", "icon": "offshore-patrol-vessel"},
               {"key": "patrol-boat", "label": "Patrol Boats", "icon": "patrol-boat"},
               {"key": "fast-attack-craft", "label": "Fast Attack Craft", "icon": "fast-attack-craft"},
               {"key": "missile-boat", "label": "Missile Boats", "icon": "missile-boat"},
               {"key": "coastal-defence-vessel", "label": "Coastal Defence Vessels", "icon": "coastal-defence-vessel"}]},
    {"key": "mine-warfare", "label": "Mine Warfare",
     "items": [{"key": "minehunter", "label": "Minehunters", "icon": "minehunter"},
               {"key": "minesweeper", "label": "Minesweepers", "icon": "minesweeper"},
               {"key": "minelayer", "label": "Minelayers", "icon": "minelayer"},
               {"key": "mcm-support-vessel", "label": "Mine Countermeasure Support Vessels", "icon": "mcm-support-vessel"}]},
    {"key": "naval-auxiliary-logistics", "label": "Naval Auxiliary and Logistics",
     "items": [{"key": "fleet-replenishment-ship", "label": "Fleet Replenishment Ships", "icon": "fleet-replenishment-ship"},
               {"key": "naval-oiler", "label": "Naval Oilers / Fuel Tankers", "icon": "naval-oiler"},
               {"key": "cargo-supply-ship", "label": "Naval Cargo / Supply Ships", "icon": "cargo-supply-ship"},
               {"key": "repair-vessel", "label": "Repair and Maintenance Vessels", "icon": "repair-vessel"},
               {"key": "salvage-vessel", "label": "Salvage Vessels", "icon": "salvage-vessel"},
               {"key": "naval-tug", "label": "Naval Tugs", "icon": "naval-tug"},
               {"key": "submarine-support-vessel", "label": "Submarine Support Vessels", "icon": "submarine-support-vessel"}]},
    {"key": "special-purpose-naval-vessels", "label": "Special-purpose Naval Vessels",
     "items": [{"key": "intelligence-vessel", "label": "Intelligence Vessels", "icon": "intelligence-vessel"},
               {"key": "sigint-vessel", "label": "Signals Intelligence Vessels", "icon": "sigint-vessel"},
               {"key": "hydrographic-survey-vessel", "label": "Hydrographic Survey Vessels", "icon": "hydrographic-survey-vessel"},
               {"key": "oceanographic-research-vessel", "label": "Oceanographic Research Vessels", "icon": "oceanographic-research-vessel"},
               {"key": "training-vessel", "label": "Training Vessels", "icon": "training-vessel"},
               {"key": "hospital-ship", "label": "Hospital Ships", "icon": "hospital-ship"},
               {"key": "icebreaker", "label": "Icebreakers", "icon": "icebreaker"}]},
    {"key": "submarines", "label": "Submarines",
     "items": [{"key": "nuclear-attack-submarine", "label": "Nuclear Attack Submarines", "icon": "nuclear-attack-submarine"},
               {"key": "ballistic-missile-submarine", "label": "Ballistic Missile Submarines", "icon": "ballistic-missile-submarine"},
               {"key": "guided-missile-submarine", "label": "Guided Missile Submarines", "icon": "guided-missile-submarine"},
               {"key": "diesel-electric-submarine", "label": "Diesel-electric Submarines", "icon": "diesel-electric-submarine"},
               {"key": "aip-submarine", "label": "Air-independent Propulsion Submarines", "icon": "aip-submarine"}]},
]
CLASS_BY_KEY = {item["key"]: group["key"] for group in CLASSIFICATIONS for item in group["items"]}
ICON_BY_KEY = {item["key"]: item["icon"] for group in CLASSIFICATIONS for item in group["items"]}

SOURCE_REGISTER = [
    {"id": "nvr", "name": "U.S. Naval Vessel Register", "url": "https://www.nvr.navy.mil/nvr/",
     "coverage": "United States Navy vessel identity, hull numbers, classifications, home ports and documented status.",
     "licence": "U.S. Government public record; verify record-specific restrictions and attribution.",
     "method": "Public individual records and visible official listings. No undocumented bulk endpoint is assumed.",
     "update_frequency": "As published by the U.S. Navy; no fixed automated refresh schedule verified.",
     "limitation": "United States only; not a global naval register."},
    {"id": "noaa-accessais", "name": "NOAA AccessAIS / MarineCadastre", "url": "https://coast.noaa.gov/accessais/",
     "coverage": "U.S. coastal waters, including Hawaii, Alaska, Puerto Rico and Guam; AccessAIS broadcast-point coverage for calendar years 2015–2026 as of 2027-01-02.",
     "licence": "CC0 1.0 Universal; NOAA AccessAIS states that its content is dedicated to the public domain.",
     "method": "Public static bulk files and metadata may be used for manual normalization; Context does not currently download or parse raw CSV/GeoParquet. Custom AccessAIS orders require a user email and are not invoked by Context; no API key dependency.",
     "update_frequency": "Source-controlled historical catalogue releases; not a live feed; no automatic refresh schedule assumed.",
     "limitation": "U.S. coverage only; point observations, not complete tracks; no live feed or satellite AIS. Alaska availability ends in March 2021. Some military/government vessels may not broadcast or may be absent."},
    {"id": "dvids-public-affairs", "name": "U.S. Navy / DVIDS public-affairs archive", "url": "https://www.dvidshub.net/",
     "coverage": "Dated official public-affairs reports and named formation associations.",
     "licence": "Record-specific U.S. Government public-affairs material; verify reuse terms for each record.",
     "method": "Public article records; no bulk export assumed.",
     "update_frequency": "As articles are published; historical archive, not a scheduled vessel feed.",
     "limitation": "Not a comprehensive vessel register; does not establish current service status or operational position."},
    {"id": "national-registers", "name": "Official national naval registers and publications", "url": None,
     "coverage": "Country-specific, dependent on public official publication.",
     "licence": "Must be verified individually before redistribution.",
     "method": "Public records and documented static downloads only.",
     "update_frequency": "Varies by country and register; no common schedule.",
     "limitation": "No universal structured global source."},
    {"id": "copernicus-sentinel-1", "name": "Copernicus Sentinel-1", "url": "https://dataspace.copernicus.eu/browser/",
     "coverage": "Potential historical imagery observations.",
     "licence": "Verify dataset and processing terms per product.",
     "method": "Future research only; no automated military vessel identification in this build.",
     "update_frequency": "Mission-dependent product releases; no Context ingestion in this build.",
     "limitation": "Not implemented as a vessel identification or tracking feed."},
]
EXCLUDED_SOURCES = ["AISHub", "Global Fishing Watch API", "AISstream", "paid maritime tracking providers", "commercial vessel databases"]

# Historical, source-linked demonstration records. No current status or position is asserted.
BUILTIN_VESSELS = [
    {"id": "usn-cvn-73", "name": "USS George Washington", "hull_number": "CVN-73",
     "country_code": "US", "operator": "United States Navy", "category_key": "aircraft-carriers",
     "vessel_type": "Aircraft Carrier", "icon_key": "aircraft-carrier", "vessel_class": None,
     "service_status": "Current service status not established by this historical record.",
     "commissioning_date": None, "home_port": None, "naval_base": None, "fleet_assignment": None, "operational_command": None,
     "last_verified_at": "2027-01-02", "confidence": "Official U.S. Navy public-affairs record; current status and position are not verified.", "conflicting_sources": [],
     "formation_memberships": ["usn-csg-9-2015"], "position": None,
     "sources": [{"name": "DVIDS / USS George Washington Public Affairs", "url": "https://www.dvidshub.net/news/printable/181972",
                  "verified_on": "2027-01-02", "supports": ["name", "hull_number", "aircraft-carrier type", "historical CSG 9 association"]}]},
    {"id": "usn-ddg-90", "name": "USS Chafee", "hull_number": "DDG-90",
     "country_code": "US", "operator": "United States Navy", "category_key": "surface-combatants",
     "vessel_type": "Destroyer", "icon_key": "destroyer", "vessel_class": "Arleigh Burke-class",
     "service_status": "Current service status not established by this historical record.",
     "commissioning_date": None, "home_port": None, "naval_base": None, "fleet_assignment": None, "operational_command": None,
     "last_verified_at": "2027-01-02", "confidence": "Official U.S. Navy public-affairs record; current status and position are not verified.", "conflicting_sources": [],
     "formation_memberships": ["usn-csg-9-2015"], "position": None,
     "sources": [{"name": "DVIDS / USS George Washington Public Affairs", "url": "https://www.dvidshub.net/news/printable/181972",
                  "verified_on": "2027-01-02", "supports": ["name", "hull_number", "Destroyer Squadron 23 association", "historical CSG 9 association"]},
                 {"name": "DVIDS / USS George Washington Public Affairs", "url": "https://www.dvidshub.net/news/177975/us-peruvian-forces-conduct-bilateral-exercise",
                  "verified_on": "2027-01-02", "supports": ["Arleigh Burke-class destroyer"]}]},
    {"id": "usn-ddg-74", "name": "USS McFaul", "hull_number": "DDG-74",
     "country_code": "US", "operator": "United States Navy", "category_key": "surface-combatants",
     "vessel_type": "Destroyer", "icon_key": "destroyer", "vessel_class": None,
     "service_status": "Current service status not established by this historical record.",
     "commissioning_date": None, "home_port": None, "naval_base": None, "fleet_assignment": None,
     "formation_memberships": ["usn-csg-9-2015"], "position": None,
     "sources": [{"name": "DVIDS / USS George Washington Public Affairs", "url": "https://www.dvidshub.net/news/181972/unittas-lant-kicks-southern-seas-2015",
                  "verified_on": "2027-01-02", "supports": ["name", "hull_number", "Destroyer Squadron 23 association", "historical CSG 9 association"]}]},
]
BUILTIN_FORMATIONS = [
    {"id": "usn-csg-9-2015", "name": "Carrier Strike Group Nine (CSG 9)",
     "formation_type": "Carrier Strike Group", "country_code": "US", "flagship_id": None,
     "flagship_status": "Not explicitly identified by the cited source; no flagship is inferred.",
     "member_roles": {"usn-cvn-73": "Aircraft carrier; flagship status not explicitly confirmed", "usn-ddg-90": "Destroyer Squadron 23 member", "usn-ddg-74": "Destroyer Squadron 23 member"},
     "members": ["usn-cvn-73", "usn-ddg-90", "usn-ddg-74"],
     "observed_on": "2015-11-14", "valid_to": None, "temporal_status": "Historical membership documented on the observation date; end date not established.",
     "sources": [{"name": "DVIDS / USS George Washington Public Affairs",
                  "url": "https://www.dvidshub.net/news/181972/unittas-lant-kicks-southern-seas-2015",
                  "verified_on": "2027-01-02",
                  "supports": ["USS George Washington (CVN 73)", "Carrier Strike Group NINE", "Destroyer Squadron 23 including USS Chafee (DDG 90) and USS McFaul (DDG 74)"]}]},
]


def _root(data_dir: Path) -> Path:
    return Path(data_dir) / "naval"


def _read(path: Path) -> dict[str, Any]:
    try:
        return json.loads(gzip.decompress(path.read_bytes()))
    except (OSError, ValueError, EOFError, TypeError):
        return {}


def _write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".part")
    temp.write_bytes(gzip.compress(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")))
    temp.replace(path)


def _parse_time(value: Any) -> datetime | None:
    try:
        text = str(value or "").strip().replace("Z", "+00:00")
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def _source_valid(source: dict[str, Any]) -> bool:
    url = str(source.get("url") or "")
    try:
        parsed = urlsplit(url)
    except Exception:
        return False
    return parsed.scheme == "https" and bool(parsed.hostname)


def _validate_vessel(record: dict[str, Any]) -> None:
    required = ("id", "name", "hull_number", "category_key", "icon_key")
    missing = [key for key in required if not str(record.get(key) or "").strip()]
    if missing:
        raise ValueError("Vessel record missing required fields: " + ", ".join(missing))
    if record["category_key"] not in CLASS_BY_KEY.values():
        raise ValueError("Unknown naval category: " + str(record["category_key"]))
    if record["icon_key"] not in ICON_BY_KEY.values():
        raise ValueError("Unknown supplied naval icon key: " + str(record["icon_key"]))
    country_code = str(record.get("country_code") or "").strip().upper()
    if country_code and (len(country_code) != 2 or not country_code.isalpha()):
        raise ValueError("Country code must be a two-letter ISO code when nationality is documented.")
    record["country_code"] = country_code or None
    mmsi = str(record.get("mmsi") or "").strip()
    if mmsi and (len(mmsi) != 9 or not mmsi.isdigit()):
        raise ValueError("MMSI must be a nine-digit identifier when supplied.")
    sources = record.get("sources")
    if not isinstance(sources, list) or not sources or not all(isinstance(item, dict) and _source_valid(item) for item in sources):
        raise ValueError("Every vessel requires at least one HTTPS provenance source.")
    memberships = record.get("formation_memberships", []) or []
    if not isinstance(memberships, list):
        raise ValueError("Formation memberships must be a list of documented formation identifiers.")
    position = record.get("position")
    if position is not None:
        if not isinstance(position, dict):
            raise ValueError("Position must be an object or null.")
        lat, lon = position.get("latitude"), position.get("longitude")
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Position coordinates are invalid.")
        observed = _parse_time(position.get("observed_at"))
        if not observed:
            raise ValueError("Position observation requires an offset-aware timestamp.")
        if observed > datetime.now(timezone.utc) - timedelta(hours=POSITION_MIN_AGE_HOURS):
            raise ValueError("Position rejected: naval observations must be at least 24 hours old.")
        if position.get("position_kind") not in {"historical", "delayed"}:
            raise ValueError("Only explicitly historical or delayed positions are accepted.")
        if not any(_source_valid(source) for source in position.get("sources", []) if isinstance(source, dict)):
            raise ValueError("Position requires its own source provenance.")


def _validate_formation(formation: dict[str, Any], vessel_ids: set[str]) -> None:
    for key in ("id", "name", "formation_type", "observed_on"):
        if not str(formation.get(key) or "").strip():
            raise ValueError("Formation missing required field: " + key)
    country_code = str(formation.get("country_code") or "").strip().upper()
    if country_code and (len(country_code) != 2 or not country_code.isalpha()):
        raise ValueError("Formation country code must be a two-letter ISO code when nationality is documented.")
    formation["country_code"] = country_code or None
    members = formation.get("members")
    if not isinstance(members, list) or not members or any(member not in vessel_ids for member in members):
        raise ValueError("Formation members must reference included, verified vessel records.")
    flagship = formation.get("flagship_id")
    if flagship and flagship not in members:
        raise ValueError("Formation flagship must be one of its documented members.")
    roles = formation.get("member_roles") or {}
    if not isinstance(roles, dict) or any(member not in members for member in roles):
        raise ValueError("Formation member roles must reference documented members only.")
    sources = formation.get("sources")
    if not isinstance(sources, list) or not sources or not all(isinstance(item, dict) and _source_valid(item) for item in sources):
        raise ValueError("Every formation requires HTTPS provenance.")


def load_catalogue(data_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    imported_vessels = _read(_root(data_dir) / "assets.json.gz")
    imported_formations = _read(_root(data_dir) / "formations.json.gz")
    vessels = {item["id"]: dict(item) for item in BUILTIN_VESSELS}
    vessels.update({key: value for key, value in imported_vessels.items() if isinstance(value, dict)})
    formations = {item["id"]: dict(item) for item in BUILTIN_FORMATIONS}
    formations.update({key: value for key, value in imported_formations.items() if isinstance(value, dict)})
    return list(vessels.values()), list(formations.values())


def import_bundle(data_dir: Path, payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Naval import must be a JSON object.")
    new_vessels = payload.get("vessels")
    new_formations = payload.get("formations", [])
    if not isinstance(new_vessels, list) or not new_vessels or not isinstance(new_formations, list):
        raise ValueError("Naval import requires a non-empty vessels array and an optional formations array.")
    existing_vessels = _read(_root(data_dir) / "assets.json.gz")
    existing_formations = _read(_root(data_dir) / "formations.json.gz")
    vessel_map = {**existing_vessels}
    formation_map = {**existing_formations}
    for item in new_vessels:
        if not isinstance(item, dict):
            raise ValueError("Each vessel record must be an object.")
        _validate_vessel(item)
        vessel_id = str(item["id"])
        existing = vessel_map.get(vessel_id) or next((value for value in BUILTIN_VESSELS if value["id"] == vessel_id), {})
        merged = {**existing, **item}
        for field in ("country_code", "mmsi", "vessel_class", "operator", "service_status", "commissioning_date",
                      "home_port", "naval_base", "fleet_assignment", "operational_command", "confidence", "last_verified_at"):
            if not item.get(field) and existing.get(field):
                merged[field] = existing[field]
        old_position, new_position = existing.get("position"), item.get("position")
        old_time = _parse_time(old_position.get("observed_at")) if isinstance(old_position, dict) else None
        new_time = _parse_time(new_position.get("observed_at")) if isinstance(new_position, dict) else None
        if old_position and (not new_position or (old_time and new_time and old_time > new_time)):
            merged["position"] = old_position
        merged["formation_memberships"] = list(dict.fromkeys(
            (existing.get("formation_memberships") or []) + (item.get("formation_memberships") or [])
        ))
        sources, seen_sources = [], set()
        for source in (existing.get("sources") or []) + (item.get("sources") or []):
            identity = (source.get("name"), source.get("url")) if isinstance(source, dict) else (None, None)
            if identity not in seen_sources:
                seen_sources.add(identity)
                sources.append(source)
        merged["sources"] = sources
        verified_dates = [str(value) for value in (existing.get("last_verified_at"), item.get("last_verified_at")) if value]
        if verified_dates:
            merged["last_verified_at"] = max(verified_dates)
        vessel_map[vessel_id] = merged
    combined_ids = {item["id"] for item in BUILTIN_VESSELS} | set(vessel_map)
    for item in new_formations:
        if not isinstance(item, dict):
            raise ValueError("Each formation record must be an object.")
        _validate_formation(item, combined_ids)
        formation_id = str(item["id"])
        existing = formation_map.get(formation_id, {})
        if existing and existing.get("observed_on") != item.get("observed_on"):
            raise ValueError("Historical formation observations must use distinct IDs for distinct dates; existing record retained.")
        if formation_id in {value["id"] for value in BUILTIN_FORMATIONS} and not existing:
            raise ValueError("Built-in formation identifiers are reserved; import a separately sourced historical observation.")
        merged = {**existing, **item}
        if not item.get("country_code") and existing.get("country_code"):
            merged["country_code"] = existing["country_code"]
        merged["member_roles"] = {**(existing.get("member_roles") or {}), **(item.get("member_roles") or {})}
        sources, seen_sources = [], set()
        for source in (existing.get("sources") or []) + (item.get("sources") or []):
            identity = (source.get("name"), source.get("url")) if isinstance(source, dict) else (None, None)
            if identity not in seen_sources:
                seen_sources.add(identity)
                sources.append(source)
        merged["sources"] = sources
        formation_map[formation_id] = merged
    all_formations = {item["id"]: item for item in BUILTIN_FORMATIONS}
    all_formations.update(formation_map)
    all_vessels = {item["id"]: item for item in BUILTIN_VESSELS}
    all_vessels.update(vessel_map)
    for item in all_vessels.values():
        for formation_id in item.get("formation_memberships", []) or []:
            formation = all_formations.get(formation_id)
            if formation is None:
                raise ValueError("Vessel references an unknown formation: " + str(formation_id))
            if item["id"] not in formation.get("members", []):
                raise ValueError("Vessel formation membership conflicts with the formation member list: " + str(formation_id))
    for formation in all_formations.values():
        for member_id in formation.get("members", []):
            member = all_vessels.get(member_id)
            if member is None or formation["id"] not in (member.get("formation_memberships") or []):
                raise ValueError("Formation member list conflicts with the vessel membership record: " + str(formation["id"]))
    _write(_root(data_dir) / "assets.json.gz", vessel_map)
    _write(_root(data_dir) / "formations.json.gz", formation_map)
    return status(data_dir)


def status(data_dir: Path) -> dict[str, Any]:
    vessels, formations = load_catalogue(data_dir)
    positions = [item for item in vessels if isinstance(item.get("position"), dict)]
    return {
        "status": "partial" if vessels else "unavailable",
        "record_count": len(vessels),
        "formation_count": len(formations),
        "position_count": len(positions),
        "countries": sorted({item.get("country_code") for item in vessels if item.get("country_code")}),
        "global_coverage": False,
        "coverage_note": "Historical identity/formation examples are available; no verified global naval position dataset is installed.",
        "position_policy": f"Only historical or delayed observations at least {POSITION_MIN_AGE_HOURS} hours old are accepted.",
        "classifications": CLASSIFICATIONS,
        "sources": SOURCE_REGISTER,
        "excluded_sources": EXCLUDED_SOURCES,
        "limitations": [
            "The built-in USS George Washington / CSG 9 records are historical examples dated 2015; no current service status or position is asserted.",
            "The U.S. Naval Vessel Register is an official public record source, but no documented global bulk export is assumed.",
            "NOAA AccessAIS provides historical U.S.-coverage AIS data, not a global naval tracking feed; some military vessels may not appear.",
            "No vessel position or formation membership is inferred from proximity.",
            "No real-time military operational tracking is supported.",
        ],
    }


def catalogue(data_dir: Path, query: str | None = None) -> dict[str, Any]:
    vessels, formations = load_catalogue(data_dir)
    q = str(query or "").strip().casefold()
    if q:
        vessels = [item for item in vessels if q in str(item.get("name", "")).casefold()
                   or q in str(item.get("hull_number", "")).casefold()]
    return {"status": status(data_dir), "vessels": vessels, "formations": formations}


def _position_is_safe(position: dict[str, Any]) -> bool:
    observed = _parse_time(position.get("observed_at"))
    return bool(observed and observed <= datetime.now(timezone.utc) - timedelta(hours=POSITION_MIN_AGE_HOURS)
                and position.get("position_kind") in {"historical", "delayed"})


def _formation_applies(formation: dict[str, Any], observed: datetime | None) -> bool:
    if observed is None:
        return False
    def boundary(value: Any, end_of_day: bool = False) -> datetime | None:
        text = str(value or "").strip()
        if len(text) == 10:
            try:
                result = datetime.fromisoformat(text).replace(tzinfo=timezone.utc)
                return result + timedelta(days=1) - timedelta(microseconds=1) if end_of_day else result
            except ValueError:
                return None
        return _parse_time(text)
    start = boundary(formation.get("valid_from"))
    end = boundary(formation.get("valid_to"), True)
    if start is not None and end is not None:
        return start <= observed <= end
    observed_on = boundary(formation.get("observed_on"))
    return bool(observed_on and observed.date() == observed_on.date())


def geojson(data_dir: Path, bbox: tuple[float, float, float, float] | None = None,
            enabled_types: set[str] | None = None) -> dict[str, Any]:
    vessels, formations = load_catalogue(data_dir)
    formation_map = {item["id"]: item for item in formations}
    features = []
    for item in vessels:
        position = item.get("position")
        if not isinstance(position, dict) or not _position_is_safe(position):
            continue
        category = item.get("category_key")
        if enabled_types and category not in enabled_types and item.get("icon_key") not in enabled_types:
            continue
        lon, lat = float(position["longitude"]), float(position["latitude"])
        if bbox and not (bbox[0] <= lon <= bbox[2] and bbox[1] <= lat <= bbox[3]):
            continue
        memberships = item.get("formation_memberships") or []
        observed = _parse_time(position.get("observed_at"))
        formation = next((formation_map.get(value) for value in memberships
                          if formation_map.get(value) and _formation_applies(formation_map[value], observed)), None)
        props = {
            "vessel_id": item["id"], "name": item["name"], "hull_number": item["hull_number"], "mmsi": item.get("mmsi"),
            "country_code": item["country_code"], "category_key": category,
            "icon_key": item["icon_key"], "vessel_type": item.get("vessel_type"), "vessel_class": item.get("vessel_class"),
            "operator": item.get("operator"), "service_status": item.get("service_status"),
            "home_port": item.get("home_port"), "naval_base": item.get("naval_base"),
            "fleet_assignment": item.get("fleet_assignment"), "operational_command": item.get("operational_command"),
            "commissioning_date": item.get("commissioning_date"),
            "last_verified_at": item.get("last_verified_at") or max((source.get("verified_on", "") for source in item.get("sources", [])), default=None),
            "confidence": item.get("confidence") or "Not assessed",
            "conflicting_sources": item.get("conflicting_sources") or [],
            "identification_source": (item.get("sources") or [{}])[0].get("name"),
            "formation_id": formation.get("id") if formation else None,
            "formation_name": formation.get("name") if formation else None,
            "formation_type": formation.get("formation_type") if formation else None,
            "formation_role": (formation.get("member_roles") or {}).get(item["id"]) if formation else None,
            "observed_at": observed.isoformat() if observed else None,
            "position_kind": position.get("position_kind"),
            "position_source": position.get("source_name") or (position.get("sources") or [{}])[0].get("name"),
            "position_source_url": (position.get("sources") or [{}])[0].get("url"),
            "data_age_seconds": int((datetime.now(timezone.utc) - observed).total_seconds()) if observed else None,
            "sources": item.get("sources") or [],
        }
        features.append({"type": "Feature", "id": item["id"],
                         "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": props})
    return {"type": "FeatureCollection", "features": features,
            "metadata": {"position_count": len(features), "position_policy": status(data_dir)["position_policy"]}}
