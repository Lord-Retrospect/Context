#!/usr/bin/env python3
"""Context 1.3.1 — local-first OSINT dashboard.

Only Python's standard library is required. The server binds to loopback only.
Public data sources are proxied with caching and explicit attribution metadata.
"""
from __future__ import annotations

import sys

import csv
import io
import json
import math
import mimetypes
mimetypes.add_type("text/javascript", ".mjs")
import os
import random
import re
import sqlite3
import threading
import time
import ssl
import socket
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from concurrent.futures import Future, ThreadPoolExecutor
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

import global_data
import bulk_acquisition
import global_master
import empire_data
import shutil
import empire_package
import naval_assets
import size_estimates
import spaceport_data
import energy_data
import geocoding

APP_DIR = Path(os.environ.get("CONTEXT_APP_DIR", Path(__file__).resolve().parent)).resolve()
ROOT = APP_DIR  # Static application root; retained for existing path-safety checks.
DATA_DIR = Path(os.environ.get("CONTEXT_DATA_DIR", APP_DIR / "data")).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
if getattr(sys, "frozen", False) and (sys.stdout is None or sys.stderr is None):
    _desktop_log = open(DATA_DIR / "context-server.log", "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = _desktop_log
    if sys.stderr is None:
        sys.stderr = _desktop_log
CELESTRAK_CACHE_DIR = DATA_DIR / "celestrak-cache"
CELESTRAK_CACHE_DIR.mkdir(exist_ok=True)
CELESTRAK_CACHE_TTL = 2 * 60 * 60 + 5 * 60
OWID_CO2_CACHE_PATH = DATA_DIR / "owid-co2-per-capita.csv"
OWID_CO2_CACHE_TTL = 24 * 60 * 60
OWID_CO2_DATA_URL = "https://ourworldindata.org/grapher/co2.csv?v=1&csvType=full&useColumnShortNames=false&gas=co2&accounting=territorial&fuel=all_fossil&count=per_capita&relative_to_world=total"
OWID_CO2_SOURCE_URL = "https://ourworldindata.org/grapher/co2"
OWID_CO2_LOCK = threading.Lock()
HOST = os.environ.get("CONTEXT_HOST", "127.0.0.1")
PORT = int(os.environ.get("CONTEXT_PORT", "8787"))
USER_AGENT = "ContextLocal/1.3.1 (personal research dashboard; local installation)"
CACHE: dict[str, dict[str, Any]] = {}
CACHE_LOCK = threading.RLock()
# Avoid repeatedly hitting an unavailable optional CelesTrak group during one server run.
CELESTRAK_FAILURE_COOLDOWN_SECONDS = 300
CELESTRAK_FAILURES: dict[str, tuple[float, str]] = {}
AIRCRAFT_PROVIDER_LOCK = threading.Lock()
AIRCRAFT_PROVIDER_ROLLING_24H_LIMIT = 400
DB_PATH = DATA_DIR / "context.sqlite3"
LOG_PATH = DATA_DIR / "context-server.log"
LOG_LOCK = threading.Lock()

INDICATORS = {
    "SP.POP.TOTL": ("Population", "people", "Demographics"),
    "NY.GDP.MKTP.CD": ("GDP, current US$", "US$", "Economy"),
    "NY.GDP.PCAP.CD": ("GDP per capita, current US$", "US$ per person", "Economy"),
    "NY.GDP.MKTP.KD.ZG": ("GDP growth", "% annual", "Economy"),
    "FP.CPI.TOTL.ZG": ("Inflation, consumer prices", "% annual", "Economy"),
    "SL.UEM.TOTL.ZS": ("Unemployment", "% of labour force", "Economy"),
    "SP.DYN.LE00.IN": ("Life expectancy at birth", "years", "Health"),
    "SH.DYN.MORT": ("Under-five mortality", "per 1,000 live births", "Health"),
    "SH.XPD.CHEX.GD.ZS": ("Current health expenditure", "% of GDP", "Health"),
    "EG.FEC.RNEW.ZS": ("Renewable energy consumption", "% of total final energy", "Energy"),
    "EG.ELC.ACCS.ZS": ("Access to electricity", "% of population", "Energy"),
    "EN.ATM.CO2E.PC": ("CO₂ emissions per capita", "metric tonnes per person", "Environment"),
    "AG.LND.FRST.ZS": ("Forest area", "% of land area", "Environment"),
    "ER.H2O.FWAG.ZS": ("Agricultural freshwater withdrawals", "% of total freshwater withdrawals", "Water"),
    "IT.NET.USER.ZS": ("Individuals using the Internet", "% of population", "Connectivity"),
    "SE.ADT.LITR.ZS": ("Adult literacy rate", "% ages 15+", "Education"),
    "SP.URB.TOTL.IN.ZS": ("Urban population", "% of total", "Demographics"),
    "SP.DYN.TFRT.IN": ("Fertility rate", "births per woman", "Demographics"),
    "NV.AGR.TOTL.ZS": ("Agriculture value added", "% of GDP", "Food & agriculture"),
    "NV.AGR.TOTL.CD": ("Agriculture value added", "current US$", "Food & agriculture"),
    "AG.PRD.FOOD.XD": ("Food production index", "2014–2016 = 100", "Food & agriculture"),
    "AG.LND.ARBL.ZS": ("Arable land", "% of land area", "Food & agriculture"),
    "AG.YLD.CREL.KG": ("Cereal yield", "kg per hectare", "Food & agriculture"),
    "AG.LND.AGRI.ZS": ("Agricultural land", "% of land area", "Food & agriculture"),
    "NE.EXP.GNFS.ZS": ("Exports of goods and services", "% of GDP", "Trade"),
    "NE.IMP.GNFS.ZS": ("Imports of goods and services", "% of GDP", "Trade"),
    "GC.DOD.TOTL.GD.ZS": ("Central government debt", "% of GDP", "Public finance"),
    "SH.STA.MMRT": ("Maternal mortality ratio", "per 100,000 live births", "Health"),
    "SH.MED.PHYS.ZS": ("Physicians", "per 1,000 people", "Health"),
    "EG.USE.COMM.KT.OE": ("Energy use (derived total)", "kt oil equivalent", "Energy"),
    "EG.USE.PCAP.KG.OE": ("Energy use per capita", "kg oil equivalent per person", "Energy"),
    "EG.ELC.RNEW.ZS": ("Renewable electricity output", "% of total", "Energy"),
}

SOURCES = [
    {"name": "OpenStreetMap", "category": "Basemap and infrastructure data", "access": "Public map data and Overpass queries; no key", "coverage": "Global mapped coverage; feature completeness varies by location", "url": "https://www.openstreetmap.org/copyright", "licence": "ODbL 1.0; attribution and share-alike obligations apply. Public Overpass instances are best-effort and subject to their usage policies."},
    {"name": "USGS Earthquake Hazards Program", "category": "Earthquakes", "access": "Public GeoJSON; no key", "coverage": "Global", "url": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php", "licence": "USGS public data; source attribution retained."},
    {"name": "NASA EONET", "category": "Natural events", "access": "Public API; no key", "coverage": "Global; supported EONET categories with Point and Polygon geometries", "url": "https://eonet.gsfc.nasa.gov/docs/v3", "licence": "NASA event metadata; source identifiers and original event links retained."},
    {"name": "WMO CAP warning directory / national issuers", "category": "Weather alerts", "access": "Public CAP feeds; no key for participating issuers", "coverage": "Participating national authorities; coverage varies by country", "url": "https://severeweather.wmo.int/sources.html", "licence": "National issuing-authority feeds; source, alert validity and geographic coverage retained."},
    {"name": "Uganda Department of Meteorology CAP", "category": "Weather alerts", "access": "Public unauthenticated CAP feed; no key", "coverage": "Uganda", "url": "https://wids.mwe.go.ug/api/v1/cap/all", "licence": "Official national warnings; original warning links and validity retained."},
    {"name": "GDACS", "category": "Global disaster alerts", "access": "Public RSS/API; no key", "coverage": "Global significant sudden-onset disasters", "url": "https://www.gdacs.org/xml/rss.xml", "licence": "Acknowledge Global Disaster Awareness and Coordination System; event alerts are not a substitute for national warnings."},
    {"name": "NOAA / National Weather Service", "category": "Weather alerts", "access": "Public API; no key", "coverage": "United States", "url": "https://www.weather.gov/documentation/services-web-api", "licence": "U.S. government public information; user agent supplied."},
    {"name": "Open-Meteo", "category": "Weather forecasts", "access": "Free public API; no key", "coverage": "Global", "url": "https://open-meteo.com/", "licence": "CC BY 4.0; non-commercial free tier; attribution displayed."},
    {"name": "World Bank Indicators API", "category": "Statistics", "access": "Public API; no key", "coverage": "Global", "url": "https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api", "licence": "CC BY 4.0 with World Bank-specific dispute provisions; attribution displayed."},
    {"name": "Our World in Data / Global Carbon Project", "category": "Statistics", "access": "Public CSV; no key", "coverage": "Global annual territorial fossil-fuel and industrial CO2 per capita", "url": "https://ourworldindata.org/grapher/co2", "licence": "CC BY 4.0 for the Global Carbon Budget data; cite the Global Carbon Project and Our World in Data, and retain original-source attribution."},
    {"name": "IEA Energy Statistics Data Browser", "category": "Statistics", "access": "Public data browser; no key for the referenced series", "coverage": "Global and country energy-use statistics", "url": "https://www.iea.org/data-and-statistics/data-tools/energy-statistics-data-browser", "licence": "CC BY 4.0; retain IEA attribution. Total energy use in Context is derived from per-capita energy use and same-year population."},
    {"name": "IEA Africa Electricity Grids Explorer", "category": "Candidate electricity-grid infrastructure source (not integrated)", "access": "Public GIS explorer; underlying downloadable data and reuse terms not verified for Context 1.2.3", "coverage": "African electricity-grid mapping; asset scope and completeness vary", "url": "https://www.iea.org/data-and-statistics/data-tools/africa-electricity-grids-explorer", "licence": "Not integrated until the underlying dataset licence, attribution and redistribution terms are verified."},
    {"name": "GDELT Project", "category": "News research", "access": "Public API; no key", "coverage": "International news coverage", "url": "https://www.gdeltproject.org/", "licence": "Free access; attribution and original publisher links retained. Article text is not republished."},
    {"name": "UCDP Candidate Events Dataset", "category": "Conflict events", "access": "Public CSV download; no key", "coverage": "Global; monthly candidate events", "url": "https://ucdp.uu.se/downloads/index.html", "licence": "CC BY 4.0; cite Davies, Pettersson & Öberg (2026), Journal of Peace Research, DOI 10.1093/jopres/xjag046. Candidate status is labelled."},
    {"name": "CelesTrak", "category": "Orbital elements", "access": "Public GP/OMM data; no key", "coverage": "Space stations and 100-or-so brightest satellites", "url": "https://celestrak.org/NORAD/elements/", "licence": "Public orbital element data; source credit and responsible request rates."},
    {"name": "satellite.js", "category": "Orbital propagation", "access": "Open-source JavaScript library; no key", "coverage": "SGP4/SDP4 propagation for available orbital elements", "url": "https://github.com/shashwatak/satellite-js", "licence": "MIT License."},
    {"name": "ADS-B.lol", "category": "Aircraft positions", "access": "Public API; no key", "coverage": "Volunteer receiver coverage; map bounds are tiled into provider requests of up to 250 NM; 500 requests/day/IP public limit", "url": "https://www.adsb.lol/docs/open-data/api", "licence": "ODbL 1.0; attribution displayed; client/server safety budgets and provider cooldown are applied."},
    {"name": "OurAirports", "category": "Airport and airfield points", "access": "Daily downloadable CSV; no key or registration", "coverage": "Worldwide community-maintained airport records; completeness and accuracy are not guaranteed", "url": "https://ourairports.com/data/", "licence": "Public domain; supplemental airport points merged with OpenStreetMap."},
    {"name": "FAA Aircraft Type Designators (JO 7360.1J)", "category": "Aircraft type-code reference", "access": "Public FAA reference document; no API or key", "coverage": "Type designator cross-check; not an aircraft registry or live tracking source", "url": "https://www.faa.gov/documentLibrary/media/Order/2024-04-29_FAA_Order_JO_7360.1J_Aircraft_Type_Designators--post.pdf", "licence": "Public government reference; used to cross-check F-5 and KC-135 type designators."},
    {"name": "RDAP.org / ICANN RDAP", "category": "Domain research", "access": "Public lookup; no key", "coverage": "Supported domain registries", "url": "https://rdap.org/", "licence": "Public registration data; source and registrar references retained."},
    {"name": "Coinbase Exchange", "category": "Cryptocurrency markets", "access": "Public REST and WebSocket market-data feeds; no key", "coverage": "Supported USD crypto pairs", "url": "https://docs.cdp.coinbase.com/exchange/docs/websocket-overview", "licence": "Exchange public market data; rate limits and exchange terms apply."},
    {"name": "Kraken", "category": "Cryptocurrency markets", "access": "Public WebSocket ticker feed; no key", "coverage": "Supported crypto pairs", "url": "https://docs.kraken.com/api/docs/websocket-v2/ticker", "licence": "Exchange public market data; rate limits and exchange terms apply."},
    {"name": "Bitfinex", "category": "Cryptocurrency markets", "access": "Public WebSocket ticker feed; no key", "coverage": "Supported crypto pairs", "url": "https://docs.bitfinex.com/docs/ws-public", "licence": "Exchange public market data; rate limits and exchange terms apply."},
    {"name": "Frankfurter", "category": "Foreign exchange", "access": "Public API; no key", "coverage": "Central-bank reference rates including UGX", "url": "https://api.frankfurter.dev/v2/rates?base=USD", "licence": "Public reference-rate API; no key; rate dates retained per currency pair."},
    {"name": "Frankfurter v2 Precious Metals", "category": "Daily precious-metal reference prices", "access": "Public API; no key", "coverage": "Gold, silver, platinum and palladium where published", "url": "https://www.frankfurter.dev/", "licence": "Retain provider attribution; rates are reference prices with their actual observation dates."},
    {"name": "EIA Bulk Data", "category": "Daily energy commodity prices", "access": "Public bulk ZIP downloads; no key", "coverage": "Daily EIA energy price series where published", "url": "https://www.eia.gov/opendata/bulkfiles.php", "licence": "EIA public-domain data; series with third-party copyright restrictions are excluded."},
    {"name": "OpenFreeMap", "category": "Vector basemaps", "access": "Public styles; no key", "coverage": "Global", "url": "https://openfreemap.org/", "licence": "Open map tiles; underlying OSM/OpenMapTiles attribution displayed."},
    {"name": "NASA GIBS", "category": "Satellite imagery", "access": "Public WMTS; no key", "coverage": "Global imagery products", "url": "https://nasa-gibs.github.io/gibs-api-docs/", "licence": "NASA ESDIS acknowledgement retained; product-specific temporal and resolution limits; Context uses a 24-hour local revalidation window."},
    {"name": "Terrain Tiles (Mapzen / AWS Open Data)", "category": "Terrain elevation", "access": "Public S3 tiles; no key", "coverage": "Global bare-earth terrain tiles", "url": "https://registry.opendata.aws/terrain-tiles/", "licence": "Mapzen dataset credits and underlying-source attribution required; Context uses a 30-day local revalidation window; see Tilezen attribution guidance."},
    {"name": "GEBCO 2026 WMS", "category": "Bathymetry and elevation", "access": "Public WMS; no key", "coverage": "Global ocean depth and land elevation visualisation", "url": "https://www.gebco.net/data-products/gebco-web-services/web-map-service", "licence": "GEBCO_2026 Grid is public domain; acknowledge GEBCO Bathymetric Compilation Group 2026 (2026), DOI 10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa. Context uses a 30-day local revalidation window. Not for navigation or safety at sea."},
    {"name": "OpenStreetMap / Geofabrik regional extracts", "category": "Bulk offline infrastructure source", "access": "Free public PBF regional extracts; no key; resumable downloads are user-initiated", "coverage": "Regional extracts; mapping completeness varies; top-level extracts may be large", "url": "https://download.geofabrik.de/", "licence": "ODbL 1.0; attribution and share-alike obligations apply."},
    {"name": "Global Energy Monitor", "category": "Candidate energy infrastructure source (not integrated)", "access": "Free public downloads; no data imported into Context 1.2.3", "coverage": "Global tracker coverage; inclusion thresholds and dataset-specific limitations apply", "url": "https://globalenergymonitor.org/download-data", "licence": "Dataset-specific terms must be verified for each tracker and underlying source before integration or redistribution."},


]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _ssl_contexts():
    """Use verified TLS with OS roots and the bundled Mozilla CA store as fallback."""
    contexts = [ssl.create_default_context()]
    bundle = Path(__file__).resolve().parent / "cacert.pem"
    try:
        if bundle.exists():
            contexts.append(ssl.create_default_context(cafile=str(bundle)))
    except Exception:
        pass
    try:
        import certifi  # type: ignore
        contexts.append(ssl.create_default_context(cafile=certifi.where()))
    except Exception:
        pass
    # Deduplicate contexts by their verification store configuration is not exposed;
    # repeated attempts are harmless, and certificate verification remains enabled.
    return contexts


def fetch_bytes(url: str, timeout: int = 25, accept: str = "application/json, text/csv;q=0.9, */*;q=0.8", max_bytes: int = 80_000_000, data: bytes | None = None, content_type: str | None = None) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    if content_type:
        headers["Content-Type"] = content_type
    last_error = None
    for context in _ssl_contexts():
        req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=context) as response:
                raw = response.read(max_bytes + 1)
                if len(raw) > max_bytes:
                    raise ValueError("The upstream response exceeded the configured size limit.")
                return raw
        except urllib.error.HTTPError as exc:
            snippet = ""
            try:
                snippet = exc.read(700).decode("utf-8", errors="replace").strip()
            except Exception:
                pass
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            retry_note = f"; Retry-After: {retry_after}" if retry_after else ""
            raise RuntimeError(f"HTTP {exc.code} from {urllib.parse.urlparse(url).netloc}{retry_note}: {snippet[:320] or exc.reason}") from exc
        except urllib.error.URLError as exc:
            last_error = exc
            reason = getattr(exc, "reason", exc)
            # Try the next verified root bundle only for a TLS trust failure.
            if "CERTIFICATE_VERIFY_FAILED" not in str(reason):
                raise RuntimeError(f"Connection error contacting {urllib.parse.urlparse(url).netloc}: {reason}") from exc
        except TimeoutError as exc:
            raise RuntimeError(f"Connection timed out contacting {urllib.parse.urlparse(url).netloc}.") from exc
    reason = getattr(last_error, "reason", last_error)
    raise RuntimeError(f"TLS certificate validation failed contacting {urllib.parse.urlparse(url).netloc}. Certificate checks remain enabled. Verify the computer date/time and the endpoint certificate chain; update the trusted CA bundle only if the trust chain is outdated. An expired server certificate cannot be made valid by disabling verification. Detail: {reason}") from last_error


def fetch_json(url: str, timeout: int = 25) -> Any:
    raw = fetch_bytes(url, timeout=timeout, accept="application/json, application/geo+json;q=0.9, */*;q=0.8")
    try:
        data = json.loads(raw.decode("utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        sample = raw[:240].decode("utf-8", errors="replace").strip().replace("\n", " ")
        raise RuntimeError(f"Non-JSON response from {urllib.parse.urlparse(url).netloc}: {sample}") from exc
    return data


def cached(key: str, ttl: int, loader: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    now = time.time()
    with CACHE_LOCK:
        old = CACHE.get(key)
        if old and now - old["stored_at"] < ttl:
            out = dict(old["payload"])
            out.update(cache="fresh", cache_age_seconds=int(now - old["stored_at"]))
            return out
    try:
        payload = loader()
        if payload.get("status") in {"unavailable", "error", "partial"}:
            with CACHE_LOCK:
                old = CACHE.get(key)
            if old:
                out = dict(old["payload"])
                out.update(cache="stale", cache_age_seconds=int(now - old["stored_at"]),
                           warning=payload.get("error") or "Refresh failed; showing last successful cached data.",
                           retry_after_seconds=payload.get("retry_after_seconds"),
                           provider_errors=payload.get("provider_errors"))
                return out
            return payload
        with CACHE_LOCK:
            CACHE[key] = {"stored_at": now, "payload": payload}
        out = dict(payload)
        out.update(cache="updated", cache_age_seconds=0)
        return out
    except Exception as exc:
        with CACHE_LOCK:
            old = CACHE.get(key)
        if old:
            out = dict(old["payload"])
            out.update(cache="stale", cache_age_seconds=int(now - old["stored_at"]), warning=f"Refresh failed; showing cached data ({type(exc).__name__}).")
            return out
        return {"status": "unavailable", "source": key, "retrieved_at": utc_now(), "count": 0, "items": [], "error": str(exc), "error_type": type(exc).__name__}


def load_earthquakes() -> dict[str, Any]:
    data = fetch_json("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson")
    items = []
    for f in data.get("features", []):
        p = f.get("properties") or {}
        c = (f.get("geometry") or {}).get("coordinates") or []
        if len(c) < 2:
            continue
        items.append({"id": f.get("id"), "title": p.get("title") or "Earthquake", "place": p.get("place"), "magnitude": p.get("mag"), "time": datetime.fromtimestamp((p.get("time") or 0) / 1000, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z") if p.get("time") else None, "url": p.get("url"), "lat": c[1], "lon": c[0], "depth_km": c[2] if len(c) > 2 else None, "source": "USGS", "kind": "earthquake"})
    items.sort(key=lambda x: x.get("time") or "", reverse=True)
    return {"status": "live", "source": "USGS Earthquake Hazards Program", "source_url": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php", "retrieved_at": utc_now(), "count": len(items), "items": items, "coverage": "Global all-day GeoJSON feed."}


def walk_coords(value: Any):
    if isinstance(value, list):
        if len(value) >= 2 and isinstance(value[0], (int, float)) and isinstance(value[1], (int, float)):
            yield value[0], value[1]
        else:
            for v in value:
                yield from walk_coords(v)


def _event_ring_points(ring: Any) -> list[tuple[float, float]]:
    """Validate and unwrap a GeoJSON ring so dateline-crossing polygons stay local."""
    if not isinstance(ring, list):
        return []
    points: list[tuple[float, float]] = []
    raw_first: tuple[float, float] | None = None
    for index, pair in enumerate(ring):
        if not isinstance(pair, (list, tuple)) or len(pair) < 2:
            continue
        try:
            lon, lat = float(pair[0]), float(pair[1])
        except (TypeError, ValueError):
            continue
        if not math.isfinite(lon) or not math.isfinite(lat) or not (-180 <= lon <= 180 and -90 <= lat <= 90):
            continue
        if raw_first is None:
            raw_first = (lon, lat)
        elif index == len(ring) - 1 and abs(lon - raw_first[0]) < 1e-9 and abs(lat - raw_first[1]) < 1e-9:
            points.append(points[0])
            break
        if points:
            while lon - points[-1][0] > 180:
                lon -= 360
            while lon - points[-1][0] < -180:
                lon += 360
        points.append((lon, lat))
    if len(points) >= 3 and points[-1] != points[0]:
        points.append(points[0])
    return points if len(points) >= 4 else []


def _event_ring_area_centroid(ring: list[tuple[float, float]]) -> tuple[float, tuple[float, float] | None]:
    if len(ring) < 4:
        return 0.0, None
    twice_area = cx_sum = cy_sum = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        cross = x1 * y2 - x2 * y1
        twice_area += cross
        cx_sum += (x1 + x2) * cross
        cy_sum += (y1 + y2) * cross
    if abs(twice_area) < 1e-12:
        return 0.0, None
    return abs(twice_area) / 2.0, (cx_sum / (3.0 * twice_area), cy_sum / (3.0 * twice_area))


def _event_point_in_ring(point: tuple[float, float], ring: list[tuple[float, float]]) -> bool:
    x, y = point
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y):
            crossing = (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-15) + x1
            if x < crossing:
                inside = not inside
    return inside


def _event_polygon_contains(point: tuple[float, float], rings: list[list[tuple[float, float]]]) -> bool:
    if not rings or not _event_point_in_ring(point, rings[0]):
        return False
    outer_centre = sum(x for x, _ in rings[0]) / len(rings[0])
    for hole in rings[1:]:
        if not hole:
            continue
        hole_centre = sum(x for x, _ in hole) / len(hole)
        shift = round((outer_centre - hole_centre) / 360.0) * 360.0
        aligned_hole = [(x + shift, y) for x, y in hole]
        if _event_point_in_ring(point, aligned_hole):
            return False
    return True


def _event_polygon_representative(polygon: Any) -> tuple[float, tuple[float, float] | None]:
    if not isinstance(polygon, list) or not polygon:
        return 0.0, None
    rings = [_event_ring_points(ring) for ring in polygon]
    rings = [ring for ring in rings if ring]
    if not rings:
        return 0.0, None
    outer_centre = sum(x for x, _ in rings[0]) / len(rings[0])
    aligned_rings = [rings[0]]
    for hole in rings[1:]:
        hole_centre = sum(x for x, _ in hole) / len(hole)
        shift = round((outer_centre - hole_centre) / 360.0) * 360.0
        aligned_rings.append([(x + shift, y) for x, y in hole])
    rings = aligned_rings
    outer_area, outer_centroid = _event_ring_area_centroid(rings[0])
    if outer_area <= 0 or outer_centroid is None:
        return 0.0, None
    net_area = outer_area
    weighted_x, weighted_y = outer_area * outer_centroid[0], outer_area * outer_centroid[1]
    for hole in rings[1:]:
        area, centroid = _event_ring_area_centroid(hole)
        if area and centroid:
            net_area -= area
            weighted_x -= area * centroid[0]
            weighted_y -= area * centroid[1]
    area = max(0.0, net_area)
    centroid = (weighted_x / net_area, weighted_y / net_area) if net_area > 1e-12 else outer_centroid
    if _event_polygon_contains(centroid, rings):
        return area, centroid

    # A concave polygon's area centroid can lie outside it. Find an interior
    # point using horizontal scanlines between vertex latitudes instead.
    latitudes = sorted({lat for ring in rings for _, lat in ring})
    best_point = None
    best_width = -1.0
    for low, high in zip(latitudes, latitudes[1:]):
        y = (low + high) / 2.0
        intersections: list[float] = []
        for ring in rings:
            for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    intersections.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        intersections.sort()
        for left, right in zip(intersections[::2], intersections[1::2]):
            width = right - left
            candidate = ((left + right) / 2.0, y)
            if width > best_width and _event_polygon_contains(candidate, rings):
                best_width, best_point = width, candidate
    if best_point is not None:
        return area, best_point
    # Degenerate but valid rings: use an edge midpoint only if it remains inside.
    for x1, y1 in rings[0][:-1]:
        candidate = (x1, y1)
        if _event_polygon_contains(candidate, rings):
            return area, candidate
    return area, None


def _event_line_midpoint(line: Any) -> tuple[float, float] | None:
    if not isinstance(line, list) or len(line) < 2:
        return None
    points: list[tuple[float, float]] = []
    for pair in line:
        if not isinstance(pair, (list, tuple)) or len(pair) < 2:
            continue
        try:
            lon, lat = float(pair[0]), float(pair[1])
        except (TypeError, ValueError):
            continue
        if not math.isfinite(lon) or not math.isfinite(lat) or not (-180 <= lon <= 180 and -90 <= lat <= 90):
            continue
        if points:
            while lon - points[-1][0] > 180:
                lon -= 360
            while lon - points[-1][0] < -180:
                lon += 360
        points.append((lon, lat))
    if len(points) < 2:
        return None
    lengths = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:])]
    total = sum(lengths)
    if total <= 0:
        return points[0]
    target = total / 2.0
    for (a, b), length in zip(zip(points, points[1:]), lengths):
        if target <= length:
            ratio = target / length if length else 0.0
            return (a[0] + (b[0] - a[0]) * ratio, a[1] + (b[1] - a[1]) * ratio)
        target -= length
    return points[-1]


def representative_event_position(geometry_type: str, coordinates: Any) -> tuple[float, float, str] | None:
    """Return a representative point that belongs to the source geometry; never average polygon vertices."""
    kind = str(geometry_type or "").lower()
    point = None
    method = kind.lower()
    if kind == "point":
        point = coordinates
    elif kind == "multipoint":
        point = next((value for value in coordinates or [] if isinstance(value, (list, tuple)) and len(value) >= 2), None)
        method = "multipoint-first-observation"
    elif kind == "polygon":
        _, point = _event_polygon_representative(coordinates)
        method = "polygon-interior-point"
    elif kind == "multipolygon":
        candidates = [_event_polygon_representative(polygon) for polygon in coordinates or []]
        candidates = [item for item in candidates if item[0] > 0 and item[1] is not None]
        if candidates:
            _, point = max(candidates, key=lambda item: item[0])
        method = "multipolygon-largest-component"
    elif kind == "linestring":
        point = _event_line_midpoint(coordinates)
        method = "linestring-midpoint"
    elif kind == "multilinestring":
        lines = [line for line in coordinates or [] if isinstance(line, list)]
        if lines:
            point = max(lines, key=lambda line: sum(math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1])) for a, b in zip(line, line[1:]) if len(a) >= 2 and len(b) >= 2))
            point = _event_line_midpoint(point)
        method = "multilinestring-longest-component-midpoint"
    if not isinstance(point, (list, tuple)) or len(point) < 2:
        return None
    try:
        lon, lat = float(point[0]), float(point[1])
    except (TypeError, ValueError):
        return None
    if not math.isfinite(lon) or not math.isfinite(lat) or not (-180 <= lon <= 180 and -90 <= lat <= 90):
        return None
    if kind in {"point", "multipoint"}:
        return (lon, lat, method)
    return ((lon + 180.0) % 360.0 - 180.0, lat, method)


def load_natural_events() -> dict[str, Any]:
    data = fetch_json("https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=500")
    items = []
    point_count = polygon_count = 0
    for event in data.get("events", []):
        geometries = event.get("geometry") or []
        if not geometries:
            continue
        # Preserve the full latest geometry; the point is only a convenient marker.
        geometry = geometries[-1]
        geom_type = str(geometry.get("type") or "")
        coords = geometry.get("coordinates")
        pts = list(walk_coords(coords))
        if not pts:
            continue
        representative = representative_event_position(geom_type, coords)
        cats = [c.get("title") for c in event.get("categories", []) if c.get("title")]
        src = [s.get("id") for s in event.get("sources", []) if s.get("id")]
        if geom_type.lower() in {"polygon", "multipolygon"}:
            polygon_count += 1
        else:
            point_count += 1
        item = {"id": event.get("id"), "title": event.get("title") or "Natural event", "category": ", ".join(cats) or "Natural event", "time": geometry.get("date"), "url": event.get("link"), "source_ids": src, "source": "NASA EONET", "kind": "natural-event", "geometry": {"type": geom_type, "coordinates": coords} if geom_type and coords is not None else None}
        if representative is not None:
            item["lon"], item["lat"], item["position_method"] = representative
        items.append(item)
    items.sort(key=lambda x: x.get("time") or "", reverse=True)
    return {"status": "live", "source": "NASA EONET", "source_url": "https://eonet.gsfc.nasa.gov/", "retrieved_at": utc_now(), "count": len(items), "point_count": point_count, "polygon_count": polygon_count, "items": items, "coverage": "Open EONET events across supported categories. Original Point and Polygon geometries are retained; event extents may be approximate."}


NATURAL_EVENTS_CACHE_TTL = 15 * 60


def load_natural_events_cached(data_dir: Path | None = None, loader: Callable[[], dict[str, Any]] | None = None, now: float | None = None) -> dict[str, Any]:
    """Persist successful EONET data and serve clearly marked stale records if TLS/provider refresh fails."""
    directory = Path(data_dir or DATA_DIR).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    cache_path = directory / "natural-events-cache.json"
    current = time.time() if now is None else float(now)
    cached_payload = None
    cached_at = 0.0
    if cache_path.is_file():
        try:
            record = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(record, dict) and isinstance(record.get("payload"), dict):
                cached_payload = record["payload"]
                cached_at = float(record.get("saved_at") or 0)
        except (OSError, ValueError, TypeError):
            cached_payload = None
    age = max(0, int(current - cached_at)) if cached_at else None
    if cached_payload is not None and age is not None and age < NATURAL_EVENTS_CACHE_TTL:
        return {**cached_payload, "cache": "fresh", "cache_age_seconds": age}
    try:
        fresh = (loader or load_natural_events)()
        if not isinstance(fresh, dict) or fresh.get("status") != "live" or not isinstance(fresh.get("items"), list):
            raise RuntimeError("NASA EONET returned an invalid or unavailable event payload.")
        try:
            temporary = cache_path.with_suffix(".tmp")
            temporary.write_text(json.dumps({"saved_at": current, "payload": fresh}, ensure_ascii=False), encoding="utf-8")
            temporary.replace(cache_path)
        except OSError as cache_error:
            fresh = {**fresh, "cache_warning": f"Live EONET data loaded but could not be persisted: {cache_error}"}
        return {**fresh, "cache": "updated", "cache_age_seconds": 0}
    except Exception as exc:
        if cached_payload is not None:
            return {
                **cached_payload,
                "status": "stale",
                "cache": "stale",
                "cache_age_seconds": age,
                "warning": "NASA EONET refresh failed; serving the last successfully saved event records. TLS certificate verification was not disabled. " + str(exc),
                "provider_errors": [str(exc)],
            }
        return {
            "status": "unavailable",
            "source": "NASA EONET",
            "retrieved_at": utc_now(),
            "count": 0,
            "items": [],
            "error": str(exc),
            "provider_errors": [str(exc)],
            "cache": "empty",
        }


def _local_name(tag: str) -> str:
    return str(tag).rsplit("}", 1)[-1].split(":")[-1].lower()


def _xml_text(node: ET.Element, name: str) -> str | None:
    for child in node.iter():
        if _local_name(child.tag) == name.lower() and child.text:
            value = child.text.strip()
            if value:
                return value
    return None


def _cap_coordinates(xml_url: str) -> tuple[float | None, float | None]:
    """Return a simple representative point from a CAP polygon or circle, if supplied."""
    try:
        raw = fetch_bytes(xml_url, timeout=12, accept="application/cap+xml, application/xml, text/xml;q=0.9, */*;q=0.5", max_bytes=1_000_000)
        root = ET.fromstring(raw)
        for node in root.iter():
            name = _local_name(node.tag)
            if name == "polygon" and node.text:
                pairs=[]
                for token in node.text.strip().split():
                    bits=token.split(",")
                    if len(bits)==2:
                        try: pairs.append((float(bits[0]),float(bits[1])))
                        except ValueError: pass
                if pairs:
                    return sum(p[0] for p in pairs)/len(pairs), sum(p[1] for p in pairs)/len(pairs)
            if name == "circle" and node.text:
                bits=node.text.strip().split()
                if bits:
                    pair=bits[0].split(",")
                    if len(pair)==2:
                        return float(pair[0]),float(pair[1])
    except Exception:
        pass
    return None, None


def _load_uganda_cap_alerts() -> tuple[list[dict[str, Any]], list[str]]:
    url="https://wids.mwe.go.ug/api/v1/cap/all"
    try:
        payload=fetch_json(url, timeout=20)
        raw_items=payload.get("alerts") or payload.get("data") or []
        if isinstance(raw_items, dict): raw_items=raw_items.get("alerts") or []
        items=[]
        selected=raw_items[:12] if isinstance(raw_items, list) else []
        geo_by_id={}
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures={str(row.get("cap_id") or row.get("id") or i):pool.submit(_cap_coordinates,str(row.get("cap_xml_url"))) for i,row in enumerate(selected) if row.get("cap_xml_url")}
            for ident,future in futures.items():
                try: geo_by_id[ident]=future.result()
                except Exception: pass
        for row in selected:
            ident=str(row.get("cap_id") or row.get("id") or "")
            lat,lon=geo_by_id.get(ident,(None,None))
            sev=str(row.get("severity_label") or row.get("severity") or "Unknown")
            if sev.isdigit(): sev={"1":"Extreme","2":"Severe","3":"Moderate","4":"Minor","5":"Unknown"}.get(sev,sev)
            areas=row.get("area_names") or row.get("areas") or []
            area=", ".join(map(str,areas)) if isinstance(areas,list) else str(areas)
            items.append({"id":str(row.get("cap_id") or row.get("id") or ""),"title":row.get("title") or "Uganda weather warning","headline":row.get("title"),"description":row.get("description") or "Official warning issued by the Uganda Department of Meteorology.","severity":sev,"area":area or "Uganda","time":row.get("valid_from") or row.get("sent") or row.get("issued_at"),"effective":row.get("valid_from"),"expires":row.get("valid_to"),"url":row.get("html_url") or cap_url or url,"lat":lat,"lon":lon,"source":"Uganda Department of Meteorology","kind":"weather-alert","country":"Uganda"})
        return items, []
    except Exception as exc:
        return [], [f"Uganda DMS CAP: {exc}"]


def _load_gdacs_alerts() -> tuple[list[dict[str, Any]], list[str]]:
    url="https://www.gdacs.org/xml/rss.xml"
    try:
        raw=fetch_bytes(url, timeout=25, accept="application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.5", max_bytes=8_000_000)
        root=ET.fromstring(raw)
        items=[]
        for node in root.iter():
            if _local_name(node.tag)!="item": continue
            title=_xml_text(node,"title") or "Global disaster alert"
            description=_xml_text(node,"description") or ""
            link=_xml_text(node,"link") or url
            guid=_xml_text(node,"guid") or link
            pub=_xml_text(node,"pubdate") or _xml_text(node,"date")
            lat=lon=None
            for child in node.iter():
                if _local_name(child.tag) in {"point","point"} and child.text:
                    vals=child.text.strip().replace(","," ").split()
                    if len(vals)>=2:
                        try: lat,lon=float(vals[0]),float(vals[1])
                        except ValueError: pass
                        break
            alert_level=(_xml_text(node,"alertlevel") or "").lower()
            severity={"red":"Extreme","orange":"Severe","green":"Minor"}.get(alert_level,"Unknown")
            category=_xml_text(node,"eventtype") or "Disaster"
            items.append({"id":str(guid),"title":title,"headline":title,"description":re.sub(r"<[^>]+>"," ",description)[:4000],"severity":severity,"area":_xml_text(node,"country") or "Global event area","time":pub,"effective":pub,"expires":None,"url":link,"lat":lat,"lon":lon,"source":"GDACS","kind":"weather-alert","category":category})
        return items[:100], []
    except Exception as exc:
        return [], [f"GDACS: {exc}"]


def load_weather_alerts() -> dict[str, Any]:
    """Aggregate national CAP warnings and global disaster alerts; each source can fail independently."""
    items: list[dict[str, Any]]=[]
    errors: list[str]=[]
    responding: list[str]=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_uganda=pool.submit(_load_uganda_cap_alerts)
        f_gdacs=pool.submit(_load_gdacs_alerts)
        f_noaa=pool.submit(fetch_json,"https://api.weather.gov/alerts/active?status=actual",30)
        try:
            rows,errs=f_uganda.result();items.extend(rows);errors.extend(errs)
            if not errs: responding.append("Uganda DMS CAP")
        except Exception as exc: errors.append(f"Uganda DMS CAP: {exc}")
        try:
            rows,errs=f_gdacs.result();items.extend(rows);errors.extend(errs)
            if not errs: responding.append("GDACS")
        except Exception as exc: errors.append(f"GDACS: {exc}")
        try:
            data=f_noaa.result();responding.append("NOAA / NWS")
            for feature in data.get("features",[]):
                p=feature.get("properties") or {}
                pts=list(walk_coords((feature.get("geometry") or {}).get("coordinates")))
                lat=sum(y for x,y in pts)/len(pts) if pts else None
                lon=sum(x for x,y in pts)/len(pts) if pts else None
                items.append({"id":feature.get("id"),"title":p.get("event") or p.get("headline") or "Weather alert","headline":p.get("headline"),"description":p.get("description"),"severity":p.get("severity") or "Unknown","area":p.get("areaDesc") or "United States","time":p.get("effective"),"effective":p.get("effective"),"expires":p.get("expires"),"url":p.get("web"),"lat":lat,"lon":lon,"source":"NOAA / NWS","kind":"weather-alert","country":"United States"})
        except Exception as exc: errors.append(f"NOAA / NWS: {exc}")
    # De-duplicate source records by stable ID/link while keeping source distinctions.
    unique={}
    for item in items:
        key=str(item.get("id") or item.get("url") or (item.get("title"),item.get("time")))
        unique[key]=item
    ordered=sorted(unique.values(),key=lambda x:str(x.get("time") or ""),reverse=True)
    return {"status":"live" if responding else "unavailable","source":"Uganda DMS CAP, GDACS and NOAA / NWS","source_url":"https://severeweather.wmo.int/sources.html","retrieved_at":utc_now(),"count":len(ordered),"items":ordered,"sources_responding":responding,"coverage":"Uganda official national warnings, GDACS global significant-disaster alerts and NOAA US warnings. This is not a complete all-country national warning feed; the WMO CAP directory lists additional issuers that can be added as public feeds are verified.","provider_errors":errors}


def load_worldbank_countries() -> dict[str, Any]:
    url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    data = fetch_json(url)
    rows = data[1] if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list) else []
    items = []
    for c in rows:
        if not c.get("id") or (c.get("region") or {}).get("id") == "NA":
            continue
        items.append({"code": c.get("id"), "name": c.get("name"), "region": (c.get("region") or {}).get("value"), "income": (c.get("incomeLevel") or {}).get("value"), "capital": c.get("capitalCity"), "latitude": float(c["latitude"]) if c.get("latitude") else None, "longitude": float(c["longitude"]) if c.get("longitude") else None})
    items.sort(key=lambda x: x["name"] or "")
    return {"status": "live", "source": "World Bank country metadata", "retrieved_at": utc_now(), "count": len(items), "items": items}


def _parse_wb_rows(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list) and data and isinstance(data[0], dict) and data[0].get("message"):
        raise RuntimeError("World Bank API error: " + str(data[0]["message"]))
    if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list):
        return data[1]
    return []


def _load_owid_co2_csv(force: bool = False) -> tuple[bytes, str]:
    """Return a cached or freshly downloaded OWID CO2-per-capita CSV."""
    with OWID_CO2_LOCK:
        cached_raw = None
        age = None
        try:
            if OWID_CO2_CACHE_PATH.is_file():
                cached_raw = OWID_CO2_CACHE_PATH.read_bytes()
                age = max(0.0, time.time() - OWID_CO2_CACHE_PATH.stat().st_mtime)
                if age < OWID_CO2_CACHE_TTL and not force:
                    return cached_raw, "persistent"
        except OSError:
            cached_raw = None
        try:
            raw = fetch_bytes(
                OWID_CO2_DATA_URL,
                timeout=45,
                accept="text/csv, text/plain;q=0.9, */*;q=0.5",
                max_bytes=12_000_000,
            )
            temporary = OWID_CO2_CACHE_PATH.with_suffix(".csv.tmp")
            temporary.write_bytes(raw)
            os.replace(temporary, OWID_CO2_CACHE_PATH)
            return raw, "downloaded"
        except Exception:
            if cached_raw:
                return cached_raw, "stale"
            raise


def load_owid_co2_per_capita(country_code: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    code = country_code.upper()
    raw, cache_status = _load_owid_co2_csv()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
    fields = reader.fieldnames or []
    entity_field = next((field for field in fields if field.lower() in {"entity", "country"}), None)
    code_field = next((field for field in fields if field.lower() == "code"), None)
    year_field = next((field for field in fields if field.lower() == "year"), None)
    value_field = next((field for field in fields if "per capita" in field.lower()), None)
    if not entity_field or not year_field or not value_field:
        raise RuntimeError("Our World in Data CO2 CSV is missing its entity, year or per-capita value column.")
    target_code = "OWID_WRL" if code == "WLD" else code
    series: list[dict[str, Any]] = []
    for row in reader:
        entity = (row.get(entity_field) or "").strip()
        row_code = (row.get(code_field) or "").strip().upper() if code_field else ""
        if code == "WLD":
            matches = entity == "World" or row_code == "OWID_WRL"
        else:
            matches = row_code == target_code
        if not matches:
            continue
        try:
            year = int(row.get(year_field) or "")
            value = float(row.get(value_field) or "")
        except (TypeError, ValueError):
            continue
        if not (value >= 0):
            continue
        series.append({"year": year, "value": value, "country": entity})
    series.sort(key=lambda item: item["year"])
    source_note = (
        "Global Carbon Budget 2026; territorial fossil-fuel and industrial CO2 per capita; "
        "land-use change excluded. Processed by Our World in Data. Per-capita population estimates from 2024 onward are UN projections. CC BY 4.0; cite both sources."
    )
    if cache_status == "stale":
        source_note += " A previously cached copy was used because the live refresh failed."
    meta = {
        "source": "Global Carbon Project / Our World in Data",
        "source_url": OWID_CO2_SOURCE_URL,
        "source_note": source_note,
        "cache_status": cache_status,
        "source_bytes": len(raw),
    }
    return series, meta


def derive_energy_total_series(
    energy_per_capita: list[dict[str, Any]],
    population: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Derive kt oil equivalent from kg oil equivalent/person and same-year population."""
    population_by_year: dict[int, float] = {}
    for row in population:
        try:
            year = int(row["year"])
            value = float(row["value"])
        except (KeyError, TypeError, ValueError):
            continue
        if value > 0:
            population_by_year[year] = value
    derived = []
    for row in energy_per_capita:
        try:
            year = int(row["year"])
            per_capita = float(row["value"])
            people = population_by_year[year]
        except (KeyError, TypeError, ValueError):
            continue
        if per_capita < 0:
            continue
        derived.append({
            "year": year,
            "value": per_capita * people / 1_000_000,
            "country": row.get("country"),
        })
    return sorted(derived, key=lambda item: item["year"])


def load_wb_indicators(country: str) -> dict[str, Any]:
    code = country.upper()
    if not re.fullmatch(r"[A-Z0-9]{2,3}", code):
        raise ValueError("Invalid country code.")
    base = f"https://api.worldbank.org/v2/country/{urllib.parse.quote(code)}/indicator/"
    params = "?format=json&per_page=1000"
    by_id: dict[str, list[dict[str, Any]]] = {k: [] for k in INDICATORS}
    errors: dict[str, str] = {}
    source_meta: dict[str, dict[str, Any]] = {}

    def one(iid: str):
        if iid == "EN.ATM.CO2E.PC":
            rows, meta = load_owid_co2_per_capita(code)
            return iid, rows, meta
        explicit = base + iid + "?format=json&source=2&per_page=1000"
        try:
            d = fetch_json(explicit, timeout=30)
            rows = _parse_wb_rows(d)
            return iid, rows, {
                "source": "World Bank World Development Indicators (source 2)",
                "source_url": "https://datahelpdesk.worldbank.org/knowledgebase/articles/898599-indicator-api-queries",
                "source_note": "World Bank WDI; latest published observations are retained without interpolation.",
                "cache_status": "live",
            }
        except Exception as primary:
            try:
                fallback = fetch_json(base + iid + params, timeout=30)
                rows = _parse_wb_rows(fallback)
                return iid, rows, {
                    "source": "World Bank World Development Indicators (default-source fallback)",
                    "source_url": "https://datahelpdesk.worldbank.org/knowledgebase/articles/898599-indicator-api-queries",
                    "source_note": "The explicit WDI source request failed; the API default-source fallback succeeded.",
                    "cache_status": "live-fallback",
                }
            except Exception as secondary:
                raise RuntimeError(f"WDI source 2 request failed ({primary}); default source fallback failed ({secondary})") from secondary

    requested = [iid for iid in INDICATORS if iid != "EG.USE.COMM.KT.OE"]
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(one, iid): iid for iid in requested}
        for future, iid in list(futures.items()):
            try:
                _, rows, meta = future.result()
                source_meta[iid] = meta
                for row in rows:
                    if row.get("value") is None:
                        continue
                    try:
                        year = int(row.get("year", row.get("date")))
                        value = float(row.get("value"))
                    except (TypeError, ValueError):
                        continue
                    country_value = row.get("country")
                    if isinstance(country_value, dict):
                        country_value = country_value.get("value")
                    by_id[iid].append({
                        "year": year,
                        "value": value,
                        "country": country_value,
                    })
            except Exception as exc:
                errors[iid] = str(exc)

    if "EG.USE.COMM.KT.OE" in by_id:
        derived = derive_energy_total_series(
            by_id.get("EG.USE.PCAP.KG.OE", []),
            by_id.get("SP.POP.TOTL", []),
        )
        by_id["EG.USE.COMM.KT.OE"] = derived
        source_meta["EG.USE.COMM.KT.OE"] = {
            "source": "IEA Energy Statistics Data Browser + World Bank population (derived)",
            "source_url": "https://www.iea.org/data-and-statistics/data-tools/energy-statistics-data-browser",
            "source_note": (
                "Derived from same-year IEA-sourced energy use per capita "
                "(EG.USE.PCAP.KG.OE) multiplied by World Bank population "
                "(SP.POP.TOTL), divided by 1,000,000 to convert kg to kt oil equivalent. "
                "This is a derived estimate, not the retired direct WDI total-energy series. "
                "IEA data is CC BY 4.0; World Bank data attribution is retained."
            ),
            "cache_status": "derived",
            "source_bytes": 0,
        }
        if not derived:
            errors["EG.USE.COMM.KT.OE"] = (
                "Could not derive total energy use: no matching same-year observations "
                "were available for energy use per capita and population."
            )

    metrics = []
    for iid, (label, unit, category) in INDICATORS.items():
        series = sorted(by_id[iid], key=lambda x: x["year"])
        latest = series[-1] if series else None
        meta = source_meta.get(iid, {
            "source": "World Bank World Development Indicators (source 2)",
            "source_url": "https://datahelpdesk.worldbank.org/knowledgebase/articles/898599-indicator-api-queries",
            "source_note": "World Bank WDI; latest published observations are retained without interpolation.",
            "cache_status": "unavailable",
        })
        metrics.append({
            "id": iid, "label": label, "unit": unit, "category": category,
            "latest": latest, "series": series, "error": errors.get(iid),
            "source": meta.get("source"), "source_url": meta.get("source_url"),
            "source_note": meta.get("source_note"), "source_status": meta.get("cache_status"),
            "source_bytes": meta.get("source_bytes"),
        })
    published = sum(1 for metric in metrics if metric["latest"])
    failed = sum(1 for metric in metrics if metric["error"])
    return {
        "status": "partial" if failed else "live",
        "source": "World Bank WDI, Global Carbon Project / Our World in Data, and derived IEA energy use",
        "source_url": "https://datahelpdesk.worldbank.org/knowledgebase/articles/898599-indicator-api-queries",
        "retrieved_at": utc_now(), "country_code": code, "metrics": metrics,
        "published_count": published, "failed_count": failed,
        "coverage_note": (
            "CO2 emissions per capita uses Global Carbon Budget 2026 via Our World in Data. "
            "Total energy use is derived from same-year energy use per capita and population. "
            "Latest published observation may be older than the current year. No value is interpolated."
        ),
    }


def load_operational_energy_counters() -> dict[str, Any]:
    """Return latest published global electricity and oil-reserve observations from OWID CSVs."""
    base = "https://ourworldindata.org/grapher/"
    common = "v=1&csvType=full&useColumnShortNames=false"
    urls = {
        "generation": base + "electricity-mix.csv?" + common + "&frequency=annual&metric=by_source&source=total",
        "demand": base + "electricity-mix.csv?" + common + "&frequency=annual&metric=demand&source=total",
        "oil": base + "fossil-fuels.csv?" + common + "&fuel=oil&metric=reserves&per_capita=total",
    }
    result: dict[str, Any] = {"status": "partial", "source": "Our World in Data; Ember, Energy Institute and U.S. EIA source datasets",
                              "source_url": "https://ourworldindata.org/grapher/electricity-mix",
                              "retrieved_at": utc_now(), "items": {}, "errors": {}}

    def latest_world(url: str) -> tuple[dict[str, str], list[str]]:
        raw = fetch_bytes(url, timeout=40, accept="text/csv", max_bytes=30_000_000)
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
        fields = list(reader.fieldnames or [])
        candidates = []
        for row in reader:
            entity = str(row.get("Entity") or row.get("entity") or "").strip().casefold()
            if entity not in {"world", "global"}:
                continue
            try:
                year = int(float(row.get("Year") or row.get("year") or ""))
            except (TypeError, ValueError):
                continue
            candidates.append((year, row))
        if not candidates:
            raise ValueError("The source CSV did not contain a World aggregate with a valid year.")
        year, row = max(candidates, key=lambda pair: pair[0])
        row["_year"] = str(year)
        return row, fields

    def number(value: Any) -> float | None:
        try:
            parsed = float(str(value).replace(",", "").strip())
            return parsed if parsed == parsed and abs(parsed) != float("inf") else None
        except (TypeError, ValueError):
            return None

    try:
        row, fields = latest_world(urls["generation"])
        renewable_terms = ("hydro", "wind", "solar", "bioenergy", "other renewables", "geothermal", "tidal")
        nonrenewable_terms = ("coal", "gas", "oil", "nuclear")
        def sum_columns(terms: tuple[str, ...]) -> float:
            matches = [name for name in fields if "twh" in name.casefold() and any(term in name.casefold() for term in terms)]
            values = [number(row.get(name)) for name in matches]
            if not matches or any(value is None for value in values):
                raise ValueError("The generation CSV did not expose all required TWh source columns: " + ", ".join(matches))
            return sum(value for value in values if value is not None)
        for key, terms, label in (("renewable_generation_kwh", renewable_terms, "Renewable electricity generation"),
                                  ("nonrenewable_generation_kwh", nonrenewable_terms, "Non-renewable electricity generation")):
            value = sum_columns(terms)
            result["items"][key] = {"value": int(round(value * 1_000_000_000)), "unit": "kWh",
                                    "year": int(row["_year"]), "label": label,
                                    "source": "Our World in Data electricity-mix dataset; Ember and other credited original providers",
                                    "source_url": urls["generation"], "source_unit": "TWh"}
    except Exception as exc:
        result["errors"]["generation"] = f"{type(exc).__name__}: {str(exc)[:240]}"

    try:
        row, fields = latest_world(urls["demand"])
        candidates = [name for name in fields if "twh" in name.casefold() and any(term in name.casefold() for term in ("demand", "consumption"))]
        if not candidates:
            candidates = [name for name in fields if "twh" in name.casefold()]
        if len(candidates) != 1:
            raise ValueError("The demand CSV did not expose one unambiguous TWh demand/consumption column.")
        value = number(row.get(candidates[0]))
        if value is None:
            raise ValueError("The latest World demand observation is blank.")
        result["items"]["electricity_consumption_kwh"] = {"value": int(round(value * 1_000_000_000)), "unit": "kWh",
            "year": int(row["_year"]), "label": "Electricity consumption", "source": "Our World in Data electricity demand series",
            "source_url": urls["demand"], "source_unit": "TWh", "source_note": "Annual electricity demand proxy; not a real-time meter reading."}
    except Exception as exc:
        result["errors"]["electricity_consumption_kwh"] = f"{type(exc).__name__}: {str(exc)[:240]}"

    try:
        row, fields = latest_world(urls["oil"])
        candidates = [name for name in fields if any(term in name.casefold() for term in ("barrel", "bbl"))]
        if len(candidates) != 1:
            raise ValueError("Oil reserve unit is not unambiguously stated in the downloaded CSV header; refusing to infer a barrels conversion.")
        value = number(row.get(candidates[0]))
        if value is None:
            raise ValueError("The latest World oil-reserve observation is blank.")
        header = candidates[0].casefold()
        multiplier = 1_000_000_000 if "billion" in header else 1_000_000 if "million" in header else 1_000 if "thousand" in header else 1
        result["items"]["oil_reserves_barrels"] = {"value": int(round(value * multiplier)), "unit": "barrels",
            "year": int(row["_year"]), "label": "Estimated remaining proven oil reserves",
            "source": "Our World in Data; U.S. Energy Information Administration source data",
            "source_url": urls["oil"], "source_note": "Published reserve observation; not a live inventory."}
    except Exception as exc:
        result["errors"]["oil_reserves_barrels"] = f"{type(exc).__name__}: {str(exc)[:240]}"

    result["status"] = "live" if len(result["items"]) == 4 else "partial" if result["items"] else "unavailable"
    result["coverage_note"] = "Global annual series. Observation years and source update dates are shown; annual statistics are not real-time."
    return result


def load_weather(lat: float, lon: float) -> dict[str, Any]:
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Coordinates outside valid range.")
    params = urllib.parse.urlencode({"latitude": f"{lat:.5f}", "longitude": f"{lon:.5f}", "current": "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,cloud_cover,wind_speed_10m,wind_direction_10m,wind_gusts_10m", "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,wind_speed_10m_max", "forecast_days": "5", "timezone": "auto"})
    data = fetch_json(f"https://api.open-meteo.com/v1/forecast?{params}")
    return {"status": "live", "source": "Open-Meteo", "source_url": "https://open-meteo.com/", "retrieved_at": utc_now(), "data": data}


GDELT_LOCK = threading.Lock()
GDELT_LAST_REQUEST = 0.0

def parse_rss(raw: bytes, source_name: str) -> list[dict[str, Any]]:
    root = ET.fromstring(raw)
    out = []
    for node in root.findall(".//item"):
        link = node.findtext("link") or ""
        out.append({"title": node.findtext("title"), "url": link, "seendate": node.findtext("pubDate"), "domain": urllib.parse.urlparse(link).netloc, "source_name": source_name})
    # Atom support
    ns = {"a": "http://www.w3.org/2005/Atom"}
    if not out:
        for node in root.findall(".//a:entry", ns):
            linknode = node.find("a:link", ns)
            link = linknode.attrib.get("href", "") if linknode is not None else ""
            out.append({"title": node.findtext("a:title", default="", namespaces=ns), "url": link, "seendate": node.findtext("a:updated", default="", namespaces=ns), "domain": urllib.parse.urlparse(link).netloc, "source_name": source_name})
    return out


def load_gdelt(query: str, timespan: str = "3d") -> dict[str, Any]:
    global GDELT_LAST_REQUEST
    q = (query or "world").strip()[:180]
    timespan = timespan if timespan in {"1d", "3d", "7d"} else "3d"
    articles = []
    gdelt_error = None
    # GDELT asks clients to keep requests no faster than one per five seconds.
    # Use a six-second interval and never call its RSS endpoint as a second request
    # after a 429. A publisher aggregator is the independent fallback.
    with GDELT_LOCK:
        wait = 6.0 - (time.monotonic() - GDELT_LAST_REQUEST)
        if wait > 0:
            time.sleep(wait)
        GDELT_LAST_REQUEST = time.monotonic()
        params = urllib.parse.urlencode({"query": q, "mode": "ArtList", "format": "json", "maxrecords": "50", "timespan": timespan, "sort": "DateDesc"})
        url = f"https://api.gdeltproject.org/api/v2/doc/doc?{params}"
        try:
            data = fetch_json(url, timeout=45)
            if not isinstance(data, dict) or "articles" not in data:
                raise RuntimeError("GDELT returned JSON without an articles collection.")
            articles = data.get("articles", [])
        except Exception as exc:
            gdelt_error = str(exc)
    source = "GDELT DOC 2.0"
    if not articles:
        rss_q = urllib.parse.quote(q)
        rss_url = f"https://news.google.com/rss/search?q={rss_q}+when:{timespan}&hl=en-US&gl=US&ceid=US:en"
        try:
            raw = fetch_bytes(rss_url, timeout=35, accept="application/rss+xml, application/xml, text/xml, */*", max_bytes=8_000_000)
            articles = parse_rss(raw, "Google News RSS")
            source = "Google News RSS (publisher links)"
        except Exception as exc:
            raise RuntimeError(f"GDELT is unavailable ({gdelt_error or 'no records'}); independent RSS fallback failed ({exc}).") from exc
    items = []
    for a in articles:
        items.append({"title": a.get("title"), "url": a.get("url"), "domain": a.get("domain"), "date": a.get("seendate"), "language": a.get("language"), "country": a.get("sourcecountry"), "image": a.get("socialimage"), "source": a.get("source_name") or source})
    return {"status": "live" if items else "empty", "source": source, "source_url": "https://www.gdeltproject.org/" if source.startswith("GDELT") else "https://news.google.com/", "retrieved_at": utc_now(), "query": q, "count": len(items), "items": items, "provider_warning": gdelt_error, "note": "News coverage is not independent confirmation of an event. Article links open the original publishers."}



def load_publisher_rss(query: str, timespan: str = "3d") -> dict[str, Any]:
    """Independent Google News RSS discovery; preserves publisher article links."""
    q = (query or "world").strip()[:180]
    timespan = timespan if timespan in {"1d", "3d", "7d"} else "3d"
    rss_q = urllib.parse.quote(q)
    rss_url = f"https://news.google.com/rss/search?q={rss_q}+when:{timespan}&hl=en-US&gl=US&ceid=US:en"
    raw = fetch_bytes(rss_url, timeout=35, accept="application/rss+xml, application/xml, text/xml, */*", max_bytes=8_000_000)
    items = parse_rss(raw, "Google News RSS")
    return {"status": "live" if items else "empty", "source": "Google News RSS", "source_url": "https://news.google.com/", "retrieved_at": utc_now(), "query": q, "count": len(items), "items": items, "note": "Search aggregation; article links open original publishers. News is not independent confirmation."}

def _normalize_aircraft(rows: list[dict[str, Any]], source: str) -> list[dict[str, Any]]:
    items = []
    for a in rows:
        lat = a.get("lat"); lon = a.get("lon")
        if lat is None or lon is None:
            continue
        try:
            dbflags = int(a.get("dbFlags") or 0)
        except (TypeError, ValueError):
            dbflags = 0
        items.append({"id": a.get("hex") or a.get("icao") or a.get("id"), "callsign": (a.get("flight") or a.get("callsign") or "").strip(), "registration": a.get("r") or a.get("registration"), "aircraft_type": a.get("t") or a.get("type"), "lat": lat, "lon": lon, "altitude_ft": a.get("alt_baro", a.get("altitude_baro", a.get("altitude"))), "ground_speed_kt": a.get("gs", a.get("ground_speed")), "track": a.get("track", a.get("heading")), "squawk": a.get("squawk"), "seen_seconds": a.get("seen"), "operator": a.get("ownOp") or a.get("op") or a.get("operator"), "manufacturer": a.get("manufacturer") or a.get("manufacturer_name") or a.get("manufacturerName"), "model": a.get("model") or a.get("aircraft_model"), "icao_designator": a.get("icao_designator") or a.get("typecode") or a.get("t") or a.get("type"), "operating_country": a.get("operating_country") or a.get("operator_country") or a.get("military_country"), "operating_country_code": a.get("operating_country_code") or a.get("operator_country_code") or a.get("military_country_code"), "registration_country": a.get("registration_country") or a.get("reg_country"), "military_flag": bool(a.get("mil") or a.get("military") or (dbflags & 1)), "category_code": a.get("category"), "description": a.get("desc") or a.get("description"), "metadata_confidence": a.get("metadata_confidence"), "metadata_sources": a.get("metadata_sources"), "metadata_conflict": a.get("metadata_conflict"), "public_reference_confirmed": a.get("public_reference_confirmed"), "metadata_consistent": a.get("metadata_consistent"), "source": source, "kind": "aircraft"})
    return items


def reserve_adsb_provider_request(url: str) -> dict[str, Any]:
    now = time.time()
    with AIRCRAFT_PROVIDER_LOCK:
        with sqlite3.connect(DB_PATH, timeout=15) as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS aircraft_provider_requests (
                request_id INTEGER PRIMARY KEY AUTOINCREMENT,
                requested_at REAL NOT NULL,
                endpoint TEXT NOT NULL
            )""")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_aircraft_provider_requests_time ON aircraft_provider_requests(requested_at)")
            conn.execute("""CREATE TABLE IF NOT EXISTS aircraft_provider_state (
                id INTEGER PRIMARY KEY CHECK(id=1),
                cooldown_until REAL NOT NULL DEFAULT 0
            )""")
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("INSERT OR IGNORE INTO aircraft_provider_state(id,cooldown_until) VALUES(1,0)")
            cooldown_row = conn.execute("SELECT cooldown_until FROM aircraft_provider_state WHERE id=1").fetchone()
            cooldown_until = float(cooldown_row[0] or 0) if cooldown_row else 0.0
            if now < cooldown_until:
                wait = max(1, int(cooldown_until - now))
                conn.rollback()
                raise RuntimeError(f"ADS-B.lol is in provider cooldown for approximately {wait} seconds after a rate-limit response.")
            conn.execute("DELETE FROM aircraft_provider_requests WHERE requested_at <= ?", (now - 86400,))
            count, oldest = conn.execute("SELECT COUNT(*), MIN(requested_at) FROM aircraft_provider_requests WHERE requested_at > ?", (now - 86400,)).fetchone()
            if int(count or 0) >= AIRCRAFT_PROVIDER_ROLLING_24H_LIMIT:
                wait = max(1, int(float(oldest or now) + 86400 - now))
                conn.rollback()
                raise RuntimeError(f"Context server rolling 24-hour ADS-B.lol safety budget ({AIRCRAFT_PROVIDER_ROLLING_24H_LIMIT}) has been reached; next request credit in approximately {wait} seconds.")
            conn.execute("INSERT INTO aircraft_provider_requests(requested_at,endpoint) VALUES(?,?)", (now, url))
            conn.commit()
            return {"used": int(count or 0) + 1, "remaining": max(0, AIRCRAFT_PROVIDER_ROLLING_24H_LIMIT - int(count or 0) - 1),
                    "next_credit_at": float(oldest) + 86400 if oldest else now + 86400}


def set_adsb_provider_cooldown(delay: int) -> None:
    until = time.time() + max(1, int(delay))
    with AIRCRAFT_PROVIDER_LOCK:
        with sqlite3.connect(DB_PATH, timeout=15) as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS aircraft_provider_state (
                id INTEGER PRIMARY KEY CHECK(id=1),
                cooldown_until REAL NOT NULL DEFAULT 0
            )""")
            conn.execute("INSERT OR IGNORE INTO aircraft_provider_state(id,cooldown_until) VALUES(1,0)")
            conn.execute("UPDATE aircraft_provider_state SET cooldown_until=MAX(cooldown_until,?) WHERE id=1", (until,))


def fetch_adsb_lol_json(url: str, timeout: int = 25) -> Any:
    reserve_adsb_provider_request(url)
    try:
        return fetch_json(url, timeout=timeout)
    except Exception as exc:
        message = str(exc)
        if "HTTP 429" in message:
            match = re.search(r"Retry-After:\s*([^; ]+)", message, re.IGNORECASE)
            delay = 300
            if match:
                value = match.group(1)
                try:
                    delay = max(1, int(value))
                except ValueError:
                    try:
                        delay = max(1, int((parsedate_to_datetime(value).timestamp() - time.time())))
                    except Exception:
                        delay = 300
            set_adsb_provider_cooldown(delay)
        raise


def load_aircraft(lat: float, lon: float, radius: int) -> dict[str, Any]:
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Coordinates outside valid range.")
    radius = max(10, min(250, int(radius)))
    providers = [
        ("ADS-B.lol", f"https://api.adsb.lol/v2/point/{lat:.4f}/{lon:.4f}/{radius}"),
    ]
    errors = []
    for source, url in providers:
        try:
            data = fetch_adsb_lol_json(url, timeout=35)
            rows = data.get("ac") or data.get("aircraft") or data.get("ac_list") or []
            items = _normalize_aircraft(rows, source)
            if items:
                return {"status": "live", "source": source, "source_url": url, "retrieved_at": utc_now(), "count": len(items), "items": items, "coverage": f"Community receiver coverage within {radius} nautical miles of {lat:.2f}, {lon:.2f}; not global.", "provider_errors": errors}
            errors.append(f"{source}: no aircraft positions in this receiver area")
        except Exception as exc:
            errors.append(f"{source}: {exc}")
    # Empty data is distinct from an upstream failure.
    if any("no aircraft positions" in e for e in errors):
        return {"status": "empty", "source": "ADS-B.lol", "retrieved_at": utc_now(), "count": 0, "items": [], "coverage": f"No receiver positions returned within {radius} NM of {lat:.2f}, {lon:.2f}.", "provider_errors": errors}
    raise RuntimeError("All public aircraft sources failed: " + " | ".join(errors))


def load_aircraft_registration(registration: str) -> dict[str, Any]:
    registration = str(registration or "").strip().upper()
    if not re.fullmatch(r"[A-Z0-9-]{2,12}", registration):
        raise ValueError("Enter a valid aircraft registration / tail number.")
    url = f"https://api.adsb.lol/v2/reg/{registration}"
    try:
        data = fetch_adsb_lol_json(url, timeout=35)
    except Exception as exc:
        message = str(exc)
        if re.search(r"HTTP 404\b", message):
            return {"status": "empty", "source": "ADS-B.lol", "source_url": url,
                    "retrieved_at": utc_now(), "count": 0, "items": [],
                    "coverage": f"No live aircraft returned for registration {registration}; this is not a registry validation.",
                    "provider_errors": [], "registration": registration}
        retry_match = re.search(r"Retry-After:\\s*([^; ]+)", message, re.IGNORECASE)
        if "HTTP 429" in message:
            raise RuntimeError(f"ADS-B.lol registration lookup was rate-limited; Retry-After: {retry_match.group(1) if retry_match else 'not supplied'}.") from exc
        raise
    rows = data.get("ac") or data.get("aircraft") or []
    items = _normalize_aircraft(rows, "ADS-B.lol")
    return {"status": "live" if items else "empty", "source": "ADS-B.lol",
            "source_url": url, "retrieved_at": utc_now(), "count": len(items),
            "items": items,
            "coverage": f"Exact registration lookup for {registration}; only aircraft currently visible to ADS-B.lol receivers are returned. This is not a global aircraft registry.",
            "provider_errors": [], "registration": registration}


def _parse_celestrak_omm_csv(raw: bytes, group: str) -> list[dict[str, Any]]:
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "OBJECT_NAME" not in reader.fieldnames or "EPOCH" not in reader.fieldnames:
        raise RuntimeError("CelesTrak CSV did not contain the expected OMM column headings.")
    integer_fields = {"NORAD_CAT_ID", "ELEMENT_SET_NO", "REV_AT_EPOCH", "EPHEMERIS_TYPE"}
    float_fields = {"MEAN_MOTION", "ECCENTRICITY", "INCLINATION", "RA_OF_ASC_NODE", "ARG_OF_PERICENTER", "MEAN_ANOMALY", "BSTAR", "MEAN_MOTION_DOT", "MEAN_MOTION_DDOT"}
    required_numeric = {"MEAN_MOTION", "ECCENTRICITY", "INCLINATION", "RA_OF_ASC_NODE", "ARG_OF_PERICENTER", "MEAN_ANOMALY"}
    items: list[dict[str, Any]] = []
    for row in reader:
        item: dict[str, Any] = {}
        for key in reader.fieldnames:
            value = (row.get(key) or "").strip()
            if not value:
                continue
            try:
                if key in integer_fields:
                    item[key] = int(float(value))
                elif key in float_fields:
                    item[key] = float(value)
                else:
                    item[key] = value
            except (TypeError, ValueError):
                continue
        if not item.get("OBJECT_NAME") or not item.get("EPOCH") or item.get("NORAD_CAT_ID") is None:
            continue
        if not required_numeric.issubset(item):
            continue
        item.setdefault("EPHEMERIS_TYPE", 0)
        item.setdefault("CLASSIFICATION_TYPE", "U")
        item.setdefault("ELEMENT_SET_NO", 0)
        item.setdefault("REV_AT_EPOCH", 0)
        item.setdefault("BSTAR", 0.0)
        item.setdefault("MEAN_MOTION_DOT", 0.0)
        item.setdefault("MEAN_MOTION_DDOT", 0.0)
        item["_context_group"] = group
        items.append(item)
    return items


def load_satellite_group(group: str = "stations") -> dict[str, Any]:
    group = (group or "stations").strip().lower()
    if group not in {"stations", "visual", "communications", "weather", "navigation", "gnss", "scientific", "science", "military", "resource", "sar", "sarsat", "argos", "planet", "spire", "tdrss", "science", "geodetic", "education", "cubesat", "geo", "starlink", "oneweb", "kuiper", "qianfan", "hulianwang", "iridium-next", "orbcomm", "globalstar", "intelsat", "ses", "eutelsat", "telesat", "other-comm", "experimental"}:
        raise ValueError("Unsupported CelesTrak orbital group.")
    cache_path = CELESTRAK_CACHE_DIR / f"{group}.json"
    now = time.time()
    cached_payload: dict[str, Any] | None = None
    if cache_path.exists():
        try:
            cached_payload = json.loads(cache_path.read_text(encoding="utf-8"))
            fetched_at = float(cached_payload.get("fetched_at_epoch") or 0)
            age = max(0, int(now - fetched_at))
            required_omm = {"OBJECT_NAME", "EPOCH", "NORAD_CAT_ID", "MEAN_MOTION", "ECCENTRICITY", "INCLINATION", "RA_OF_ASC_NODE", "ARG_OF_PERICENTER", "MEAN_ANOMALY"}
            valid_omm = cached_payload.get("schema_version") == 2 and isinstance(cached_payload.get("items"), list) and bool(cached_payload["items"]) and all(required_omm.issubset(item) for item in cached_payload["items"] if isinstance(item, dict)) and all(isinstance(item, dict) for item in cached_payload["items"])
            if valid_omm and fetched_at and age < CELESTRAK_CACHE_TTL:
                out = dict(cached_payload)
                out.update(status="cached", cache="persistent", cache_age_seconds=age)
                return out
        except Exception:
            cached_payload = None
        if cached_payload and (cached_payload.get("schema_version") != 2 or not valid_omm):
            cached_payload = None
    failure = CELESTRAK_FAILURES.get(group)
    if failure and now - failure[0] < CELESTRAK_FAILURE_COOLDOWN_SECONDS:
        remaining = max(1, int(CELESTRAK_FAILURE_COOLDOWN_SECONDS - (now - failure[0])))
        if cached_payload and isinstance(cached_payload.get("items"), list) and cached_payload["items"]:
            age = max(0, int(now - float(cached_payload.get("fetched_at_epoch") or now)))
            out = dict(cached_payload)
            out.update(status="stale", cache="persistent-stale", cache_age_seconds=age,
                       warning=f"CelesTrak {group} refresh is in cooldown; retained the last successful catalogue.",
                       retry_after_seconds=remaining)
            return out
        raise RuntimeError(f"CelesTrak {group} refresh is in cooldown after a previous failure; retry in {remaining} seconds.")
    url = f"https://celestrak.org/NORAD/elements/gp.php?GROUP={group.upper()}&FORMAT=CSV"
    try:
        raw = fetch_bytes(url, timeout=45, accept="text/csv, text/plain;q=0.9, */*;q=0.5", max_bytes=75_000_000)
        items = _parse_celestrak_omm_csv(raw, group)
        if not items:
            raise RuntimeError(f"CelesTrak returned no OMM records for the {group} group.")
        payload = {
            "status": "live", "cache": "updated", "schema_version": 2, "group": group,
            "source": "CelesTrak GP/OMM CSV", "source_url": "https://celestrak.org/NORAD/elements/",
            "source_format": "OMM CSV converted to OMM objects", "retrieved_at": utc_now(),
            "fetched_at_epoch": now, "source_bytes": len(raw),
            "cache_bytes": len(json.dumps(items, ensure_ascii=False, separators=(",", ":")).encode("utf-8")),
            "count": len(items), "items": items,
            "coverage": "Orbital positions are calculated locally using SGP4/SDP4 from public OMM elements; they are not radar observations."
        }
        temporary = cache_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(temporary, cache_path)
        payload["cache_age_seconds"] = 0
        CELESTRAK_FAILURES.pop(group, None)
        return payload
    except Exception as exc:
        CELESTRAK_FAILURES[group] = (time.time(), str(exc)[:500])
        print(f"[Context CelesTrak] group={group!r} refresh_failed={type(exc).__name__}: {str(exc)[:500]}", flush=True)
        if cached_payload and isinstance(cached_payload.get("items"), list) and cached_payload["items"]:
            age = max(0, int(now - float(cached_payload.get("fetched_at_epoch") or now)))
            out = dict(cached_payload)
            out.update(status="stale", cache="persistent-stale", cache_age_seconds=age,
                       warning=f"CelesTrak refresh failed; retained last successful {group} catalogue: {exc}",
                       retry_after_seconds=CELESTRAK_FAILURE_COOLDOWN_SECONDS)
            return out
        raise RuntimeError(f"CelesTrak {group} catalogue unavailable: {exc}") from exc


def load_crypto_markets() -> dict[str, Any]:
    """Lightweight exchange-price snapshot; browser WebSockets provide continuing updates."""
    pairs = ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "DOGE-USD", "ADA-USD", "LTC-USD"]
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=7) as pool:
        futures = {pair: pool.submit(fetch_json, f"https://api.exchange.coinbase.com/products/{pair}/ticker", 18) for pair in pairs}
        for pair, future in futures.items():
            try:
                data = future.result()
                results.append({"provider": "Coinbase", "pair": pair, "price": float(data["price"]), "bid": float(data["bid"]) if data.get("bid") else None, "ask": float(data["ask"]) if data.get("ask") else None, "volume_24h": float(data["volume"]) if data.get("volume") else None, "time": data.get("time")})
            except Exception as exc:
                errors.append(f"Coinbase {pair}: {exc}")
    return {"status": "live" if results else "unavailable", "source": "Coinbase public REST market snapshot", "retrieved_at": utc_now(), "items": results, "count": len(results), "provider_errors": errors, "note": "The browser subscribes to public Coinbase, Kraken and Bitfinex WebSocket ticker feeds while the Currency page is open. No trading credentials or trading actions are used."}


def load_fx_currencies() -> dict[str, Any]:
    url = "https://api.frankfurter.dev/v2/currencies"
    raw = fetch_bytes(url, timeout=30, accept="application/json")
    try:
        payload = json.loads(raw.decode("utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        excerpt = raw[:240].decode("utf-8", errors="replace").strip().replace("\n", " ")
        raise RuntimeError(f"Frankfurter v2 currencies returned non-JSON data: {excerpt}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Frankfurter v2 currencies returned {type(payload).__name__}, expected a JSON array.")
    items = [row for row in payload if isinstance(row, dict) and re.fullmatch(r"[A-Z]{3}", str(row.get("iso_code") or "").upper())]
    if not items:
        raise RuntimeError("Frankfurter v2 currencies returned no records with valid ISO currency codes.")
    return {"status": "live", "source": "Frankfurter v2", "source_url": url, "retrieved_at": utc_now(),
            "count": len(items), "source_bytes": len(raw), "items": items}


def load_fx(base: str = "USD") -> dict[str, Any]:
    """Load Frankfurter v2 reference rates, retaining the publication date per quote."""
    base = (base or "USD").upper()
    if not re.fullmatch(r"[A-Z]{3}", base):
        raise ValueError("Use a three-letter ISO currency code.")
    data = fetch_json(f"https://api.frankfurter.dev/v2/rates?base={urllib.parse.quote(base)}", timeout=30)
    rates: dict[str, float] = {}
    rate_dates: dict[str, str] = {}
    if isinstance(data, list):
        for row in data:
            if not isinstance(row, dict) or str(row.get("base", base)).upper() != base:
                continue
            quote = str(row.get("quote") or "").upper()
            try:
                rate = float(row.get("rate"))
            except (TypeError, ValueError):
                continue
            if quote and rate > 0:
                rates[quote] = rate
                rate_dates[quote] = str(row.get("date") or "")
    elif isinstance(data, dict):
        # Compatibility with the older v1 response format.
        for quote, value in (data.get("rates") or {}).items():
            try:
                rates[str(quote).upper()] = float(value)
                rate_dates[str(quote).upper()] = str(data.get("date") or "")
            except (TypeError, ValueError):
                continue
    if not rates:
        raise RuntimeError(f"Frankfurter returned no reference rates for {base}.")
    dates = [d for d in rate_dates.values() if d]
    return {"status": "live", "source": "Frankfurter v2 reference exchange rates", "source_url": "https://www.frankfurter.dev/", "retrieved_at": utc_now(), "base": base, "date": max(dates) if dates else None, "rates": rates, "rate_dates": rate_dates, "count": len(rates)}


def load_recent_bitcoin_blocks() -> dict[str, Any]:
    """Return the latest confirmed Bitcoin blocks using public Esplora endpoints; no key."""
    errors: list[str] = []
    payload = None
    sources = [("Blockstream Esplora", "https://blockstream.info/api/blocks")]
    for name, url in sources:
        try:
            rows = fetch_json(url, timeout=20)
            if isinstance(rows, list) and rows:
                items = []
                for row in rows[:12]:
                    try:
                        items.append({
                            "id": str(row.get("id") or row.get("hash") or ""),
                            "height": int(row.get("height")),
                            "timestamp": int(row.get("timestamp")),
                            "tx_count": int(row.get("tx_count") or row.get("txCount") or 0),
                            "size": int(row.get("size") or 0),
                            "weight": int(row.get("weight") or 0),
                            "mediantime": int(row.get("mediantime") or row.get("timestamp") or 0),
                            "previousblockhash": row.get("previousblockhash") or row.get("previous_block_hash"),
                        })
                    except (TypeError, ValueError):
                        continue
                if items:
                    payload = {"items": items, "source": name, "source_url": url}
                    break
            errors.append(f"{name}: no block records returned")
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    if payload is None:
        return {"status": "unavailable", "items": [], "count": 0, "errors": errors, "retrieved_at": utc_now()}
    payload.update({"status": "live", "count": len(payload["items"]), "retrieved_at": utc_now(), "errors": errors})
    return payload


def load_bitcoin_block_detail(block_hash: str) -> dict[str, Any]:
    block_hash = str(block_hash or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", block_hash):
        raise ValueError("A valid 64-character Bitcoin block hash is required.")
    errors = []
    for name, base in (("Blockstream Esplora", "https://blockstream.info/api"),):
        try:
            row = fetch_json(f"{base}/block/{block_hash}", timeout=20)
            return {"status": "live", "source": name, "retrieved_at": utc_now(), **{k: row.get(k) for k in ("id", "height", "timestamp", "tx_count", "size", "weight", "version", "bits", "difficulty", "merkle_root", "previousblockhash", "mediantime")}}
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    return {"status": "unavailable", "errors": errors, "retrieved_at": utc_now()}


EIA_BULK_MANIFESTS = [
    "https://api.eia.gov/bulk/manifest.txt",
    "https://www.eia.gov/opendata/bulk/manifest.txt",
]
EIA_COMMODITY_DATASETS = ("PET", "NG", "COAL", "INTL")
COMMODITY_PROGRESS_LOCK = threading.Lock()
COMMODITY_PROGRESS: dict[str, Any] = {"status": "idle", "stage": "Ready", "percent": 0, "detail": "Commodity data has not been requested.", "updated_at": utc_now()}

def _commodity_progress(**values):
    with COMMODITY_PROGRESS_LOCK:
        COMMODITY_PROGRESS.update(values)
        COMMODITY_PROGRESS["updated_at"] = utc_now()

def get_commodity_progress() -> dict[str, Any]:
    with COMMODITY_PROGRESS_LOCK:
        return dict(COMMODITY_PROGRESS)

def fetch_bytes_progress(url: str, *, timeout: int, max_bytes: int, dataset_index: int, dataset_total: int, stage_label: str) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/zip, application/octet-stream, */*"}
    last_error = None
    for context in _ssl_contexts():
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=context) as response:
                total = int(response.headers.get("Content-Length") or 0)
                chunks: list[bytes] = []
                received = 0
                started_at = time.monotonic()
                while True:
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > max_bytes:
                        raise ValueError(f"EIA {stage_label} ZIP exceeded the configured size limit.")
                    chunks.append(chunk)
                    if total > 0:
                        fraction = min(1.0, received / total)
                        overall = 12 + ((dataset_index + fraction) / max(1, dataset_total)) * 76
                        elapsed = max(0.1, time.monotonic() - started_at)
                        rate = received / elapsed
                        remaining = max(0, total - received) / rate if rate > 0 else None
                        eta = (f" · ETA {int(remaining // 60)}m {int(remaining % 60)}s" if remaining is not None else "")
                        _commodity_progress(status="downloading", stage=f"Downloading {stage_label}", percent=int(overall), detail=f"{received / 1048576:.1f} MB of {total / 1048576:.1f} MB{eta}")
                    else:
                        _commodity_progress(status="downloading", stage=f"Downloading {stage_label}", percent=-1, detail=f"{received / 1048576:.1f} MB received; source did not report total size")
                return b"".join(chunks)
        except urllib.error.HTTPError as exc:
            snippet = ""
            try: snippet = exc.read(500).decode("utf-8", errors="replace")
            except Exception: pass
            raise RuntimeError(f"HTTP {exc.code} from {urllib.parse.urlparse(url).netloc}: {snippet[:240] or exc.reason}") from exc
        except urllib.error.URLError as exc:
            last_error = exc
            reason = getattr(exc, "reason", exc)
            if "CERTIFICATE_VERIFY_FAILED" not in str(reason):
                raise RuntimeError(f"Connection error contacting {urllib.parse.urlparse(url).netloc}: {reason}") from exc
    reason = getattr(last_error, "reason", last_error)
    raise RuntimeError(f"TLS certificate validation failed contacting {urllib.parse.urlparse(url).netloc}: {reason}") from last_error

def _eia_date(value: Any) -> str:
    raw = str(value or "").strip()
    if re.fullmatch(r"\d{8}", raw):
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        return raw
    return raw

def _commodity_category(dataset: str, name: str) -> str:
    n = name.lower()
    if dataset == "NG" or "natural gas" in n or "henry hub" in n:
        return "Energy · Natural gas"
    if dataset == "COAL" or "coal" in n:
        return "Energy · Coal"
    if dataset == "INTL":
        return "Energy · International"
    if any(x in n for x in ("gasoline", "diesel", "heating oil", "propane", "crude oil", "petroleum", "jet fuel", "fuel oil")):
        return "Energy · Petroleum and fuels"
    return "Energy · Other"

def _parse_eia_bulk_zip(raw: bytes, dataset: str) -> list[dict[str, Any]]:
    """Keep only daily price series that the EIA bulk record identifies as public domain."""
    result: list[dict[str, Any]] = []
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        txt_name = next((n for n in archive.namelist() if n.lower().endswith(".txt")), None)
        if not txt_name:
            raise RuntimeError(f"EIA {dataset} bulk ZIP did not contain its expected text file.")
        with archive.open(txt_name) as stream:
            for line in io.TextIOWrapper(stream, encoding="utf-8-sig", errors="replace"):
                line = line.strip()
                if not line.startswith("{"):
                    continue
                try: obj = json.loads(line)
                except Exception: continue
                sid = str(obj.get("series_id") or "")
                if not sid: continue
                copyright_field = str(obj.get("copyright") or "None").strip().lower()
                if copyright_field not in {"none", "", "public domain", "public-domain"}:
                    continue
                freq = str(obj.get("f") or obj.get("frequency") or "").upper()
                if freq not in {"D", "DAILY"}: continue
                name = str(obj.get("name") or obj.get("description") or sid)
                units = str(obj.get("unitsshort") or obj.get("units") or "")
                if not re.search(r"price|futures|spot|assessment", name, re.I): continue
                if not re.search(r"dollar|cent|\$|usd", units, re.I): continue
                values = []
                for point in obj.get("data", []) or []:
                    if not isinstance(point, list) or len(point) < 2 or point[1] in (None, "null", "w", "*"): continue
                    try: value = float(point[1])
                    except (TypeError, ValueError): continue
                    values.append({"date": _eia_date(point[0]), "value": value})
                values.sort(key=lambda x: x["date"])
                if not values: continue
                latest = values[-1]
                try: age_days = max(0, (datetime.now(timezone.utc).date() - datetime.strptime(latest["date"], "%Y-%m-%d").date()).days)
                except Exception: age_days = None
                result.append({"id": sid, "name": name.replace(", Daily", "").replace(", daily", ""), "category": _commodity_category(dataset, name), "unit": units or obj.get("units", ""), "latest": latest, "series": values[-365:], "frequency": "Daily", "source": "U.S. Energy Information Administration", "source_url": "https://www.eia.gov/opendata/", "copyright": "None (EIA public-domain series)", "age_days": age_days, "fresh": age_days is not None and age_days <= 10, "series_updated": obj.get("last_updated") or obj.get("updated"), "dataset": dataset})
    return result

def _eia_bulk_urls_from_manifest(manifest: Any) -> dict[str, str]:
    dataset_map: dict[str, Any] = {}
    if isinstance(manifest, dict):
        response = manifest.get("response") if isinstance(manifest.get("response"), dict) else {}
        raw_map = manifest.get("dataset") or manifest.get("datasets") or response.get("dataset") or response.get("datasets") or {}
        if isinstance(raw_map, dict): dataset_map = raw_map
        elif isinstance(raw_map, list): dataset_map = {str(x.get("data_set") or x.get("identifier") or x.get("title") or i): x for i, x in enumerate(raw_map) if isinstance(x, dict)}
    elif isinstance(manifest, list):
        dataset_map = {str(x.get("data_set") or x.get("identifier") or x.get("title") or i): x for i, x in enumerate(manifest) if isinstance(x, dict)}
    files: dict[str, str] = {}
    for key, item in dataset_map.items():
        if not isinstance(item, dict): continue
        dataset_id = str(item.get("data_set") or item.get("identifier") or key).upper()
        access = item.get("accessURL") or item.get("access_url") or item.get("url")
        if access and dataset_id in EIA_COMMODITY_DATASETS: files[dataset_id] = str(access)
    return files

def load_precious_metals() -> list[dict[str, Any]]:
    """Frankfurter v2 daily reference series for XAU/XAG/XPT/XPD, converted to USD per unit."""
    data = fetch_json("https://api.frankfurter.dev/v2/rates?base=USD&quotes=XAU,XAG,XPT,XPD", timeout=30)
    names = {"XAU": "Gold", "XAG": "Silver", "XPT": "Platinum", "XPD": "Palladium"}
    out = []
    for row in data if isinstance(data, list) else []:
        quote = str(row.get("quote") or "").upper()
        try: rate = float(row.get("rate"))
        except (TypeError, ValueError): continue
        if quote not in names or rate <= 0: continue
        out.append({"id": f"FRANKFURTER-{quote}", "name": names[quote], "category": "Precious metals", "unit": "USD per troy ounce", "latest": {"date": str(row.get("date") or ""), "value": 1.0 / rate}, "series": [], "frequency": "Daily reference rate", "source": "Frankfurter v2 (institutional reference rates)", "source_url": "https://www.frankfurter.dev/", "copyright": "Frankfurter source terms; attribution retained", "age_days": None, "fresh": True, "dataset": "FRANKFURTER"})
    return out

def load_commodities(force: bool = False) -> dict[str, Any]:
    """Discover eligible daily EIA price series and precious-metal reference rates without API keys."""
    cache_path = DATA_DIR / "daily_commodities.json"
    if force and cache_path.exists():
        try: cache_path.unlink()
        except OSError: pass
    if cache_path.exists() and time.time() - cache_path.stat().st_mtime < 43200:
        try:
            cached_data = json.loads(cache_path.read_text(encoding="utf-8"))
            cached_data["cache"] = "disk"
            _commodity_progress(status="complete", stage="Data available", percent=100, detail=f"Loaded {len(cached_data.get('items', []))} cached eligible series.")
            return cached_data
        except Exception: pass
    _commodity_progress(status="downloading", stage="Retrieving EIA manifest", percent=3, detail="Connecting to the public EIA bulk manifest…")
    manifest = None; manifest_error = None
    for url in EIA_BULK_MANIFESTS:
        try:
            raw = fetch_bytes(url, timeout=30, accept="application/json, text/plain, */*", max_bytes=5_000_000)
            manifest = json.loads(raw.decode("utf-8-sig", errors="replace")); break
        except Exception as exc: manifest_error = str(exc)
    if manifest is None:
        errors = [manifest_error or "EIA bulk manifest unavailable"]
        payload = {"status":"unavailable","source":"EIA keyless bulk downloads","source_url":"https://www.eia.gov/opendata/bulkfiles.php","retrieved_at":utc_now(),"count":0,"fresh_count":0,"items":[],"errors":errors,"note":"The EIA bulk manifest could not be retrieved."}
        _commodity_progress(status="error",stage="Download unavailable",percent=0,detail=errors[0])
        return payload
    files = _eia_bulk_urls_from_manifest(manifest)
    if not files:
        payload = {"status":"unavailable","source":"EIA keyless bulk downloads","retrieved_at":utc_now(),"count":0,"fresh_count":0,"items":[],"errors":["The EIA manifest contained no PET, NG, COAL or INTL bulk download URLs."],"note":"No EIA commodity dataset URLs were discovered."}
        _commodity_progress(status="error",stage="No bulk files found",percent=0,detail=payload["errors"][0])
        return payload
    datasets = [x for x in EIA_COMMODITY_DATASETS if x in files]
    results: list[dict[str, Any]] = []; errors: list[str] = []
    for index, dataset in enumerate(datasets):
        stage_start = 12 + int(index / max(1, len(datasets)) * 76)
        _commodity_progress(status="downloading",stage=f"Downloading {dataset}",percent=stage_start,detail=f"Retrieving EIA {dataset} daily market series…")
        try:
            raw = fetch_bytes_progress(files[dataset],timeout=150,max_bytes=3100_000_000,dataset_index=index,dataset_total=len(datasets),stage_label=dataset)
            _commodity_progress(status="processing",stage=f"Processing {dataset}",percent=min(93,stage_start+18),detail=f"Checking daily frequency, price units and source rights in {dataset}…")
            parsed = _parse_eia_bulk_zip(raw,dataset)
            results.extend(parsed)
        except Exception as exc:
            errors.append(f"{dataset}: {exc}")
    _commodity_progress(status="processing",stage="Retrieving precious metals",percent=94,detail="Checking Frankfurter daily precious-metal reference rates…")
    metals_error = None
    try: results.extend(load_precious_metals())
    except Exception as exc: metals_error = str(exc)
    results.sort(key=lambda item:(item.get("category",""),item.get("name","")))
    fresh_count = sum(1 for item in results if item.get("fresh"))
    note = "All discovered eligible daily EIA price series and available Frankfurter precious-metal reference rates are listed. Third-party copyrighted and non-daily series are excluded."
    payload = {"status":"live" if results else "unavailable","source":"EIA public bulk downloads and Frankfurter v2","source_url":"https://www.eia.gov/opendata/bulkfiles.php","retrieved_at":utc_now(),"refresh_frequency":"EIA manifest is generally refreshed daily; series retain their own observation dates. Frankfurter precious-metal rates are published daily.","count":len(results),"fresh_count":fresh_count,"items":results,"errors":errors,"manifest_error":manifest_error,"metals_error":metals_error,"datasets_checked":datasets,"note":note}
    if results or (not errors and not manifest_error):
        try:
            tmp=cache_path.with_suffix(".tmp");tmp.write_text(json.dumps(payload,ensure_ascii=False),encoding="utf-8");tmp.replace(cache_path)
        except Exception: pass
    _commodity_progress(status="complete" if results else "error",stage="Data available" if results else "No eligible daily series",percent=100 if results else 0,detail=f"{len(results)} eligible daily series across {len(set(x.get('category') for x in results))} categories.")
    return payload


INFRA_LAYER_TAGS = {
    # Existing legacy keys retained for cache and compatibility.
    "airports": ('nwr', '"aeroway"~"^(aerodrome|airfield|heliport|helipad|airstrip)$"'),
    "seaports": ('nwr', '"landuse"="port"'), "power-plants": ('nwr', '"power"="plant"'), "substations": ('nwr', '"power"="substation"'),
    "renewables": ('nwr', '"generator:source"~"^(solar|wind|hydro|geothermal)$"'),
    "pipelines": ('way', '"man_made"="pipeline"'), "oil-facilities": ('nwr', '"industrial"~"^(oil|petroleum|gas)$"'),
    "fuel-stations": ('nwr', '"amenity"="fuel"'),
    # Deferred infrastructure taxonomy retained for future reactivation.
    "ports-airports": ('nwr', '"aeroway"~"^(aerodrome|airfield|heliport|helipad|airstrip)$"'),
    "ports-spaceports": ('nwr', '"aeroway"="spaceport"'),
    "ports-seaports": ('nwr', '"landuse"="port"'), "ports-border-crossings": ('nwr', '"barrier"="border_control"'),
    "energy-wind": ('nwr', '"generator:source"="wind"'), "energy-solar": ('nwr', '"generator:source"="solar"'),
    "energy-hydro": ('nwr', '"generator:source"="hydro"'), "energy-bioenergy": ('nwr', '"generator:source"~"^(biomass|biogas)$"'),
    "energy-geothermal": ('nwr', '"generator:source"="geothermal"'),
    "energy-oil": ('nwr', '"man_made"="petroleum_well"'), "energy-gas": ('nwr', '"man_made"="petroleum_well"'),
    "energy-coal": ('nwr', '"resource"="coal"'), "energy-nuclear": ('nwr', '"plant:source"="nuclear"'),
    "energy-pipelines": ('way', '"man_made"="pipeline"'), "energy-refineries": ('nwr', '"industrial"="refinery"'),
    "energy-substations": ('nwr', '"power"="substation"'), "energy-lng-terminals": ('nwr', '"industrial"="lng_terminal"'),
    "energy-storage-facilities": ('nwr', '"man_made"="storage_tank"'),
    "comms-data-centres": ('nwr', '"telecom"="data_center"'),
}


OVERPASS_DIAGNOSTIC_ENDPOINTS = [
    ("Africa regional", "ovp.dresel.systems"),
    ("Kumi", "overpass.kumi.systems"),
    ("Overpass API", "overpass-api.de"),
    ("Private.Coffee", "overpass.private.coffee"),
]

OVERPASS_PROVIDERS = [
    {"name": "Africa regional", "host": "ovp.dresel.systems", "url": "https://ovp.dresel.systems/api-af/interpreter", "africa_only": True},
    {"name": "Kumi", "host": "overpass.kumi.systems", "url": "https://overpass.kumi.systems/api/interpreter"},
    {"name": "Overpass API", "host": "overpass-api.de", "url": "https://overpass-api.de/api/interpreter"},
    {"name": "Private.Coffee", "host": "overpass.private.coffee", "url": "https://overpass.private.coffee/api/interpreter"},
]
OVERPASS_LOCK = threading.RLock()
OVERPASS_PROVIDER_STATE: dict[str, dict[str, Any]] = {}
OVERPASS_SEMAPHORES = {item["host"]: threading.BoundedSemaphore(1) for item in OVERPASS_PROVIDERS}
OVERPASS_TASK_LOCKS: dict[str, threading.Lock] = {}
MAX_OVERPASS_RESPONSE_BYTES = 8_000_000
MAX_OVERPASS_FEATURES = 3000
MAX_OVERPASS_PROVIDER_ATTEMPTS = 3
MIN_OVERPASS_TILE_WIDTH = 4.5
MIN_OVERPASS_TILE_HEIGHT = 3.0


class OverpassRequestError(RuntimeError):
    def __init__(self, provider: str, message: str, status: int | None = None,
                 retry_after_seconds: float | None = None, content_type: str = "",
                 received_bytes: int = 0, declared_bytes: int | None = None,
                 elapsed_ms: int = 0, excerpt: str = ""):
        super().__init__(message)
        self.provider = provider
        self.status = status
        self.retry_after_seconds = retry_after_seconds
        self.content_type = content_type
        self.received_bytes = received_bytes
        self.declared_bytes = declared_bytes
        self.elapsed_ms = elapsed_ms
        self.excerpt = excerpt


class OverpassTooLargeError(RuntimeError):
    def __init__(self, provider: str, source_bytes: int, content_type: str,
                 elapsed_ms: int, http_status: int = 200, declared_bytes: int | None = None,
                 received_bytes: int = 0):
        super().__init__(f"Overpass response exceeded {MAX_OVERPASS_RESPONSE_BYTES} bytes.")
        self.provider = provider
        self.source_bytes = source_bytes
        self.content_type = content_type
        self.elapsed_ms = elapsed_ms
        self.http_status = http_status
        self.declared_bytes = declared_bytes
        self.received_bytes = received_bytes
        self.source_bytes_exact = False


class OverpassUnavailable(RuntimeError):
    def __init__(self, message: str, retry_after_seconds: float | None,
                 provider_errors: list[dict[str, Any]]):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds
        self.provider_errors = provider_errors


def _retry_after_seconds(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return max(0.0, float(value.strip()))
    except (TypeError, ValueError):
        try:
            return max(0.0, (parsedate_to_datetime(value).timestamp() - time.time()))
        except Exception:
            return None


def _overpass_record_failure(host: str, status: int | None, retry_after: float | None, error: str) -> float:
    with OVERPASS_LOCK:
        item = OVERPASS_PROVIDER_STATE.setdefault(host, {"failures": 0, "successes": 0, "cooldown_until": 0.0})
        item["failures"] = int(item.get("failures", 0)) + 1
        item["last_error"] = error[:500]
        item["last_status"] = status
        base = min(900.0, 30.0 * (2 ** min(item["failures"] - 1, 5)))
        if status == 429:
            base = max(base, 60.0)
        elif status in {502, 503, 504}:
            base = max(base, 45.0)
        delay = max(base * random.uniform(0.85, 1.15), retry_after or 0.0)
        item["cooldown_until"] = time.time() + delay
        return delay


def _overpass_record_success(host: str, elapsed_ms: int, source_bytes: int) -> None:
    with OVERPASS_LOCK:
        item = OVERPASS_PROVIDER_STATE.setdefault(host, {"failures": 0, "successes": 0, "cooldown_until": 0.0})
        item["successes"] = int(item.get("successes", 0)) + 1
        item["failures"] = 0
        item["cooldown_until"] = 0.0
        item["last_success"] = utc_now()
        item["last_elapsed_ms"] = elapsed_ms
        item["last_source_bytes"] = source_bytes
        item["last_error"] = None
        item["last_status"] = 200


def overpass_task_lock(key: str) -> threading.Lock:
    with OVERPASS_LOCK:
        return OVERPASS_TASK_LOCKS.setdefault(key, threading.Lock())


def overpass_provider_diagnostics() -> list[dict[str, Any]]:
    now = time.time()
    with OVERPASS_LOCK:
        rows = []
        for provider in OVERPASS_PROVIDERS:
            state = dict(OVERPASS_PROVIDER_STATE.get(provider["host"], {}))
            until = float(state.get("cooldown_until") or 0)
            rows.append({"name": provider["name"], "host": provider["host"],
                         "failures": state.get("failures", 0), "successes": state.get("successes", 0),
                         "cooldown_seconds": max(0, int(until - now)), "last_success": state.get("last_success"),
                         "last_status": state.get("last_status"), "last_elapsed_ms": state.get("last_elapsed_ms"),
                         "last_source_bytes": state.get("last_source_bytes"), "last_error": state.get("last_error")})
        return rows


def _fetch_overpass_provider(provider: dict[str, Any], body: bytes) -> tuple[bytes, dict[str, Any]]:
    host = provider["host"]
    started = time.monotonic()
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"}
    request = urllib.request.Request(provider["url"], data=body, headers=headers, method="POST")
    for context in _ssl_contexts():
        try:
            with urllib.request.urlopen(request, timeout=30, context=context) as response:
                content_type = response.headers.get("Content-Type", "")
                declared = None
                try:
                    declared = int(response.headers.get("Content-Length") or 0) or None
                except (TypeError, ValueError):
                    declared = None
                elapsed = int((time.monotonic() - started) * 1000)
                if declared and declared > MAX_OVERPASS_RESPONSE_BYTES:
                    raise OverpassTooLargeError(provider["name"], declared, content_type, elapsed, declared_bytes=declared, received_bytes=0)
                raw = response.read(MAX_OVERPASS_RESPONSE_BYTES + 1)
                elapsed = int((time.monotonic() - started) * 1000)
                if len(raw) > MAX_OVERPASS_RESPONSE_BYTES:
                    raise OverpassTooLargeError(provider["name"], len(raw), content_type, elapsed, declared_bytes=declared, received_bytes=len(raw))
                return raw, {"provider": provider["name"], "provider_host": host, "http_status": response.status,
                             "content_type": content_type, "source_bytes": len(raw), "source_bytes_received": len(raw), "source_bytes_declared": declared, "source_bytes_exact": True, "elapsed_ms": elapsed}
        except urllib.error.HTTPError as exc:
            excerpt = ""
            excerpt_raw = b""
            declared = None
            try:
                excerpt_raw = exc.read(700)
                excerpt = excerpt_raw.decode("utf-8", errors="replace").strip().replace("\n", " ")
            except Exception:
                pass
            try:
                declared = (int(exc.headers.get("Content-Length") or 0) or None) if exc.headers else None
            except (TypeError, ValueError):
                declared = None
            retry_after = _retry_after_seconds(exc.headers.get("Retry-After") if exc.headers else None)
            elapsed = int((time.monotonic() - started) * 1000)
            raise OverpassRequestError(provider["name"], f"HTTP {exc.code}: {excerpt[:320] or exc.reason}",
                                       exc.code, retry_after, (exc.headers.get("Content-Type", "") if exc.headers else ""),
                                       len(excerpt_raw), declared, elapsed, excerpt[:320]) from exc
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            if "CERTIFICATE_VERIFY_FAILED" in str(reason):
                continue
            elapsed = int((time.monotonic() - started) * 1000)
            raise OverpassRequestError(provider["name"], f"Connection error: {reason}", None, None, "", 0, None, elapsed) from exc
        except TimeoutError as exc:
            elapsed = int((time.monotonic() - started) * 1000)
            raise OverpassRequestError(provider["name"], "Request timed out.", 504, None, "", 0, None, elapsed) from exc
    elapsed = int((time.monotonic() - started) * 1000)
    raise OverpassRequestError(provider["name"], "TLS certificate validation failed.", None, None, "", 0, None, elapsed)


def fetch_overpass(body: bytes, bbox: tuple[float, float, float, float]) -> tuple[bytes | None, dict[str, Any], list[dict[str, Any]]]:
    west, south, east, north = bbox
    center_lat, center_lon = (south + north) / 2, (west + east) / 2
    candidates = [p for p in OVERPASS_PROVIDERS if not p.get("africa_only") or (-36 <= center_lat <= 38 and -20 <= center_lon <= 60)]
    errors: list[dict[str, Any]] = []
    attempts = 0
    for provider in candidates:
        host = provider["host"]
        with OVERPASS_LOCK:
            state = dict(OVERPASS_PROVIDER_STATE.get(host, {}))
        cooldown = float(state.get("cooldown_until") or 0)
        if cooldown > time.time():
            errors.append({"provider": provider["name"], "status": state.get("last_status"),
                           "retry_after_seconds": int(cooldown - time.time()), "error": "Provider is cooling down."})
            continue
        semaphore = OVERPASS_SEMAPHORES[host]
        if not semaphore.acquire(blocking=False):
            errors.append({"provider": provider["name"], "error": "Provider already has an active request.", "retry_after_seconds": 5})
            continue
        attempts += 1
        try:
            raw, meta = _fetch_overpass_provider(provider, body)
            response_error = None
            try:
                decoded = json.loads(raw.decode("utf-8-sig", errors="replace"))
                if not isinstance(decoded, dict):
                    response_error = "Provider returned a JSON response that was not an object."
                elif decoded.get("remark"):
                    response_error = f"Overpass query-level error: {str(decoded.get('remark'))[:500]}"
                elif not isinstance(decoded.get("elements"), list):
                    response_error = "Provider returned JSON without an elements array."
            except json.JSONDecodeError:
                sample = raw[:240].decode("utf-8", errors="replace").strip().replace("\\n", " ")
                response_error = f"Provider returned malformed JSON: {sample[:200]}"
            if response_error:
                delay = _overpass_record_failure(host, meta.get("http_status", 200), None, response_error)
                errors.append({
                    "provider": provider["name"],
                    "status": meta.get("http_status", 200),
                    "content_type": meta.get("content_type"),
                    "source_bytes_received": meta.get("source_bytes_received", len(raw)),
                    "source_bytes_declared": meta.get("source_bytes_declared"),
                    "elapsed_ms": meta.get("elapsed_ms"),
                    "retry_after_seconds": int(delay),
                    "error": response_error,
                    "excerpt": raw[:240].decode("utf-8", errors="replace").strip().replace("\\n", " ")[:240],
                })
                if attempts >= MAX_OVERPASS_PROVIDER_ATTEMPTS:
                    break
                continue
            _overpass_record_success(host, meta["elapsed_ms"], len(raw))
            meta["attempts"] = attempts
            meta["provider_errors"] = list(errors)
            return raw, meta, errors
        except OverpassTooLargeError as exc:
            _overpass_record_success(host, exc.elapsed_ms, exc.source_bytes)
            meta = {"provider": exc.provider, "provider_host": host, "http_status": exc.http_status,
                    "content_type": exc.content_type, "source_bytes": exc.source_bytes,
                    "source_bytes_received": exc.received_bytes, "source_bytes_declared": exc.declared_bytes,
                    "source_bytes_exact": False, "elapsed_ms": exc.elapsed_ms,
                    "attempts": attempts, "too_large": True, "provider_errors": list(errors)}
            return None, meta, errors
        except OverpassRequestError as exc:
            delay = _overpass_record_failure(host, exc.status, exc.retry_after_seconds, str(exc))
            errors.append({"provider": exc.provider, "status": exc.status, "content_type": exc.content_type,
                           "source_bytes_received": exc.received_bytes, "source_bytes_declared": exc.declared_bytes,
                           "elapsed_ms": exc.elapsed_ms, "retry_after_seconds": int(delay), "error": str(exc),
                           "excerpt": exc.excerpt})
        finally:
            semaphore.release()
        if attempts >= MAX_OVERPASS_PROVIDER_ATTEMPTS:
            break
    retry_values = [e.get("retry_after_seconds") for e in errors if e.get("retry_after_seconds") is not None]
    retry = min(retry_values) if retry_values else 30
    detail = " | ".join(f"{e.get('provider')}: {e.get('error')}" for e in errors)
    raise OverpassUnavailable("No Overpass provider returned a usable response. " + detail, float(retry), errors)


def _split_overpass_bbox(bbox: tuple[float, float, float, float]) -> list[dict[str, float]]:
    west, south, east, north = bbox
    mid_lon, mid_lat = (west + east) / 2, (south + north) / 2
    return [
        {"west": west, "south": south, "east": mid_lon, "north": mid_lat},
        {"west": mid_lon, "south": south, "east": east, "north": mid_lat},
        {"west": west, "south": mid_lat, "east": mid_lon, "north": north},
        {"west": mid_lon, "south": mid_lat, "east": east, "north": north},
    ]


def _split_is_allowed(bbox: tuple[float, float, float, float]) -> bool:
    west, south, east, north = bbox
    return (east - west) > MIN_OVERPASS_TILE_WIDTH and (north - south) > MIN_OVERPASS_TILE_HEIGHT


def _coords_from_osm_geometry(rows: list[dict[str, Any]]) -> list[list[float]]:
    return [[float(point["lon"]), float(point["lat"])] for point in rows if "lon" in point and "lat" in point]


def _ring_is_closed(coords: list[list[float]]) -> bool:
    return len(coords) >= 4 and coords[0] == coords[-1]


def _assemble_relation_rings(segments: list[tuple[str, list[list[float]]]]) -> tuple[list[list[list[float]]], list[list[list[float]]], list[list[list[float]]]]:
    pending = [(role, list(coords)) for role, coords in segments if len(coords) >= 2]
    rings: dict[str, list[list[list[float]]]] = {"outer": [], "inner": []}
    open_lines: list[list[list[float]]] = []
    while pending:
        role, ring = pending.pop(0)
        role = role if role in ("outer", "inner") else "line"
        changed = True
        while changed and not _ring_is_closed(ring):
            changed = False
            for index, (next_role, coords) in enumerate(pending):
                if next_role not in ("outer", "inner"):
                    next_role = role
                if ring[-1] == coords[0]:
                    ring.extend(coords[1:])
                elif ring[-1] == coords[-1]:
                    ring.extend(reversed(coords[:-1]))
                elif coords[-1] == ring[0]:
                    ring = coords[:-1] + ring
                elif coords[0] == ring[0]:
                    ring = list(reversed(coords[1:])) + ring
                else:
                    continue
                if role == "line" and next_role in ("outer", "inner"):
                    role = next_role
                pending.pop(index)
                changed = True
                break
        if _ring_is_closed(ring) and role in ("outer", "inner"):
            rings[role].append(ring)
        else:
            open_lines.append(ring)
    return rings["outer"], rings["inner"], open_lines


def _point_in_osm_ring(point: list[float], ring: list[list[float]]) -> bool:
    x, y = point
    inside = False
    for index in range(len(ring) - 1):
        x1, y1 = ring[index]
        x2, y2 = ring[index + 1]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-15) + x1):
            inside = not inside
    return inside


def osm_element_geometry(element: dict[str, Any]) -> dict[str, Any] | None:
    """Convert Overpass node, way and relation geometry without discarding area members."""
    element_type = str(element.get("type") or "")
    if element_type == "node" and "lat" in element and "lon" in element:
        return {"type": "Point", "coordinates": [float(element["lon"]), float(element["lat"])]}
    coords = _coords_from_osm_geometry(element.get("geometry") or [])
    if element_type == "way" and coords:
        if _ring_is_closed(coords):
            return {"type": "Polygon", "coordinates": [coords]}
        return {"type": "LineString", "coordinates": coords}
    if element_type == "relation":
        members = element.get("members") or []
        segments = []
        for member in members:
            member_coords = _coords_from_osm_geometry(member.get("geometry") or [])
            if len(member_coords) >= 2:
                segments.append((str(member.get("role") or ""), member_coords))
        tags = element.get("tags") or {}
        polygon_relation = str(tags.get("type") or "").lower() in {"multipolygon", "boundary"} or any(role in {"outer", "inner"} for role, _ in segments)
        if polygon_relation:
            outers, inners, lines = _assemble_relation_rings(segments)
            if outers:
                polygons = [[outer] for outer in outers]
                for inner in inners:
                    target = next((index for index, polygon in enumerate(polygons) if _point_in_osm_ring(inner[0], polygon[0])), None)
                    if target is not None:
                        polygons[target].append(inner)
                if len(polygons) == 1:
                    return {"type": "Polygon", "coordinates": polygons[0]}
                return {"type": "MultiPolygon", "coordinates": polygons}
        if segments:
            if str(tags.get("type") or "").lower() == "route":
                # Route relation members are distinct route ways; preserve each member
                # geometry rather than merging touching segments into one LineString.
                return {"type": "MultiLineString", "coordinates": [coords for _, coords in segments]}
            _, _, lines = _assemble_relation_rings([(role if role not in {"outer", "inner"} else "line", coords) for role, coords in segments])
            line_coords = lines or [coords for _, coords in segments]
            if len(line_coords) == 1:
                return {"type": "LineString", "coordinates": line_coords[0]}
            return {"type": "MultiLineString", "coordinates": line_coords}
    if coords:
        return {"type": "LineString", "coordinates": coords}
    center = element.get("center")
    if isinstance(center, dict) and "lat" in center and "lon" in center:
        return {"type": "Point", "coordinates": [float(center["lon"]), float(center["lat"])]}
    return None


def _load_infrastructure_uncached(layer: str, bbox: tuple[float, float, float, float]) -> dict[str, Any]:
    if layer not in INFRA_LAYER_TAGS:
        raise ValueError("Unknown infrastructure layer.")
    west, south, east, north = bbox
    if not (-180 <= west < east <= 180 and -85 <= south < north <= 85):
        raise ValueError("Invalid map bounds.")
    if east - west > 18 or north - south > 12:
        raise ValueError("Infrastructure cache tiles are limited to 18° × 12°. Context subdivides larger views into reusable geographic tiles.")
    element_type, selector = INFRA_LAYER_TAGS[layer]
    bbox_text = f"{south:.5f},{west:.5f},{north:.5f},{east:.5f}"
    if layer in {"seaports", "ports-seaports"}:
        selectors = (
            f'nwr["industrial"="port"]({bbox_text});'
            f'nwr["industrial"="harbour"]({bbox_text});'
            f'nwr["landuse"="port"]({bbox_text});'
            f'nwr["harbour"~"."]({bbox_text});'
            f'nwr["man_made"="harbour"]({bbox_text});'
            f'nwr["waterway"="port"]({bbox_text});'
            f'nwr["seamark:type"="harbour"]({bbox_text});'
            f'nwr["seamark:harbour:category"]({bbox_text});'
        )
    elif layer == "ports-border-crossings":
        selectors = f'nwr["barrier"="border_control"]({bbox_text});nwr["border_control"="yes"]({bbox_text});nwr["crossing"="border"]({bbox_text});'
    elif layer == "ports-spaceports":
        selectors = (
            f'nwr["aeroway"~"^(spaceport|launchpad)$"]({bbox_text});'
            f'nwr["disused:aeroway"~"^(spaceport|launchpad)$"]({bbox_text});'
            f'nwr["abandoned:aeroway"~"^(spaceport|launchpad)$"]({bbox_text});'
            f'nwr["construction:aeroway"="spaceport"]({bbox_text});'
            f'nwr["proposed:aeroway"="spaceport"]({bbox_text});'
            f'nwr["planned:aeroway"="spaceport"]({bbox_text});'
            f'nwr["man_made"~"^(launch_site|launchpad|launch_pad)$"]({bbox_text});'
            f'nwr["site"~"^(spaceport|launch_site)$"]({bbox_text});'
            f'nwr["industrial"="spaceport"]({bbox_text});'
            f'nwr["amenity"="spaceport"]({bbox_text});'
            f'nwr["spaceport"="yes"]({bbox_text});'
        )
    elif layer in {"energy-wind","energy-solar","energy-hydro","energy-bioenergy","energy-geothermal"}:
        source = {"energy-wind":"wind","energy-solar":"solar","energy-hydro":"hydro","energy-bioenergy":"biomass|biogas","energy-geothermal":"geothermal"}[layer]
        selectors = f'nwr["power"~"^(plant|generator)$"]["generator:source"~"(^|;)({source})(;|$)"]({bbox_text});nwr["power"="plant"]["plant:source"~"(^|;)({source})(;|$)"]({bbox_text});nwr["power"="plant"]["generator:source"~"(^|;)({source})(;|$)"]({bbox_text});'
    elif layer == "energy-oil":
        selectors = f'nwr["man_made"="petroleum_well"]["resource"~"^(oil|crude_oil)$"]({bbox_text});nwr["industrial"="oil"]({bbox_text});nwr["power"~"^(plant|generator)$"]["plant:source"~"(^|;)(oil|petroleum)(;|$)"]({bbox_text});nwr["power"~"^(plant|generator)$"]["generator:source"~"(^|;)(oil|petroleum)(;|$)"]({bbox_text});'
    elif layer == "energy-gas":
        selectors = f'nwr["man_made"="petroleum_well"]["resource"~"^(gas|natural_gas)$"]({bbox_text});nwr["industrial"="gas"]({bbox_text});nwr["power"~"^(plant|generator)$"]["plant:source"~"(^|;)(gas|natural_gas)(;|$)"]({bbox_text});nwr["power"~"^(plant|generator)$"]["generator:source"~"(^|;)(gas|natural_gas)(;|$)"]({bbox_text});'
    elif layer == "energy-coal":
        selectors = f'nwr["resource"="coal"]({bbox_text});nwr["landuse"="quarry"]["resource"="coal"]({bbox_text});nwr["power"~"^(plant|generator)$"]["plant:source"~"(^|;)coal(;|$)"]({bbox_text});nwr["power"~"^(plant|generator)$"]["generator:source"~"(^|;)coal(;|$)"]({bbox_text});'
    elif layer == "energy-nuclear":
        selectors = f'nwr["power"="plant"]["plant:source"="nuclear"]({bbox_text});nwr["power"="generator"]["generator:source"="nuclear"]({bbox_text});'
    elif layer == "energy-pipelines":
        commodity = r"(^|;)(oil|crude[_ ]?oil|petroleum|petroleum[_ ]?products|gas|natural[_ ]?gas|refined[_ ]?products|fuel|diesel|petrol|gasoline|kerosene|aviation[_ ]?fuel|hydrogen|lpg|ngl|condensate)(;|$)"
        selectors = (
            f'nwr["man_made"="pipeline"]["substance"~"{commodity}",i]({bbox_text});'
            f'nwr["man_made"="pipeline"]["content"~"{commodity}",i]({bbox_text});'
            f'nwr["man_made"="pipeline"]["product"~"{commodity}",i]({bbox_text});'
            f'nwr["man_made"="pipeline"]["commodity"~"{commodity}",i]({bbox_text});'
            f'nwr["man_made"="pipeline"]["resource"~"{commodity}",i]({bbox_text});'
            f'nwr["man_made"="pipeline"]["pipeline"~"{commodity}",i]({bbox_text});'
            f'nwr["man_made"="pipeline"]["pipeline:type"~"{commodity}",i]({bbox_text});'
            f'nwr["man_made"="petroleum_pipeline"]({bbox_text});'
            f'nwr["disused:man_made"="pipeline"]["substance"~"{commodity}",i]({bbox_text});'
            f'nwr["abandoned:man_made"="pipeline"]["substance"~"{commodity}",i]({bbox_text});'
            f'nwr["construction:man_made"="pipeline"]["substance"~"{commodity}",i]({bbox_text});'
            f'nwr["proposed:man_made"="pipeline"]["substance"~"{commodity}",i]({bbox_text});'
            f'nwr["planned:man_made"="pipeline"]["substance"~"{commodity}",i]({bbox_text});'
            f'nwr["disused:man_made"="pipeline"]["content"~"{commodity}",i]({bbox_text});'
            f'nwr["abandoned:man_made"="pipeline"]["content"~"{commodity}",i]({bbox_text});'
            f'nwr["construction:man_made"="pipeline"]["content"~"{commodity}",i]({bbox_text});'
            f'nwr["proposed:man_made"="pipeline"]["content"~"{commodity}",i]({bbox_text});'
            f'nwr["planned:man_made"="pipeline"]["content"~"{commodity}",i]({bbox_text});'
        )
    elif layer == "energy-refineries":
        selectors = f'nwr["industrial"="refinery"]({bbox_text});nwr["landuse"="industrial"]["industrial"="refinery"]({bbox_text});nwr["man_made"="works"]["product"~"petroleum|oil"]({bbox_text});'
    elif layer == "energy-lng-terminals":
        selectors = f'nwr["industrial"="lng_terminal"]({bbox_text});nwr["man_made"="storage_tank"]["content"~"^(LNG|liquefied natural gas)$"]({bbox_text});'
    elif layer == "energy-storage-facilities":
        selectors = f'nwr["man_made"="storage_tank"]["content"~"."]({bbox_text});nwr["man_made"="storage_tank"]["substance"~"."]({bbox_text});nwr["building"="storage_tank"]({bbox_text});nwr["storage"~"^(oil|gas|LNG|crude_oil|natural_gas)$"]({bbox_text});nwr["industrial"="tank_farm"]["content"~"."]({bbox_text});nwr["industrial"="tank_farm"]["substance"~"."]({bbox_text});nwr["industrial"="storage"]({bbox_text});nwr["man_made"="storage"]({bbox_text});'
    elif layer == "comms-data-centres":
        selectors = f'nwr["telecom"~"^(data_center|data_centre)$"]({bbox_text});nwr["building"~"^(data_center|data_centre)$"]({bbox_text});nwr["man_made"~"^(data_center|data_centre)$"]({bbox_text});nwr["industrial"~"^(data_center|data_centre)$"]({bbox_text});'
    else:
        selectors = f'{element_type}[{selector}]({bbox_text});'
    query = f"[out:json][timeout:20];({selectors});out body geom;"
    body = urllib.parse.urlencode({"data": query}).encode()
    try:
        raw, meta, provider_errors = fetch_overpass(body, bbox)
    except OverpassUnavailable as exc:
        return {"status": "unavailable", "source": "OpenStreetMap via Overpass", "layer": layer,
                "bbox": [west, south, east, north], "error": str(exc),
                "retry_after_seconds": exc.retry_after_seconds, "provider_errors": exc.provider_errors,
                "retrieved_at": utc_now()}
    if raw is None or meta.get("too_large"):
        if _split_is_allowed(bbox):
            return {"status": "split_required", "split_required": True, "source": "OpenStreetMap via Overpass",
                    "layer": layer, "bbox": [west, south, east, north], "children": _split_overpass_bbox(bbox),
                    "split_reason": "Provider response exceeded the configured byte limit.",
                    "provider": meta.get("provider"), "provider_host": meta.get("provider_host"),
                    "http_status": meta.get("http_status"), "content_type": meta.get("content_type"),
                    "source_bytes": meta.get("source_bytes"), "source_bytes_received": meta.get("source_bytes_received", 0),
                    "source_bytes_declared": meta.get("source_bytes_declared"), "source_bytes_exact": meta.get("source_bytes_exact", False),
                    "response_ms": meta.get("elapsed_ms"), "provider_errors": provider_errors, "retrieved_at": utc_now()}
        return {"status": "unavailable", "source": "OpenStreetMap via Overpass", "layer": layer,
                "bbox": [west, south, east, north],
                "error": "This layer/tile remains larger than the response limit at the minimum supported tile size. Leave this layer disabled or defer it.",
                "provider": meta.get("provider"), "source_bytes": meta.get("source_bytes"),
                "response_ms": meta.get("elapsed_ms"), "provider_errors": provider_errors,
                "retrieved_at": utc_now()}
    try:
        payload = json.loads(raw.decode("utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        sample = raw[:240].decode("utf-8", errors="replace").strip().replace("\n", " ")
        return {"status": "unavailable", "source": "OpenStreetMap via Overpass", "layer": layer,
                "error": f"Provider returned non-JSON data: {sample[:200]}", "source_bytes": len(raw),
                "provider": meta.get("provider"), "response_ms": meta.get("elapsed_ms"),
                "provider_errors": provider_errors, "retrieved_at": utc_now()}
    if payload.get("remark"):
        return {"status": "unavailable", "source": "OpenStreetMap via Overpass", "layer": layer,
                "error": f"Overpass reported an incomplete query: {str(payload.get('remark'))[:300]}",
                "source_bytes": len(raw), "provider": meta.get("provider"), "response_ms": meta.get("elapsed_ms"),
                "provider_errors": provider_errors, "retrieved_at": utc_now()}
    elements = payload.get("elements")
    if not isinstance(elements, list):
        return {"status": "unavailable", "source": "OpenStreetMap via Overpass", "layer": layer,
                "error": "Provider response did not contain an elements array.", "source_bytes": len(raw),
                "provider": meta.get("provider"), "response_ms": meta.get("elapsed_ms"),
                "provider_errors": provider_errors, "retrieved_at": utc_now()}
    if len(elements) > MAX_OVERPASS_FEATURES:
        if _split_is_allowed(bbox):
            return {"status": "split_required", "split_required": True, "source": "OpenStreetMap via Overpass",
                    "layer": layer, "bbox": [west, south, east, north], "children": _split_overpass_bbox(bbox),
                    "split_reason": f"Provider returned {len(elements):,} elements, above the {MAX_OVERPASS_FEATURES:,}-feature threshold.",
                    "provider": meta.get("provider"), "provider_host": meta.get("provider_host"),
                    "http_status": meta.get("http_status"), "content_type": meta.get("content_type"),
                    "source_bytes": len(raw), "source_bytes_received": len(raw), "source_bytes_exact": True,
                    "response_ms": meta.get("elapsed_ms"), "feature_count": len(elements), "provider_errors": provider_errors, "retrieved_at": utc_now()}
        return {"status": "unavailable", "source": "OpenStreetMap via Overpass", "layer": layer,
                "error": f"This layer/tile returned {len(elements):,} elements at the minimum supported tile size. It was not truncated or cached.",
                "source_bytes": len(raw), "provider": meta.get("provider"), "response_ms": meta.get("elapsed_ms"),
                "feature_count": len(elements), "provider_errors": provider_errors, "retrieved_at": utc_now()}
    features = []
    for element in elements:
        tags = element.get("tags") or {}
        props = {k: tags.get(k) for k in ("name", "name:en", "name:ru", "name:local", "official_name:en", "operator", "operator:en", "operator:wikidata", "brand", "brand:en", "owner", "owner:en", "owner:wikidata", "owners", "controller", "controller:en", "controller:wikidata", "icao", "iata", "icao_code", "iata_code", "gps_code", "local_code", "ref:icao", "ref:iata", "consortium", "network", "users", "ref", "manufacturer", "design", "cable_design", "cable_type", "construction_company", "construction:company", "contractor", "voltage", "frequency", "cables", "usage", "services", "service", "substance", "content", "resource", "resource_type", "storage", "storage_resource", "commodity", "product", "pipeline", "pipeline:type", "pipeline:status", "pipeline_status", "operational_status", "operational", "disused:man_made", "abandoned:man_made", "construction:man_made", "proposed:man_made", "planned:man_made", "connection_basis", "connection_evidence", "location", "wikidata", "wikipedia", "wikimedia_commons", "image", "logo", "website", "route", "telecom", "communication", "communication:line", "telecom:medium", "submarine", "seamark:type", "seamark:harbour:category", "power", "generator:source", "plant:source", "industrial", "amenity", "aeroway", "railway", "highway", "man_made", "building", "internet_exchange", "status", "operational_status", "operational", "pipeline:status", "disused", "abandoned", "construction", "construction:state", "start", "end", "from", "to", "destination", "origin", "connects", "endpoints", "landing_points", "linked_facilities", "connected_facilities", "facility", "facilities", "capabilities", "launch_site", "launch_complex", "launch_complexes", "launchpad", "landing_facility", "landing_facilities", "reentry_facility", "disused:aeroway", "abandoned:aeroway", "construction:aeroway", "proposed:aeroway", "planned:aeroway", "training_facility", "training_facilities", "mission_control", "mission_control_centre", "production_site", "refinery", "storage_facility", "power_station", "length", "length_km", "capacity", "diameter", "pressure", "direction", "flow_direction", "fibre_pairs", "fiber_pairs", "technology", "country", "countries", "repairs", "repair", "repair_status", "repair_date", "outage", "outage_status", "services_carried", "commissioning_date", "commissioned", "opening_date", "closed", "rfs", "ready_for_service", "start_year", "pipeline_status", "feedstock", "feedstock_source", "source_of_supply", "product", "start_date", "end_date", "description", "description:en", "construction:company:en", "border_type", "crossing", "license") if tags.get(k)}
        status = tags.get("operational_status") or tags.get("pipeline:status") or tags.get("pipeline_status") or tags.get("status")
        if not status:
            operational = str(tags.get("operational") or "").strip().lower()
            if tags.get("construction") or tags.get("construction:state") or tags.get("construction:aeroway") or tags.get("construction:man_made") == "pipeline":
                status = "under_construction"
            elif tags.get("disused") == "yes" or tags.get("disused:aeroway") == "spaceport" or tags.get("disused:man_made") == "pipeline":
                status = "disused"
            elif tags.get("abandoned") == "yes" or tags.get("abandoned:aeroway") == "spaceport" or tags.get("abandoned:man_made") == "pipeline":
                status = "abandoned"
            elif tags.get("proposed:man_made") == "pipeline" or tags.get("proposed:aeroway") == "spaceport":
                status = "proposed"
            elif tags.get("planned:man_made") == "pipeline" or tags.get("planned:aeroway") == "spaceport":
                status = "planned"
            elif operational in {"no", "false", "0", "inactive", "closed", "out_of_service", "not_in_service"}:
                status = "out_of_service"
            elif operational in {"yes", "true", "1", "active", "operational", "operating", "in_service"}:
                status = "operational"
            else:
                status = "unknown"
        props["asset_status"] = str(status).strip().lower().replace(" ", "_")
        geom = osm_element_geometry(element)
        if not geom:
            continue
        props.update({"osm_type": element.get("type"), "osm_id": element.get("id"), "layer": layer, "source": "OpenStreetMap via Overpass", "source_url": "https://www.openstreetmap.org/copyright", "dataset": "OpenStreetMap", "licence": "Open Database License (ODbL) 1.0", "geometry_type": geom.get("type")})
        features.append({"type": "Feature", "geometry": geom, "properties": props})
    geojson = {"type": "FeatureCollection", "features": features}
    geojson_bytes = len(json.dumps(geojson, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    return {"status": "live", "source": "OpenStreetMap via Overpass",
            "source_url": "https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances",
            "retrieved_at": utc_now(), "layer": layer, "bbox": [west, south, east, north],
            "provider": meta.get("provider"), "provider_host": meta.get("provider_host"),
            "http_status": meta.get("http_status"), "content_type": meta.get("content_type"),
            "source_bytes": len(raw), "source_bytes_received": meta.get("source_bytes_received", len(raw)),
            "source_bytes_declared": meta.get("source_bytes_declared"), "source_bytes_exact": meta.get("source_bytes_exact", True),
            "geojson_bytes": geojson_bytes, "response_ms": meta.get("elapsed_ms"),
            "attempts": meta.get("attempts", 1), "retry_count": max(0, int(meta.get("attempts", 1)) - 1),
            "feature_count": len(features), "count": len(features), "empty_result": len(features) == 0,
            "geojson": geojson, "provider_errors": provider_errors,
            "coverage": "Mapped OpenStreetMap features in the requested bounds; completeness varies by location."}


# Coalesce concurrent requests for the same infrastructure layer and tile.
# This is process-local single-flight deduplication; it does not persist results
# or replace the browser's validated IndexedDB cache.
_INFRA_INFLIGHT_LOCK = threading.Lock()
_INFRA_INFLIGHT: dict[tuple[str, tuple[float, float, float, float]], Future] = {}


OURAIRPORTS_URL = "https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/airports.csv"
OURAIRPORTS_CACHE_PATH = DATA_DIR / "ourairports-airports.csv"
OURAIRPORTS_CACHE_LOCK = threading.Lock()
OURAIRPORTS_CACHE: dict[str, Any] = {"rows": None, "retrieved_at": None, "stale": False}


def _ourairports_rows(force: bool = False) -> tuple[list[dict[str, str]], str, bool]:
    with OURAIRPORTS_CACHE_LOCK:
        now = time.time()
        if not force and isinstance(OURAIRPORTS_CACHE.get("rows"), list) and now - float(OURAIRPORTS_CACHE.get("loaded_at") or 0) < 86400:
            return OURAIRPORTS_CACHE["rows"], str(OURAIRPORTS_CACHE.get("retrieved_at") or ""), bool(OURAIRPORTS_CACHE.get("stale"))
        raw = None
        stale = False
        if not force and OURAIRPORTS_CACHE_PATH.is_file() and now - OURAIRPORTS_CACHE_PATH.stat().st_mtime < 86400:
            raw = OURAIRPORTS_CACHE_PATH.read_bytes()
        else:
            try:
                raw = fetch_bytes(OURAIRPORTS_URL, timeout=60, accept="text/csv, text/plain;q=0.9, */*;q=0.8", max_bytes=40_000_000)
                temporary = OURAIRPORTS_CACHE_PATH.with_suffix(".csv.tmp")
                temporary.write_bytes(raw)
                temporary.replace(OURAIRPORTS_CACHE_PATH)
            except Exception:
                if OURAIRPORTS_CACHE_PATH.is_file() and OURAIRPORTS_CACHE_PATH.stat().st_size > 0:
                    raw = OURAIRPORTS_CACHE_PATH.read_bytes()
                    stale = True
                else:
                    raise
        text = raw.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames or not {"ident", "type", "latitude_deg", "longitude_deg"}.issubset(set(reader.fieldnames)):
            raise RuntimeError("OurAirports CSV did not contain the expected airport columns.")
        rows = list(reader)
        if not rows:
            raise RuntimeError("OurAirports CSV returned no airport records.")
        retrieved = datetime.fromtimestamp(OURAIRPORTS_CACHE_PATH.stat().st_mtime, timezone.utc).isoformat() if OURAIRPORTS_CACHE_PATH.exists() else utc_now()
        OURAIRPORTS_CACHE.update(rows=rows, loaded_at=now, retrieved_at=retrieved, stale=stale)
        return rows, retrieved, stale


def load_ourairports_airports(bbox: tuple[float, float, float, float]) -> dict[str, Any]:
    west, south, east, north = bbox
    rows, retrieved, stale = _ourairports_rows()
    allowed_types = {"large_airport", "medium_airport", "small_airport", "heliport", "seaplane_base", "closed", "balloonport", "gliderport", "ultralight"}
    features = []
    for row in rows:
        airport_type = str(row.get("type") or "").strip().lower()
        if airport_type not in allowed_types:
            continue
        try:
            lat = float(row.get("latitude_deg") or "")
            lon = float(row.get("longitude_deg") or "")
        except (TypeError, ValueError):
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180) or not (west <= lon <= east and south <= lat <= north):
            continue
        ident = str(row.get("ident") or "").strip()
        airport_id = str(row.get("id") or ident)
        name = str(row.get("name") or ident or "Unnamed airfield").strip()
        features.append({
            "type": "Feature",
            "id": "ourairports-" + airport_id,
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "key": "ourairports:" + airport_id,
                "kind": "infrastructure",
                "layer": "ports-airports",
                "iconKind": "airport",
                "name": name,
                "airport_type": airport_type,
                "identifier": ident,
                "iata_code": str(row.get("iata_code") or "").strip(),
                "gps_code": str(row.get("gps_code") or "").strip(),
                "local_code": str(row.get("local_code") or "").strip(),
                "municipality": str(row.get("municipality") or "").strip(),
                "country": str(row.get("iso_country") or "").strip(),
                "scheduled_service": str(row.get("scheduled_service") or "").strip(),
                "elevation_ft": str(row.get("elevation_ft") or "").strip(),
                "asset_status": "closed" if airport_type == "closed" else "unknown",
                "source": "OurAirports",
                "source_url": OURAIRPORTS_URL,
                "dataset": "OurAirports airports.csv",
                "dataset_date": retrieved,
                "licence": "Public domain",
                "source_status": "stale" if stale else "current",
            },
        })
    return {
        "status": "live",
        "source": "OurAirports",
        "source_url": "https://ourairports.com/data/",
        "licence": "Public domain",
        "retrieved_at": retrieved,
        "count": len(features),
        "feature_count": len(features),
        "features": features,
        "stale": stale,
        "coverage": "Worldwide airport and airfield points from the OurAirports daily public-domain CSV; records are community-maintained and have no accuracy guarantee.",
    }


def _merge_airport_sources(osm_result: dict[str, Any], bbox: tuple[float, float, float, float]) -> dict[str, Any]:
    if osm_result.get("status") == "split_required":
        return osm_result
    try:
        supplement = load_ourairports_airports(bbox)
    except Exception as exc:
        osm_result.setdefault("supplemental_errors", []).append("OurAirports: " + str(exc))
        return osm_result
    geojson = osm_result.get("geojson") if isinstance(osm_result.get("geojson"), dict) else {"type": "FeatureCollection", "features": []}
    features = list(geojson.get("features") or [])
    existing_codes = set()
    existing_names = set()
    for feature in features:
        props = feature.get("properties") or {}
        for key in ("icao", "icao_code", "ref:icao", "iata", "iata_code", "ref:iata", "gps_code", "local_code", "ref"):
            value = str(props.get(key) or "").strip().upper()
            if value:
                existing_codes.add(value)
        name = re.sub(r"[^a-z0-9]+", "", str(props.get("name") or "").lower())
        coords = (feature.get("geometry") or {}).get("coordinates") or []
        if name and len(coords) >= 2:
            try:
                existing_names.add((name, round(float(coords[1]), 2), round(float(coords[0]), 2)))
            except (TypeError, ValueError):
                pass
    added = 0
    for feature in supplement.get("features") or []:
        props = feature.get("properties") or {}
        codes = {str(props.get(key) or "").strip().upper() for key in ("identifier", "iata_code", "gps_code", "local_code") if str(props.get(key) or "").strip()}
        name = re.sub(r"[^a-z0-9]+", "", str(props.get("name") or "").lower())
        coords = (feature.get("geometry") or {}).get("coordinates") or []
        try:
            name_coord = (name, round(float(coords[1]), 2), round(float(coords[0]), 2))
        except (TypeError, ValueError):
            name_coord = None
        if codes.intersection(existing_codes) or (name_coord and name_coord in existing_names):
            continue
        features.append(feature)
        existing_codes.update(codes)
        if name_coord:
            existing_names.add(name_coord)
        added += 1
    geojson["features"] = features
    osm_result["geojson"] = geojson
    osm_result["feature_count"] = len(features)
    osm_result["count"] = len(features)
    osm_result["supplemental_source"] = "OurAirports"
    osm_result["supplemental_count"] = added
    osm_result["supplemental_retrieved_at"] = supplement.get("retrieved_at")
    osm_result["supplemental_stale"] = supplement.get("stale", False)
    if added or not features:
        osm_result["source"] = "OpenStreetMap via Overpass + OurAirports"
    if osm_result.get("status") in {"unavailable", "empty"} and supplement.get("features"):
        osm_result["status"] = "live"
        osm_result["source"] = "OurAirports (OpenStreetMap unavailable or empty)"
        osm_result["provider_errors"] = osm_result.get("provider_errors") or []
    osm_result["coverage"] = (osm_result.get("coverage") or "OpenStreetMap airport features") + " OurAirports public-domain airport points are added where no matching OpenStreetMap record is present."
    return osm_result


def _merge_spaceport_sources(osm_result: dict[str, Any], bbox: tuple[float, float, float, float]) -> dict[str, Any]:
    if osm_result.get("status") == "split_required":
        return osm_result
    try:
        supplement = spaceport_data.load_wikidata_spaceport_features(bbox, data_dir=DATA_DIR)
    except Exception as exc:
        osm_result.setdefault("supplemental_errors", []).append(
            "Wikidata spaceports: " + f"{type(exc).__name__}: {str(exc)[:220]}"
        )
        return osm_result
    geojson = osm_result.get("geojson") if isinstance(osm_result.get("geojson"), dict) else {
        "type": "FeatureCollection", "features": []
    }
    features = list(geojson.get("features") or [])
    existing_qids = {
        str((feature.get("properties") or {}).get("wikidata") or "").strip()
        for feature in features
    }
    existing_names = {
        re.sub(r"[^a-z0-9]+", "", str((feature.get("properties") or {}).get("name") or "").lower())
        for feature in features
    }
    added = 0
    for feature in supplement.get("geojson", {}).get("features", []):
        props = feature.get("properties") or {}
        qid = str(props.get("wikidata") or "").strip()
        name = re.sub(r"[^a-z0-9]+", "", str(props.get("name") or "").lower())
        if qid and qid in existing_qids:
            continue
        if name and name in existing_names:
            continue
        features.append(feature)
        if qid:
            existing_qids.add(qid)
        if name:
            existing_names.add(name)
        added += 1
    geojson["features"] = features
    osm_result["geojson"] = geojson
    osm_result["feature_count"] = len(features)
    osm_result["count"] = len(features)
    osm_result["wikidata_supplemental_count"] = added
    osm_result["wikidata_status"] = supplement.get("status")
    osm_result["wikidata_stale"] = bool(supplement.get("stale"))
    if added:
        osm_result["supplemental_source"] = "Wikidata Query Service (CC0)"
        osm_result["source"] = (
            "OpenStreetMap via Overpass + Wikidata Query Service"
            if osm_result.get("source") else "Wikidata Query Service (CC0)"
        )
        if osm_result.get("status") in {"unavailable", "empty"}:
            osm_result["status"] = "live" if not supplement.get("stale") else "stale"
            osm_result["provider_errors"] = osm_result.get("provider_errors") or []
    osm_result["coverage"] = (
        "OpenStreetMap spaceport/launch-site tags supplemented by coordinate-bearing Wikidata spaceport, "
        "launch-site and satellite-launch-centre records. Coverage depends on public-source completeness."
    )
    return osm_result



def _merge_nuclear_sources(osm_result: dict[str, Any], bbox: tuple[float, float, float, float]) -> dict[str, Any]:
    if osm_result.get("status") == "split_required":
        return osm_result
    try:
        supplement = energy_data.nuclear_plant_feature_collection(bbox, data_dir=DATA_DIR)
    except Exception as exc:
        osm_result.setdefault("supplemental_errors", []).append(
            "Wikidata nuclear power plants: " + f"{type(exc).__name__}: {str(exc)[:220]}"
        )
        return osm_result
    geojson = osm_result.get("geojson") if isinstance(osm_result.get("geojson"), dict) else {
        "type": "FeatureCollection", "features": []
    }
    features = list(geojson.get("features") or [])
    existing_qids = set()
    existing_names = set()
    for feature in features:
        props = feature.get("properties") or {}
        tags = props.get("tags") if isinstance(props.get("tags"), dict) else {}
        qid = str(props.get("wikidata") or tags.get("wikidata") or "").strip()
        name = re.sub(r"[^a-z0-9]+", "", str(props.get("name:en") or tags.get("name:en") or props.get("name") or tags.get("name") or "").lower())
        if qid:
            existing_qids.add(qid)
        if name:
            existing_names.add(name)
    added = 0
    for feature in supplement.get("features", []):
        props = feature.get("properties") or {}
        qid = str(props.get("wikidata") or "").strip()
        name = re.sub(r"[^a-z0-9]+", "", str(props.get("name:en") or props.get("name") or "").lower())
        if qid and qid in existing_qids:
            continue
        if name and name in existing_names:
            continue
        features.append(feature)
        if qid:
            existing_qids.add(qid)
        if name:
            existing_names.add(name)
        added += 1
    geojson["features"] = features
    osm_result["geojson"] = geojson
    osm_result["feature_count"] = len(features)
    osm_result["count"] = len(features)
    osm_result["wikidata_nuclear_supplemental_count"] = added
    osm_result["wikidata_nuclear_status"] = supplement.get("cache_status")
    osm_result["wikidata_nuclear_catalogue_count"] = supplement.get("catalogue_records")
    if added:
        osm_result["supplemental_source"] = "Wikidata Query Service (CC0)"
        osm_result["source"] = "OpenStreetMap via Overpass + Wikidata Query Service (CC0)"
        if osm_result.get("status") in {"unavailable", "empty"}:
            osm_result["status"] = "live"
            osm_result["provider_errors"] = osm_result.get("provider_errors") or []
    osm_result["coverage"] = (
        "OpenStreetMap nuclear power plant and generator tags supplemented by globally queried, "
        "English-labelled Wikidata nuclear power plant records. Coverage depends on public-source completeness."
    )
    return osm_result

def load_infrastructure(layer: str, bbox: tuple[float, float, float, float]) -> dict[str, Any]:
    key = (str(layer), tuple(round(float(value), 5) for value in bbox))
    with _INFRA_INFLIGHT_LOCK:
        future = _INFRA_INFLIGHT.get(key)
        owner = future is None
        if owner:
            future = Future()
            _INFRA_INFLIGHT[key] = future
    if not owner:
        return future.result()
    try:
        result = _load_infrastructure_uncached(layer, bbox)
        if layer == "ports-airports":
            result = _merge_airport_sources(result, bbox)
        elif layer == "ports-spaceports":
            result = _merge_spaceport_sources(result, bbox)
        elif layer == "energy-nuclear":
            result = _merge_nuclear_sources(result, bbox)
        future.set_result(result)
        return result
    except BaseException as exc:
        future.set_exception(exc)
        raise
    finally:
        with _INFRA_INFLIGHT_LOCK:
            if _INFRA_INFLIGHT.get(key) is future:
                del _INFRA_INFLIGHT[key]


SUPPLEMENT_KEYS = ("spaceports-wikidata", "airports-ourairports", "energy-nuclear-wikidata")
_SUPPLEMENT_LOCK = threading.Lock()


def acquire_supplement(dataset_id: str) -> dict[str, Any]:
    """Acquire one worldwide point dataset into the same SQLite store the master download uses."""
    if not _SUPPLEMENT_LOCK.acquire(blocking=False):
        return {"status": "busy", "error": "Another dataset is being acquired. Retry when it finishes."}
    try:
        worker = bulk_acquisition._worker
        if worker and worker.is_alive():
            return {"status": "busy", "error": "The full global acquisition is running and covers this dataset."}
        _id, _name, layer, source, loader = next(item for item in global_supplements() if item[0] == dataset_id)
        features = loader()
        if not features:
            return {"status": "error", "error": "The provider returned no records; existing data was kept."}
        written = global_data.upsert_global_features(layer, {"type": "FeatureCollection", "features": features},
                                                     source=source, data_dir=DATA_DIR, dataset_id=dataset_id)["written"]
        bulk_acquisition._set_sync_state(DATA_DIR, dataset_id, source=source, status="complete", error=None,
                                         record_count=written, last_success_at=utc_now())
        return {"status": "ok", "dataset": dataset_id, "records": written}
    finally:
        _SUPPLEMENT_LOCK.release()


# key: (pages, description, offline mode). "snapshot" is a downloadable local copy,
# "bundle" ships only inside the explicit global acquisition, "viewport" caches what
# is viewed, "live" has no offline archive.
# key: (pages, description, offline mode). Snapshot rows can be refreshed; bundle rows share the global OSM packet set.
DATASET_INFO = {
    "conflicts": (("overview", "events"), "Recent armed-conflict records (UCDP candidate snapshot).", "snapshot"),
    "eonet": (("overview", "events"), "NASA EONET natural-event observations.", "snapshot"),
    "orbital": (("overview",), "Orbital elements for stations, spacecraft and satellite groups.", "snapshot"),
    "spaceports-wikidata": (("overview",), "Worldwide spaceports and launch sites (Wikidata).", "snapshot"),
    "airports-ourairports": (("overview",), "Worldwide airports and airfields (OurAirports).", "snapshot"),
    "energy-nuclear-wikidata": (("overview",), "Nuclear power plants recorded in Wikidata; source coverage is incomplete.", "snapshot"),
    "empire-package": (("empire",), "One indivisible historical polity package: boundaries, timeline, polity index, briefs, capitals and licence-verified heraldry.", "snapshot"),
    "naval-assets": (("data",), "Historical naval vessel identities, documented formations and delayed public position observations; no global live tracking feed.", "snapshot"),
    "osm-infrastructure": ((), "Aggregate status for the shared whole-globe OpenStreetMap infrastructure package.", "bundle"),
    "osm-data-centres": (("overview",), "Data centres from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-solar": (("overview",), "Solar generation facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-wind": (("overview",), "Wind generation facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-hydro": (("overview",), "Hydroelectric facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-bioenergy": (("overview",), "Biomass and biogas generation facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-geothermal": (("overview",), "Geothermal generation facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-oil": (("overview",), "Oil-fired generation facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-gas": (("overview",), "Gas-fired generation facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-coal": (("overview",), "Coal-fired generation facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-nuclear": (("overview",), "Nuclear generation facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together. Wikidata supplement is listed separately.", "bundle"),
    "osm-energy-pipelines": (("overview",), "Energy pipelines from the shared global OpenStreetMap package; non-energy contents are excluded and all OSM layers are imported together.", "bundle"),
    "osm-energy-refineries": (("overview",), "Refineries from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-substations": (("overview",), "Electrical substations from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-lng": (("overview",), "LNG terminals from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-energy-storage": (("overview",), "Energy storage facilities from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-ports-seaports": (("overview",), "Sea ports and major harbours from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-ports-airports": (("overview",), "Airports and airfields from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-ports-border-crossings": (("overview",), "Land border crossings from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "osm-ports-spaceports": (("overview",), "Spaceport features from the shared global OpenStreetMap package; all OSM infrastructure layers are imported together.", "bundle"),
    "ourairports": (("overview",), "Source airport list (CSV).", "snapshot"),
    "commodities": (("commodities",), "Daily commodity price observations (EIA).", "snapshot"),
    "owid-co2": (("statistics",), "CO2 per-capita series by country.", "snapshot"),
    "empire": (("empire",), "Historical details and boundaries already viewed.", "viewport"),
    "empire-tiles": (("empire",), "Historical map tiles, cached as viewed.", "viewport"),
    "spaceport-logos": (("overview",), "Verified operator logos already looked up.", "viewport"),
    "browser-map-tiles": (("overview",), "Basemap, terrain and overlay tiles, cached as viewed or by Sync Now.", "viewport"),
    "browser-infrastructure": (("overview",), "Infrastructure tiles for areas already viewed.", "viewport"),
    "weather": (("overview", "events"), "Point forecasts from Open-Meteo; live queries, not a global offline archive.", "live"),
    "weather-alerts": (("overview", "events"), "Current official weather alerts; live feed, not a complete historical archive.", "live"),
    "earthquakes": (("overview", "events"), "Current and recent USGS earthquake observations; feed coverage is time-bounded.", "live"),
    "aircraft": (("overview",), "Aircraft observations queried on demand; not bulk-downloaded.", "live"),
    "news": (("news",), "GDELT news search results; retrieved on demand and not a static offline archive.", "live"),
    "currency": (("finances",), "Foreign-exchange reference rates; retrieved from live/public rate sources.", "live"),
    "crypto-markets": (("finances",), "Exchange-specific cryptocurrency market observations; live data.", "live"),
}

# OSM logical layers share one physical set of Geofabrik PBF packets. Their estimates
# are therefore the same shared packet cost, not independent/additive layer sizes.
DATASET_LAYER = {
    "osm-data-centres": "comms-data-centres",
    "osm-energy-solar": "energy-solar", "osm-energy-wind": "energy-wind", "osm-energy-hydro": "energy-hydro",
    "osm-energy-bioenergy": "energy-bioenergy", "osm-energy-geothermal": "energy-geothermal",
    "osm-energy-oil": "energy-oil", "osm-energy-gas": "energy-gas", "osm-energy-coal": "energy-coal",
    "osm-energy-nuclear": "energy-nuclear", "osm-energy-pipelines": "energy-pipelines",
    "osm-energy-refineries": "energy-refineries", "osm-energy-substations": "energy-substations",
    "osm-energy-lng": "energy-lng-terminals", "osm-energy-storage": "energy-storage-facilities",
    "osm-ports-seaports": "ports-seaports", "osm-ports-airports": "ports-airports",
    "osm-ports-border-crossings": "ports-border-crossings", "osm-ports-spaceports": "ports-spaceports",
}


def free_disk_bytes() -> int | None:
    target = DATA_DIR
    while not target.exists() and target != target.parent:
        target = target.parent
    try:
        return shutil.disk_usage(target).free
    except OSError:
        return None


def estimate_source_urls(key: str) -> list[str]:
    """Files a refresh of this dataset downloads. Empty means no measurable file."""
    fixed = {"ourairports": [OURAIRPORTS_URL], "airports-ourairports": [OURAIRPORTS_URL],
             "owid-co2": [OWID_CO2_DATA_URL], "conflicts": [UCDP_URL]}
    if key in fixed:
        return fixed[key]
    if key == "orbital":
        return [f"https://celestrak.org/NORAD/elements/gp.php?GROUP={group.upper()}&FORMAT=CSV" for group in
                ("stations", "starlink", "active", "weather", "communications", "navigation", "military", "science")]
    if key == "commodities":
        for url in EIA_BULK_MANIFESTS:
            try:
                raw = fetch_bytes(url, timeout=15, accept="application/json, text/plain, */*", max_bytes=5_000_000)
                files = _eia_bulk_urls_from_manifest(json.loads(raw.decode("utf-8-sig", errors="replace")))
                return [files[name] for name in EIA_COMMODITY_DATASETS if name in files]
            except Exception:
                continue
        raise RuntimeError("The EIA file list could not be read.")
    return []


def estimate_dataset_size(key: str) -> dict[str, Any]:
    if key == "empire-package":
        return {"key": key, "status": "unavailable", "reason": "The providers do not publish a reliable total package size; acquisition progress is reported by completed tasks and measured bytes."}
    if key == "naval-assets":
        return {"key": key, "status": "unavailable", "reason": "No single approved global naval bulk dataset exists; local imported records are reported separately."}
    try:
        urls = estimate_source_urls(key)
    except Exception as exc:
        error = exc

        def unreachable(_url: str) -> int | None:
            raise error
        return size_estimates.estimate(key, [""], DATA_DIR, unreachable)
    return size_estimates.estimate(key, urls, DATA_DIR)


def describe_datasets(datasets: list[dict[str, Any]], plan: dict[str, Any] | None,
                      cache: dict[str, Any] | None = None, master: dict[str, Any] | None = None) -> None:
    cache = cache or {}
    master = master or {}
    records_by_layer = cache.get("records_by_layer") or {}
    plan_extracts = (plan or {}).get("extracts") or []
    master_rows = {str(row.get("id")): row for row in master.get("datasets", []) if isinstance(row, dict)}
    complete_ids = {key for key, row in master_rows.items() if row.get("status") == "complete"}
    extract_ids = {str(row.get("id")) for row in plan_extracts}
    all_packets_complete = bool(extract_ids) and extract_ids.issubset(complete_ids)
    remaining_bytes = sum(int(row.get("size_bytes") or 0) for row in plan_extracts
                          if str(row.get("id")) not in complete_ids)
    for item in datasets:
        pages, description, mode = DATASET_INFO.get(item["key"], ((), "", "viewport"))
        item.update(pages=list(pages), description=description, offline=mode)
        key = str(item.get("key") or "")
        if key.startswith("osm-"):
            level = "regional"
        elif mode == "viewport" or key in {"browser-map-tiles", "browser-infrastructure", "empire-tiles", "spaceport-logos"}:
            level = "local"
        else:
            level = "global"
        item["acquisition_level"] = level
        item["acquisition_level_label"] = {
            "global": "Level 1 · Global overview",
            "regional": "Level 2 · Regional / continental",
            "local": "Level 3 · Local / high detail",
        }[level]
        layer = DATASET_LAYER.get(item["key"])
        if layer:
            local_records = int(records_by_layer.get(layer) or 0)
            item["layer"] = layer
            item["local_record_count"] = local_records
            item["status"] = "cached" if all_packets_complete else "partial_cached" if local_records else "not_cached"
            item["estimate_bytes"] = remaining_bytes if plan_extracts else None
            item["estimate_scope"] = "shared"
            item["estimate_basis"] = ("remaining global Geofabrik packets; shared by all OSM infrastructure layers and not additive"
                                       if plan_extracts else "global packet preflight has not been measured")
            continue
        if item["key"] == "empire-package":
            item["estimate_bytes"] = None
            item["estimate_basis"] = "Expected total download size is not published by the providers; local package size is shown separately and progress is task-based."
            item["local_record_count"] = int(item.get("record_count") or 0)
            continue
        if item["key"] == "naval-assets":
            item["estimate_bytes"] = None
            item["estimate_basis"] = "No single approved global naval bulk dataset is available; imported local records are shown separately."
            item["local_record_count"] = int(item.get("record_count") or 0)
            continue
        cached_bytes = item.get("bytes") if item.get("status") == "cached" else None
        item["estimate_bytes"] = cached_bytes or None
        item["estimate_basis"] = "size of the current local copy" if cached_bytes else "not published by the source"


def global_supplements() -> list:
    """Small worldwide point datasets acquired alongside the regional extracts."""
    world = (-180.0, -90.0, 180.0, 90.0)

    def spaceports() -> list:
        result = spaceport_data.load_wikidata_spaceport_features(world, data_dir=DATA_DIR)
        features = (result.get("geojson") or {}).get("features") or []
        for feature in features:
            feature["properties"].update(layer="ports-spaceports", source_id=feature["properties"]["wikidata"])
        return features

    def airports() -> list:
        features = load_ourairports_airports(world)["features"]
        for feature in features:
            feature["properties"]["source_id"] = feature["properties"]["key"]
        return features

    def nuclear_plants() -> list:
        collection = energy_data.nuclear_plant_feature_collection(world, data_dir=DATA_DIR)
        features = collection.get("features") or []
        for feature in features:
            feature["properties"].update(layer="energy-nuclear", source_id=feature["properties"]["wikidata"])
        return features

    return [("spaceports-wikidata", "Spaceports (Wikidata, worldwide)", "ports-spaceports", "Wikidata", spaceports),
            ("airports-ourairports", "Airports and airfields (OurAirports, worldwide)", "ports-airports", "OurAirports", airports),
            ("energy-nuclear-wikidata", "Nuclear power plants (Wikidata, worldwide)", "energy-nuclear", "Wikidata", nuclear_plants)]


def _rdap_service_for_domain(domain: str) -> list[str]:
    labels = domain.lower().split(".")
    try:
        bootstrap = fetch_json("https://data.iana.org/rdap/dns.json", timeout=20)
        tld = labels[-1]
        for service in bootstrap.get("services", []):
            if len(service) != 2: continue
            tlds, urls = service
            if tld in [str(x).lower() for x in tlds]:
                return [str(u).rstrip("/") for u in urls]
    except Exception:
        pass
    return []

def load_rdap(domain: str) -> dict[str, Any]:
    domain = domain.strip().lower().rstrip(".")
    if not re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", domain):
        raise ValueError("Enter a valid domain name, such as example.com.")
    candidates = [f"{base}/domain/{urllib.parse.quote(domain)}" for base in _rdap_service_for_domain(domain)]
    candidates += [f"https://rdap.org/domain/{urllib.parse.quote(domain)}"]
    data = None; errors = []
    for url in dict.fromkeys(candidates):
        try: data = fetch_json(url, timeout=25); break
        except Exception as exc: errors.append(f"{urllib.parse.urlparse(url).netloc}: {exc}")
    if data is None:
        raise RuntimeError("All discovered RDAP services failed: " + " | ".join(errors))
    events = [{"action": x.get("eventAction"), "date": x.get("eventDate")} for x in data.get("events", [])]
    nameservers = [x.get("ldhName") for x in data.get("nameservers", []) if x.get("ldhName")]
    nameserver_details = []
    for hostname in nameservers[:10]:
        try: addresses = sorted({r[4][0] for r in socket.getaddrinfo(hostname, None) if r[0] in (socket.AF_INET, socket.AF_INET6)})
        except Exception: addresses = []
        for ip in addresses[:2]:
            location = None
            try:
                geo = fetch_json("https://ipwho.is/" + urllib.parse.quote(ip), timeout=12)
                if geo.get("success"):
                    location = {"city": geo.get("city"), "region": geo.get("region"), "country": geo.get("country"), "latitude": (geo.get("latitude") or 0), "longitude": (geo.get("longitude") or 0), "asn": (geo.get("connection") or {}).get("asn"), "org": (geo.get("connection") or {}).get("org")}
            except Exception: pass
            nameserver_details.append({"hostname": hostname, "ip": ip, "location": location})
    entities = []
    for entity in data.get("entities", []):
        for role in entity.get("roles", []):
            if role in {"registrar", "technical", "abuse"}: entities.append({"role": role, "handle": entity.get("handle")})
    return {"status": "live", "source": "IANA RDAP bootstrap / authoritative registry", "retrieved_at": utc_now(), "domain": data.get("ldhName", domain), "handle": data.get("handle"), "status_codes": data.get("status", []), "events": events, "nameservers": nameservers, "nameserver_details": nameserver_details, "entities": entities, "links": data.get("links", []), "lookup_errors": errors}


UCDP_URL = "https://ucdp.uu.se/downloads/candidateged/GEDEvent_v26_0_11.csv"

def load_ucdp() -> dict[str, Any]:
    raw = fetch_bytes(UCDP_URL, timeout=60, accept="text/csv, */*", max_bytes=120_000_000)
    textdata = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(textdata))
    items = []
    for row in reader:
        def val(*names):
            for name in names:
                for key in row:
                    if key and key.lower() == name.lower():
                        return row[key]
            return None
        try:
            lat = float(val("latitude", "lat"))
            lon = float(val("longitude", "lon", "long"))
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                continue
        except (TypeError, ValueError):
            continue
        date = val("date_start", "date", "event_date") or ""
        country = val("country", "country_name") or ""
        event_code = val("type_of_violence", "event_type", "type") or ""
        event_type = {"1": "State-based conflict", "2": "Non-state conflict", "3": "One-sided violence"}.get(str(event_code), str(event_code) or "Conflict event")
        actor1 = val("side_a", "actor1", "actor_a") or ""
        actor2 = val("side_b", "actor2", "actor_b") or ""
        where = val("where_coordinates", "where", "location") or country or "Location not specified"
        items.append({"id": val("id", "relid", "event_id") or f"ucdp-{len(items)}", "title": f"{event_type} · {country}".strip(" ·"), "country": country, "event_type": event_type, "actor1": actor1, "actor2": actor2, "place": where, "date": date, "code_status": val("code_status") or "Candidate", "lat": lat, "lon": lon, "source": "UCDP Candidate Events Dataset", "kind": "conflict-event"})
    # Keep the interface responsive: recent events first, limited to the latest 18 months.
    cutoff = f"{datetime.now(timezone.utc).year - 1}-07-01"
    items = [x for x in items if x.get("date", "") >= cutoff]
    items.sort(key=lambda x: x.get("date", ""), reverse=True)
    return {"status": "live", "source": "UCDP Candidate Events Dataset v26.0.11 (November 2026)", "source_url": "https://ucdp.uu.se/downloads/index.html", "retrieved_at": utc_now(), "count": len(items), "items": items, "coverage": "Georeferenced candidate events for the latest reporting period. Candidate records are provisional and should not be treated as final verified UCDP GED records.", "dataset_version": "26.0.11"}


def cached_special_file() -> dict[str, Any]:
    # cache wrapper keeps the first dataset download for 24 hours in memory; also
    # store parsed output on disk to avoid downloading a large CSV on each restart.
    path = DATA_DIR / "ucdp_candidate_cache.json"
    if path.exists() and time.time() - path.stat().st_mtime < 86400:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    result = load_ucdp()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return result


def db_connect():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db_connect() as con:
        con.execute("CREATE TABLE IF NOT EXISTS cases (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL)")
        con.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, case_id INTEGER NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL, FOREIGN KEY(case_id) REFERENCES cases(id) ON DELETE CASCADE)")
        con.execute("CREATE TABLE IF NOT EXISTS saved_domain_queries (id INTEGER PRIMARY KEY AUTOINCREMENT, domain TEXT NOT NULL, label TEXT NOT NULL DEFAULT '', payload_json TEXT NOT NULL, saved_at TEXT NOT NULL, UNIQUE(domain, payload_json))")


init_db()
global_data.initialize_global_cache(DATA_DIR)


def redact_diagnostic_text(value: Any) -> str:
    text = str(value or "")[:3000]
    text = re.sub(r"(?i)(authorization|access[_-]?token|refresh[_-]?token|api[_-]?key|password|secret)(\s*[:=]\s*)[^\s,;]+", r"\1\2[REDACTED]", text)
    text = re.sub(r"\?[^\s]+", "?[query redacted]", text)
    return text


def append_local_log(level: str, message: Any, source: str = "server") -> None:
    line = f"[{utc_now()}] [{str(level).upper()[:12]}] [{source[:24]}] {redact_diagnostic_text(message)}\n"
    try:
        with LOG_LOCK:
            with LOG_PATH.open("a", encoding="utf-8") as handle:
                handle.write(line)
    except OSError:
        pass


class Handler(BaseHTTPRequestHandler):
    server_version = "ContextLocal/1.3.1"

    def log_message(self, fmt: str, *args):
        append_local_log("INFO", f"{self.address_string()} {fmt % args}", "http")

    def send_json(self, payload: Any, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self, max_bytes: int = 200_000):
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length < 0 or length > max_bytes:
            raise ValueError("Request body exceeds the permitted size.")
        return json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        try:
            if path == "/api/spaceport/logos":
                result = spaceport_data.load_spaceport_entity_logos(
                    (qs.get("owner_qid") or [None])[0],
                    (qs.get("operator_qid") or [None])[0],
                    data_dir=DATA_DIR,
                    controller_qid=(qs.get("controller_qid") or [None])[0],
                )
                self.send_json(result); return
            if path == "/api/geocode/reverse":
                lat = float((qs.get("lat") or [""])[0])
                lon = float((qs.get("lon") or [""])[0])
                zoom = int((qs.get("zoom") or ["10"])[0])
                self.send_json(geocoding.reverse_lookup(lat, lon, zoom)); return
            if path == "/api/geocode/search":
                address = (qs.get("q") or [""])[0]
                self.send_json(geocoding.search_address(address)); return
            if path == "/api/empire/details":
                try:
                    osm_id = int((qs.get("osm_id") or ["0"])[0])
                    year = int((qs.get("year") or ["1991"])[0])
                    name = (qs.get("name") or [None])[0]
                    result = empire_data.load_empire_details(osm_id, year, name=name, commons_verifier=empire_data.verify_commons_emblem, wikipedia_fetcher=empire_data.fetch_wikipedia_summary)
                    self.send_json(result); return
                except ValueError as exc:
                    self.send_json({"status": "error", "error": str(exc)}, 400); return
                except Exception as exc:
                    self.send_json({"status": "unavailable", "error": f"Historical metadata lookup failed: {type(exc).__name__}: {str(exc)[:240]}", "osm_id": (qs.get("osm_id") or [None])[0], "year": (qs.get("year") or ["1991"])[0]}, 502); return
            if path == "/api/empire/wikidata-details":
                try:
                    qid = (qs.get("qid") or [""])[0]
                    year = int((qs.get("year") or ["1991"])[0])
                    result = empire_data.load_wikidata_polity_details(qid, year, commons_verifier=empire_data.verify_commons_emblem, wikipedia_fetcher=empire_data.fetch_wikipedia_summary)
                    self.send_json(result); return
                except ValueError as exc:
                    self.send_json({"status": "error", "error": str(exc)}, 400); return
                except Exception as exc:
                    self.send_json({"status": "unavailable", "error": f"Wikidata polity lookup failed: {type(exc).__name__}: {str(exc)[:240]}", "qid": (qs.get("qid") or [None])[0], "year": (qs.get("year") or ["1991"])[0]}, 502); return
            if path.startswith("/api/empire/package/heraldry/"):
                relative = urllib.parse.unquote(path[len("/api/empire/package/heraldry/"):])
                base = (empire_package.root(DATA_DIR) / "heraldry").resolve()
                target = (base / relative).resolve()
                if base not in target.parents or not target.is_file():
                    self.send_json({"status": "unavailable", "error": "Stored heraldry asset not found."}, 404); return
                payload = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(str(target))[0] or "application/octet-stream")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Cache-Control", "private, max-age=86400")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(payload)
                return
            if path == "/api/empire/package":
                self.send_json(empire_package.status(DATA_DIR)); return
            if path == "/api/naval/status":
                self.send_json(naval_assets.status(DATA_DIR)); return
            if path == "/api/naval/catalogue":
                self.send_json(naval_assets.catalogue(DATA_DIR, (qs.get("query") or qs.get("q") or [None])[0])); return
            if path == "/api/naval/assets":
                raw_bbox = (qs.get("bbox") or [""])[0]
                bbox = None
                if raw_bbox:
                    values = [float(value) for value in raw_bbox.split(",")]
                    if len(values) != 4:
                        self.send_json({"status": "error", "error": "bbox must contain west,south,east,north"}, 400); return
                    bbox = tuple(values)
                raw_types = (qs.get("types") or [""])[0]
                enabled_types = {value for value in raw_types.split(",") if value}
                self.send_json(naval_assets.geojson(DATA_DIR, bbox, enabled_types)); return
            if path == "/api/empire/cliopatria-timeline":
                self.send_json(empire_data.load_cliopatria_timeline(DATA_DIR)); return
            if path == "/api/empire/polity-styles":
                qids = (qs.get("qids") or [""])[0].split(",")
                self.send_json(empire_data.load_polity_styles(qids, int((qs.get("year") or ["1991"])[0]), DATA_DIR)); return
            if path == "/api/empire/cliopatria":
                try:
                    year = int((qs.get("year") or ["1991"])[0])
                    raw_bbox = (qs.get("bbox") or [""])[0].split(",")
                    if len(raw_bbox) != 4:
                        raise ValueError("A west,south,east,north viewport is required.")
                    bbox = tuple(float(value) for value in raw_bbox)
                    self.send_json(empire_data.load_cliopatria_polities(year, bbox)); return
                except ValueError as exc:
                    self.send_json({"status": "error", "error": str(exc)}, 400); return
                except Exception as exc:
                    self.send_json({"status": "unavailable", "error": f"Cliopatria fallback unavailable: {type(exc).__name__}: {str(exc)[:240]}"}, 502); return
            if path == "/api/offline-manager/refresh":
                dataset = (qs.get("dataset") or [""])[0]
                if dataset in SUPPLEMENT_KEYS:
                    result = acquire_supplement(dataset)
                    self.send_json(result, 200 if result["status"] == "ok" else 409 if result["status"] == "busy" else 502); return
                if dataset == "ourairports":
                    rows, retrieved, stale = _ourairports_rows(force=True)
                    size = OURAIRPORTS_CACHE_PATH.stat().st_size if OURAIRPORTS_CACHE_PATH.is_file() else 0
                    self.send_json({"status": "ok", "dataset": dataset, "records": len(rows), "bytes": size,
                                    "retrieved_at": retrieved, "stale": stale, "source": OURAIRPORTS_URL}); return
                if dataset == "owid-co2":
                    raw, cache_status = _load_owid_co2_csv(force=True)
                    self.send_json({"status": "ok", "dataset": dataset, "bytes": len(raw),
                                    "cache": cache_status, "source": OWID_CO2_SOURCE_URL}); return
                self.send_json({"status": "error", "error": "Unsupported offline refresh adapter."}, 400); return
            if path == "/api/offline-manager/estimate":
                key = (qs.get("key") or [""])[0]
                if not key:
                    self.send_json({"estimates": size_estimates.load(DATA_DIR), "free_bytes": free_disk_bytes()}); return
                self.send_json(estimate_dataset_size(key)); return
            if path == "/api/offline-manager/status":
                specs = [
                    ("ourairports", "OurAirports airports / airfields", "ourairports-airports.csv", "OurAirports public-domain CSV", "/api/offline-manager/refresh?dataset=ourairports"),
                    ("commodities", "EIA daily commodity observations", "daily_commodities.json", "EIA public bulk datasets", "/api/commodities?refresh=1"),
                    ("conflicts", "UCDP candidate conflict snapshot", "ucdp_candidate_cache.json", "UCDP candidate dataset", "/api/conflicts"),
                    ("owid-co2", "OWID CO2 per-capita series", "owid-co2-per-capita.csv", "Our World in Data", "/api/offline-manager/refresh?dataset=owid-co2"),
                    ("eonet", "NASA EONET natural events", "natural-events-cache.json", "NASA EONET", "/api/natural-events"),
                ]
                datasets = []
                for key, label, filename, provider, action in specs:
                    target = DATA_DIR / filename
                    exists = target.is_file()
                    stat = target.stat() if exists else None
                    datasets.append({
                        "key": key, "label": label, "provider": provider, "action": action,
                        "status": "cached" if exists else "not_cached",
                        "bytes": stat.st_size if stat else 0,
                        "modified_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat() if stat else None,
                        "age_seconds": max(0, int(time.time() - stat.st_mtime)) if stat else None,
                    })
                orbital_bytes = 0
                orbital_count = 0
                orbital_latest = 0.0
                if CELESTRAK_CACHE_DIR.is_dir():
                    for cached_file in CELESTRAK_CACHE_DIR.glob("*.json"):
                        try:
                            cached_stat = cached_file.stat()
                            orbital_bytes += cached_stat.st_size
                            orbital_count += 1
                            orbital_latest = max(orbital_latest, cached_stat.st_mtime)
                        except OSError:
                            continue
                datasets.append({
                    "key": "orbital", "label": "CelesTrak orbital catalogues", "provider": "CelesTrak public OMM catalogues",
                    "action": None, "actions": ["/api/satellites?group=stations", "/api/satellites?group=starlink",
                    "/api/satellites?group=active", "/api/satellites?group=weather", "/api/satellites?group=communications",
                    "/api/satellites?group=navigation", "/api/satellites?group=military", "/api/satellites?group=science"],
                    "status": "cached" if orbital_count >= 8 else "partial" if orbital_count else "not_cached",
                    "cached_groups": sorted(p.stem for p in CELESTRAK_CACHE_DIR.glob("*.json")) if CELESTRAK_CACHE_DIR.is_dir() else [],
                    "bytes": orbital_bytes, "modified_at": datetime.fromtimestamp(orbital_latest, timezone.utc).isoformat() if orbital_latest else None,
                    "age_seconds": max(0, int(time.time() - orbital_latest)) if orbital_latest else None, "cached_files": orbital_count,
                })
                cache = global_data.global_cache_status(DATA_DIR)
                acquisition = bulk_acquisition.read_state(DATA_DIR)
                master_acquisition = global_master.status(DATA_DIR)
                datasets.insert(0, {
                    "key": "osm-infrastructure", "label": "OpenStreetMap infrastructure · shared global package", "provider": "Geofabrik / OpenStreetMap",
                    "action": None, "status": master_acquisition.get("status", "not_started"),
                    "bytes": int(cache.get("database_bytes") or 0), "record_count": int(cache.get("record_count") or 0),
                    "modified_at": None, "age_seconds": None,
                    "download_started": bool(master_acquisition.get("status") == "running"),
                    "acquisition": master_acquisition,
                })
                for key, label in [
                    ("osm-data-centres", "Data Centres"),
                    ("osm-energy-solar", "Energy · Solar"), ("osm-energy-wind", "Energy · Wind"),
                    ("osm-energy-hydro", "Energy · Hydro"), ("osm-energy-bioenergy", "Energy · Biomass / Biogas"),
                    ("osm-energy-geothermal", "Energy · Geothermal"), ("osm-energy-oil", "Energy · Oil"),
                    ("osm-energy-gas", "Energy · Gas"), ("osm-energy-coal", "Energy · Coal"),
                    ("osm-energy-nuclear", "Energy · Nuclear"), ("osm-energy-pipelines", "Energy transfer · Pipelines"),
                    ("osm-energy-refineries", "Energy transfer · Refineries"), ("osm-energy-substations", "Energy transfer · Substations"),
                    ("osm-energy-lng", "Energy transfer · LNG terminals"), ("osm-energy-storage", "Energy transfer · Storage facilities"),
                    ("osm-ports-seaports", "Ports · Sea ports / major harbours"), ("osm-ports-airports", "Ports · Airports / airfields"),
                    ("osm-ports-border-crossings", "Ports · Land border crossings"), ("osm-ports-spaceports", "Ports · Spaceports"),
                ]:
                    datasets.append({"key": key, "label": label, "provider": "Shared Geofabrik / OpenStreetMap global packet set",
                                     "status": "not_cached", "bytes": 0, "record_count": 0, "modified_at": None})
                for key, label, folder_name, provider in [
                    ("empire", "Historical Empire details", "empire", "OpenHistoricalMap / Wikidata"),
                    ("spaceport-logos", "Spaceport entity logos and attribution", "spaceport-logos", "Wikidata / Wikimedia Commons"),
                ]:
                    folder = DATA_DIR / folder_name
                    folder_files = [item for item in folder.rglob("*") if item.is_file() and not (key == "empire" and "package" in item.relative_to(folder).parts)] if folder.is_dir() else []
                    folder_stats = []
                    for item in folder_files:
                        try:
                            folder_stats.append(item.stat())
                        except OSError:
                            continue
                    size = sum(item.st_size for item in folder_stats)
                    count = len(folder_stats)
                    latest = max((item.st_mtime for item in folder_stats), default=0.0)
                    datasets.append({"key": key, "label": label, "provider": provider, "action": None,
                        "status": "cached" if count else "not_cached", "bytes": size, "cached_files": count,
                        "modified_at": datetime.fromtimestamp(latest, timezone.utc).isoformat() if latest else None,
                        "age_seconds": max(0, int(time.time() - latest)) if latest else None})
                empire_package_status = empire_package.status(DATA_DIR)
                empire_package_root = empire_package.root(DATA_DIR)
                empire_package_files = [item for item in empire_package_root.rglob("*") if item.is_file()] if empire_package_root.is_dir() else []
                empire_package_latest = max((item.stat().st_mtime for item in empire_package_files), default=0.0)
                datasets.append({"key": "empire-package", "label": empire_package_status["name"],
                    "provider": "Cliopatria / Wikidata / Wikipedia / Wikimedia Commons",
                    "action": "/api/empire/package/start",
                    "status": "cached" if empire_package_status.get("complete") else "partial_cached" if empire_package_status.get("local_bytes") else "not_cached",
                    "bytes": int(empire_package_status.get("local_bytes") or 0),
                    "record_count": int(empire_package_status.get("polity_count") or 0),
                    "cached_files": len(empire_package_files),
                    "modified_at": datetime.fromtimestamp(empire_package_latest, timezone.utc).isoformat() if empire_package_latest else None,
                    "age_seconds": max(0, int(time.time() - empire_package_latest)) if empire_package_latest else None,
                    "acquisition": empire_package_status})
                naval_status = naval_assets.status(DATA_DIR)
                naval_root = DATA_DIR / "naval"
                naval_files = [item for item in naval_root.rglob("*") if item.is_file()] if naval_root.is_dir() else []
                naval_latest = max((item.stat().st_mtime for item in naval_files), default=0.0)
                datasets.append({"key": "naval-assets", "label": "Naval Assets – verified historical catalogue",
                    "provider": "U.S. Naval Vessel Register / NOAA AccessAIS / official national registers",
                    "action": None, "status": "partial_cached" if naval_status.get("record_count") else "not_cached",
                    "bytes": sum(item.stat().st_size for item in naval_files),
                    "record_count": int(naval_status.get("record_count") or 0),
                    "position_count": int(naval_status.get("position_count") or 0),
                    "cached_files": len(naval_files),
                    "modified_at": datetime.fromtimestamp(naval_latest, timezone.utc).isoformat() if naval_latest else None,
                    "age_seconds": max(0, int(time.time() - naval_latest)) if naval_latest else None,
                    "acquisition": naval_status})
                datasets.append({"key": "empire-tiles", "label": "Historical Empire map tiles", "provider": "OpenHistoricalMap",
                    "action": None, "status": "viewport_cache", "bytes": 0, "modified_at": None, "age_seconds": None})
                sync = {row["dataset_id"]: row for row in cache.get("sync_state", [])}
                for key, label, _layer, source, _loader in global_supplements():
                    row = sync.get(key) or {}
                    done = row.get("status") == "complete"
                    datasets.append({"key": key, "label": label, "provider": source,
                        "action": "/api/offline-manager/refresh?dataset=" + key,
                        "status": "cached" if done else "not_cached", "bytes": 0,
                        "record_count": int(row.get("record_count") or 0), "modified_at": row.get("last_success_at")})
                for key, label, provider in [
                    ("weather", "Weather forecasts", "Open-Meteo"),
                    ("weather-alerts", "Weather alerts", "Official alert feeds"),
                    ("earthquakes", "Earthquakes", "USGS"),
                    ("aircraft", "Aircraft observations", "ADS-B provider queried on demand"),
                    ("news", "News search", "GDELT"),
                    ("currency", "Currency reference rates", "Public FX sources"),
                    ("crypto-markets", "Cryptocurrency markets", "Public exchange feeds"),
                ]:
                    datasets.append({"key": key, "label": label, "provider": provider,
                                    "status": "live_only", "bytes": 0, "modified_at": None, "age_seconds": None})
                describe_datasets(datasets, master_acquisition.get("plan"), cache, master_acquisition)
                self.send_json({"status": "ok", "retrieved_at": utc_now(), "datasets": datasets,
                                "database": cache, "acquisition": acquisition, "master_acquisition": master_acquisition,
                                "notes": ["Live feeds are not complete offline archives.", "Refreshing a source creates or updates its supported local snapshot; it does not download a full historical archive.", "OpenStreetMap PBF acquisition remains a separate explicit size/disk preflight and confirmation."]}); return
            if path == "/api/global-data/master/status":
                self.send_json(global_master.status(DATA_DIR)); return
            if path == "/api/global-data/status":
                preflight = global_data.read_preflight()
                cache = global_data.global_cache_status(DATA_DIR)
                acquisition = bulk_acquisition.read_state(DATA_DIR)
                cache["bulk_download_started"] = bool(acquisition.get("download_active"))
                cache["bulk_acquisition_status"] = acquisition.get("status", "not_started")
                self.send_json({"status": "ok", "preflight": preflight, "cache": cache, "acquisition": acquisition, "download_started": bool(acquisition.get("download_started"))}); return
            if path == "/api/global-data/catalog":
                try:
                    self.send_json(bulk_acquisition.list_extracts()); return
                except Exception as exc:
                    self.send_json({"status": "unavailable", "error": f"Geofabrik catalogue unavailable: {type(exc).__name__}: {str(exc)[:240]}", "download_started": False}, 502); return
            if path == "/api/global-data/acquisition":
                self.send_json(bulk_acquisition.read_state(DATA_DIR)); return
            if path == "/api/global-data/features":
                raw_layers = (qs.get("layers") or qs.get("layer") or [""])[0]
                raw_bbox = str((qs.get("bbox") or [""])[0])
                try:
                    bbox = tuple(float(value) for value in raw_bbox.split(","))
                    if len(bbox) != 4:
                        raise ValueError("bbox must contain west,south,east,north")
                    limit = min(20000, max(1, int((qs.get("limit") or ["5000"])[0])))
                    layers = [value for value in str(raw_layers).split(",") if value]
                    if not layers:
                        raise ValueError("At least one approved cache layer is required")
                    results = {layer: global_data.query_global_features(layer, bbox, limit=limit, data_dir=DATA_DIR) for layer in layers[:24]}
                    self.send_json({"status": "ok", "source": "local-global-cache", "layers": results, "download_started": False}); return
                except ValueError as exc:
                    self.send_json({"status": "error", "error": str(exc)}, 400); return
            if path == "/api/diagnostics/logs":
                limit = min(500, max(1, int(qs.get("limit", ["200"])[0])))
                try:
                    lines = LOG_PATH.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]
                except OSError:
                    lines = []
                self.send_json({"status": "ok", "retrieved_at": utc_now(), "count": len(lines), "lines": lines}); return
            if path == "/api/health":
                self.send_json({"status": "ok", "app": "Context", "version": "1.3.1", "time": utc_now()}); return
            if path == "/api/sources":
                self.send_json({"status": "ok", "count": len(SOURCES), "items": SOURCES}); return
            if path == "/api/infrastructure-imports":
                folder = DATA_DIR / "infrastructure-imports"
                items = []
                if folder.is_dir():
                    for metadata_path in sorted(folder.glob("*.meta.json")):
                        try:
                            item = json.loads(metadata_path.read_text(encoding="utf-8"))
                            if (folder / (str(item.get("layer", "")) + ".geojson")).is_file():
                                items.append(item)
                        except (OSError, ValueError, TypeError):
                            continue
                self.send_json({"status": "ok", "count": len(items), "items": items}); return
            if path == "/api/infrastructure-import":
                layer = (qs.get("layer") or [""])[0]
                allowed = {
                    "ports-airports", "ports-seaports", "ports-border-crossings", "ports-spaceports",
                    "energy-wind", "energy-solar", "energy-hydro", "energy-bioenergy", "energy-geothermal",
                    "energy-oil", "energy-gas", "energy-coal", "energy-nuclear",
                    "energy-pipelines", "energy-refineries", "energy-substations", "energy-lng-terminals", "energy-storage-facilities",
                    "comms-data-centres"
                }
                if layer not in allowed:
                    self.send_json({"status": "error", "error": "Unknown infrastructure layer."}, 400); return
                folder = DATA_DIR / "infrastructure-imports"
                data_path = folder / (layer + ".geojson")
                metadata_path = folder / (layer + ".meta.json")
                if not data_path.is_file() or not metadata_path.is_file():
                    self.send_json({"status": "empty", "layer": layer, "geojson": {"type": "FeatureCollection", "features": []}}); return
                geojson = json.loads(data_path.read_text(encoding="utf-8"))
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                self.send_json({"status": "ok", "layer": layer, "geojson": geojson, "metadata": metadata}); return
            if path == "/api/earthquakes":
                self.send_json(cached("earthquakes", 300, load_earthquakes)); return
            if path == "/api/natural-events":
                self.send_json(load_natural_events_cached()); return
            if path == "/api/weather-alerts":
                self.send_json(cached("weather-alerts", 300, load_weather_alerts)); return
            if path == "/api/countries":
                self.send_json(cached("wb-countries", 86400, load_worldbank_countries)); return
            if path == "/api/operational-counters/energy":
                self.send_json(cached("operational-energy-counters", 86400, load_operational_energy_counters)); return
            if path == "/api/indicators":
                code = (qs.get("country") or ["WLD"])[0].upper()
                self.send_json(cached(f"wb-{code}", 21600, lambda: load_wb_indicators(code))); return
            if path == "/api/weather":
                lat = float((qs.get("lat") or ["0"])[0]); lon = float((qs.get("lon") or ["0"])[0])
                key = f"weather-{round(lat,2)}-{round(lon,2)}"
                self.send_json(cached(key, 1800, lambda: load_weather(lat, lon))); return
            if path == "/api/news":
                q = (qs.get("q") or ["world"])[0]
                window = (qs.get("window") or ["3d"])[0]
                window = window if window in {"1d", "3d", "7d"} else "3d"
                key = "gdelt-" + re.sub(r"[^a-zA-Z0-9_-]", "", q.lower())[:60] + "-" + window
                self.send_json(cached(key, 600, lambda: load_gdelt(q, window))); return
            if path == "/api/news-rss":
                q = (qs.get("q") or ["world"])[0]
                window = (qs.get("window") or ["3d"])[0]
                self.send_json(cached("rss-" + re.sub(r"[^a-zA-Z0-9_-]", "", q.lower())[:60] + "-" + window, 900, lambda: load_publisher_rss(q, window))); return
            if path == "/api/aircraft":
                lat = float((qs.get("lat") or ["0"])[0]); lon = float((qs.get("lon") or ["0"])[0]); radius = int((qs.get("radius") or ["100"])[0])
                # The client filters to military/unknown before persistence; do not disk-cache raw civilian observations here.
                self.send_json(load_aircraft(lat, lon, radius)); return
            if path == "/api/aircraft/registration":
                registration = (qs.get("registration") or [""])[0].strip().upper()
                if not re.fullmatch(r"[A-Z0-9-]{2,12}", registration):
                    self.send_json({"status": "error", "error": "Invalid aircraft registration / tail number.", "items": [], "count": 0}, 400); return
                key = "aircraft-registration-" + registration
                self.send_json(cached(key, 30, lambda: load_aircraft_registration(registration))); return
            if path == "/api/satellites":
                group = (qs.get("group") or ["stations"])[0]
                try:
                    payload = load_satellite_group(group)
                except ValueError as exc:
                    self.send_json({"status": "error", "group": group, "error": str(exc), "items": [], "count": 0}, 400); return
                except Exception as exc:
                    # Optional specialist groups fail independently; return structured partial status,
                    # not an HTTP 502 that makes the browser treat the entire catalogue as failed.
                    payload = {"status": "unavailable", "group": group, "source": "CelesTrak",
                               "retrieved_at": utc_now(), "count": 0, "items": [],
                               "error": str(exc), "retry_after_seconds": CELESTRAK_FAILURE_COOLDOWN_SECONDS}
                self.send_json(payload); return
            if path == "/api/crypto":
                self.send_json(cached("crypto-markets", 20, load_crypto_markets)); return
            if path == "/api/fx":
                base = (qs.get("base") or ["USD"])[0]
                self.send_json(cached("fx-" + base.upper(), 21600, lambda: load_fx(base))); return
            if path == "/api/fx-currencies":
                self.send_json(cached("fx-currencies", 86400, load_fx_currencies)); return
            if path == "/api/commodities":
                force = (qs.get("refresh") or ["0"])[0] == "1"
                self.send_json(load_commodities(force=force)); return
            if path == "/api/commodities/progress":
                self.send_json({"status": "ok", **get_commodity_progress()}); return
            if path == "/api/bitcoin/blocks":
                self.send_json(cached("bitcoin-recent-blocks", 45, load_recent_bitcoin_blocks)); return
            if path == "/api/bitcoin/block":
                block_hash = (qs.get("hash") or [""])[0]
                self.send_json(cached("bitcoin-block-" + block_hash, 300, lambda: load_bitcoin_block_detail(block_hash))); return
            if path == "/api/domain-queries":
                with db_connect() as con:
                    rows = con.execute("SELECT id, domain, label, payload_json, saved_at FROM saved_domain_queries ORDER BY saved_at DESC").fetchall()
                items = []
                for row in rows:
                    try: payload = json.loads(row["payload_json"])
                    except Exception: payload = {}
                    items.append({"id": row["id"], "domain": row["domain"], "label": row["label"], "saved_at": row["saved_at"], "result": payload})
                self.send_json({"status": "ok", "items": items, "count": len(items)}); return
            if path == "/api/infrastructure-diagnostics":
                diagnostics = diagnose_overpass_tls(); diagnostics["providers"] = overpass_provider_diagnostics(); self.send_json(diagnostics); return
            if path == "/api/infrastructure":
                layer = (qs.get("layer") or [""])[0]
                bounds = (qs.get("bbox") or [""])[0].split(",")
                if len(bounds) != 4:
                    raise ValueError("Expected bbox=west,south,east,north.")
                bbox = tuple(float(x) for x in bounds)
                key = f"infra-{layer}-" + "-".join(f"{x:.2f}" for x in bbox)
                with overpass_task_lock(key):
                    result = cached(key, 21600, lambda: load_infrastructure(layer, bbox))
                self.send_json(result); return
            if path == "/api/rdap":
                domain = (qs.get("domain") or [""])[0]
                key = "rdap-" + domain.lower()
                self.send_json(cached(key, 21600, lambda: load_rdap(domain))); return
            if path == "/api/conflicts":
                self.send_json(cached("ucdp-candidate", 900, cached_special_file)); return
            if path == "/" or path == "/index.html":
                path = "/index.html"
            target = (ROOT / path.lstrip("/")).resolve()
            if ROOT not in target.parents and target != ROOT:
                self.send_error(403); return
            if not target.is_file():
                self.send_error(404); return
            data = target.read_bytes()
            mime = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            self.send_response(200); self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") or mime in ("application/javascript", "application/json") else "")); self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", "no-cache"); self.end_headers(); self.wfile.write(data)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self.send_json({"status": "error", "error": str(exc)}, 400)
        except urllib.error.HTTPError as exc:
            self.send_json({"status": "unavailable", "error": f"Upstream returned HTTP {exc.code}: {exc.reason}"}, 502)
        except Exception as exc:
            self.send_json({"status": "unavailable", "error": str(exc), "error_type": type(exc).__name__}, 502)

    def do_DELETE(self):
        path = urllib.parse.urlparse(self.path).path
        try:
            if path.startswith("/api/global-data/packages/"):
                ident = urllib.parse.unquote(path.rsplit("/", 1)[1])
                acquisition = global_master.status(DATA_DIR)
                if acquisition.get("status") in ("running", "stopping"):
                    self.send_json({"status": "blocked", "error": "Stop the active acquisition before deleting an offline package."}, 409); return
                result = global_data.delete_global_dataset(ident, DATA_DIR)
                self.send_json(result); return
            if path.startswith("/api/domain-queries/"):
                ident = int(path.rsplit("/", 1)[1])
                with db_connect() as con:
                    cur = con.execute("DELETE FROM saved_domain_queries WHERE id=?", (ident,))
                self.send_json({"status": "ok", "deleted": cur.rowcount > 0}); return
            self.send_error(404)
        except Exception as exc:
            self.send_json({"status": "error", "error": f"Delete failed ({type(exc).__name__})."}, 400)

    def do_POST(self):
        try:
            path = urllib.parse.urlparse(self.path).path
            if path == "/api/shutdown":
                expected = os.environ.get("CONTEXT_SHUTDOWN_TOKEN", "")
                supplied = self.headers.get("X-Context-Shutdown-Token", "")
                client_ip = self.client_address[0]
                if client_ip not in ("127.0.0.1", "::1") or not expected or not secrets.compare_digest(supplied, expected):
                    self.send_json({"status": "error", "error": "Shutdown request is not authorised."}, 403); return
                self.send_json({"status": "ok", "shutdown": True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            payload = self.read_json()
            if path == "/api/global-data/preflight":
                previous_preflight = global_data.read_preflight(DATA_DIR)
                result = global_data.build_preflight(DATA_DIR)
                if payload.get("include_sample") is True:
                    result = attach_global_sample_estimate(result, run_global_data_sample_preflight())
                elif previous_preflight and previous_preflight.get("sample_measurement"):
                    result = attach_global_sample_estimate(result, previous_preflight["sample_measurement"])
                self.send_json(result, 200 if result.get("status") in ("measured", "partial") else 503); return
            if path == "/api/global-data/catalog/measure":
                requested_ids = payload.get("region_ids") if isinstance(payload.get("region_ids"), list) else []
                if not requested_ids or len(requested_ids) > bulk_acquisition.MAX_SELECTED_EXTRACTS:
                    self.send_json({"status": "error", "error": "Select between 1 and 50 regional extracts to measure."}, 400); return
                overlaps = bulk_acquisition.overlapping_extract_ids(requested_ids)
                if overlaps:
                    self.send_json({"status": "error", "error": "Parent and child extracts overlap; select only one level for each geographic area.", "overlapping_pairs": overlaps}, 409); return
                catalogue = bulk_acquisition.list_extracts(measure_ids={str(value) for value in requested_ids})
                by_id = {str(item.get("id")): item for item in catalogue.get("extracts", [])}
                selected = [by_id.get(str(value)) for value in requested_ids]
                if len(selected) != len(requested_ids) or any(item is None for item in selected):
                    self.send_json({"status": "error", "error": "One or more selected Geofabrik extract IDs are not in the current catalogue."}, 400); return
                measured = [item for item in selected if item.get("size_bytes") is not None]
                self.send_json({"status": "measured" if len(measured) == len(selected) else "partial",
                                "extracts": selected, "measured_extract_count": len(measured),
                                "available_disk_bytes": catalogue.get("available_disk_bytes"),
                                "maximum_download_bytes": bulk_acquisition.MAX_SELECTED_PBF_BYTES,
                                "maximum_selected_extracts": bulk_acquisition.MAX_SELECTED_EXTRACTS,
                                "download_started": False}); return
            if path == "/api/global-data/start":
                requested_ids = payload.get("region_ids") if isinstance(payload.get("region_ids"), list) else []
                result = bulk_acquisition.start_acquisition(
                    region_ids=requested_ids,
                    confirm=payload.get("confirm") is True,
                    data_dir=DATA_DIR,
                    expected_sizes=payload.get("expected_sizes") if isinstance(payload.get("expected_sizes"), dict) else None,
                )
                status = 202 if result.get("status") == "started" else 409 if result.get("status") in {"blocked", "busy"} else 400
                self.send_json(result, status); return
            if path == "/api/naval/import":
                try:
                    result = naval_assets.import_bundle(DATA_DIR, payload)
                    self.send_json({"status": "ok", "naval": result}); return
                except (ValueError, TypeError) as exc:
                    self.send_json({"status": "error", "error": str(exc)}, 400); return
            if path == "/api/empire/package/start":
                if payload.get("confirm") is not True:
                    self.send_json({"status": "error", "error": "Explicit confirmation is required."}, 400); return
                self.send_json(empire_package.start(DATA_DIR)); return
            if path == "/api/empire/package/pause":
                empire_package.pause(); self.send_json({"status": "pausing"}); return
            if path == "/api/global-data/master/plan":
                self.send_json(global_master.build_plan(DATA_DIR)); return
            if path == "/api/global-data/master/stop":
                result = global_master.stop(DATA_DIR)
                self.send_json(result, 202 if result.get("stop_requested") else 200); return
            if path == "/api/global-data/master/cancel-pending":
                result = global_master.cancel_pending(DATA_DIR)
                self.send_json(result, 202 if result.get("status") == "cancelling_pending" else 200); return
            if path == "/api/global-data/master/start":
                selected = payload.get("selected_datasets")
                if selected is not None and (not isinstance(selected, list) or any(not isinstance(value, str) for value in selected)):
                    self.send_json({"status": "error", "error": "selected_datasets must be a list of dataset identifiers."}, 400); return
                osm_keys = {key for key, (_pages, _description, mode) in DATASET_INFO.items()
                            if mode == "bundle" and key.startswith("osm-") and key != "osm-infrastructure"}
                allowed = set(SUPPLEMENT_KEYS) | osm_keys
                if selected is not None:
                    if not selected:
                        self.send_json({"status": "error", "error": "Select at least one downloadable dataset."}, 400); return
                    unknown = sorted(set(selected) - allowed)
                    if unknown:
                        self.send_json({"status": "error", "error": "Unsupported offline dataset selection: " + ", ".join(unknown)}, 400); return
                    selected_osm = bool(set(selected) & osm_keys)
                    if bool(payload.get("include_osm")) and not selected_osm:
                        self.send_json({"status": "error", "error": "The global OSM package can only be selected through its OSM dataset categories."}, 400); return
                    include_osm = selected_osm
                else:
                    include_osm = True
                result = global_master.start(DATA_DIR, payload.get("confirm") is True, global_supplements(),
                                             selected_datasets=selected, include_osm=include_osm)
                self.send_json(result, 202 if result["status"] == "started" else 409); return
            if path == "/api/global-data/pause":
                self.send_json(bulk_acquisition.pause_acquisition()); return
            if path == "/api/diagnostics/client":
                level = str(payload.get("level", "ERROR")).upper()[:12]
                message = redact_diagnostic_text(payload.get("message", "Client diagnostic event"))
                append_local_log(level, message, "client")
                self.send_json({"status": "ok", "recorded_at": utc_now()}); return
            if path == "/api/domain-queries":
                domain = str(payload.get("domain", "")).strip().lower()[:253]
                label = str(payload.get("label", "")).strip()[:160]
                result = payload.get("result")
                if not domain or not isinstance(result, dict) or str(result.get("domain", "")).strip().lower() != domain:
                    self.send_json({"status": "error", "error": "A completed domain lookup result is required."}, 400); return
                payload_json = json.dumps(result, ensure_ascii=False, separators=(",", ":"))
                if len(payload_json.encode("utf-8")) > 250_000:
                    self.send_json({"status": "error", "error": "The saved domain record is too large."}, 413); return
                now = utc_now()
                with db_connect() as con:
                    con.execute("INSERT INTO saved_domain_queries(domain,label,payload_json,saved_at) VALUES(?,?,?,?) ON CONFLICT(domain,payload_json) DO UPDATE SET label=excluded.label,saved_at=excluded.saved_at", (domain, label, payload_json, now))
                    row = con.execute("SELECT id,domain,label,payload_json,saved_at FROM saved_domain_queries WHERE domain=? AND payload_json=?", (domain, payload_json)).fetchone()
                self.send_json({"status": "ok", "item": {"id": row["id"], "domain": row["domain"], "label": row["label"], "result": json.loads(row["payload_json"]), "saved_at": row["saved_at"]}}, 201); return
            self.send_error(404)
        except Exception as exc:
            self.send_json({"status": "error", "error": f"Request failed ({type(exc).__name__})."}, 400)


def main():
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print("=" * 58)
    print(" CONTEXT 1.3.1 — LOCAL OSINT DASHBOARD")
    print(f" Local address: http://{HOST}:{PORT}")
    print(" Stop with Ctrl+C. The server is bound to this computer only.")
    print("=" * 58)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nContext server stopped.")
    finally:
        httpd.server_close()



SAMPLE_PREFLIGHT_REGIONS = [
    ("Kampala, Uganda — Africa", (32.56, 0.30, 32.68, 0.42)),
    ("Singapore — Asia", (103.78, 1.25, 103.90, 1.37)),
    ("Rotterdam, Netherlands — Europe", (4.40, 51.87, 4.52, 51.99)),
    ("Houston, United States — North America", (-95.42, 29.65, -95.30, 29.77)),
    ("Santos, Brazil — South America", (-46.40, -24.00, -46.28, -23.88)),
    ("Port Botany, Australia — Oceania", (151.18, -34.00, 151.30, -33.88)),
]

def _sample_layer_for_tags(tags: dict[str, Any]) -> str | None:
    def has(key: str, value: str) -> bool:
        return str(tags.get(key, "")).strip().lower() == value.lower()
    if any(has(key, value) for key, value in (
        ("industrial", "data_centre"), ("industrial", "data_center"),
        ("man_made", "data_centre"), ("man_made", "data_center"),
        ("building", "data_centre"), ("building", "data_center"),
        ("telecom", "data_centre"), ("telecom", "data_center"),
    )):
        return "comms-data-centres"
    pipeline_substances = [part.strip().lower() for key in
        ("substance", "content", "product", "commodity", "resource", "pipeline", "pipeline:type")
        for part in str(tags.get(key) or "").split(";") if part.strip()]
    pipeline_lifecycle = any(has(key, "pipeline") for key in
        ("disused:man_made", "abandoned:man_made", "construction:man_made", "proposed:man_made", "planned:man_made"))
    pipeline_commodities = ("gas", "natural_gas", "natural gas", "oil", "crude_oil", "crude oil",
                            "petroleum", "petroleum_products", "petroleum products", "refined_products", "refined products",
                            "fuel", "diesel", "petrol", "gasoline", "kerosene", "aviation_fuel", "aviation fuel",
                            "hydrogen", "lpg", "ngl", "condensate")
    if (has("man_made", "pipeline") or pipeline_lifecycle or has("man_made", "petroleum_pipeline")) and (
        any(value in pipeline_commodities for value in pipeline_substances) or has("man_made", "petroleum_pipeline")
    ):
        return "energy-pipelines"
    renewable = str(tags.get("plant:source") or tags.get("generator:source") or tags.get("resource") or "").lower()
    if renewable in ("solar", "photovoltaic"):
        return "energy-solar"
    if renewable == "wind":
        return "energy-wind"
    if renewable in ("hydro", "water"):
        return "energy-hydro"
    if renewable in ("biomass", "biogas", "biofuel", "waste"):
        return "energy-bioenergy"
    if renewable in ("geothermal", "geothermic"):
        return "energy-geothermal"
    nonrenewable = str(tags.get("plant:source") or tags.get("generator:source") or tags.get("resource") or "").lower()
    if nonrenewable in ("oil", "petroleum", "crude_oil"):
        return "energy-oil"
    if nonrenewable in ("gas", "natural_gas"):
        return "energy-gas"
    if nonrenewable == "coal":
        return "energy-coal"
    if nonrenewable == "nuclear":
        return "energy-nuclear"

    if has("industrial", "refinery") or (has("man_made", "works") and str(tags.get("product", "")).lower() in ("petroleum", "oil")):
        return "energy-refineries"
    if has("power", "substation"):
        return "energy-substations"
    if has("industrial", "lng_terminal"):
        return "energy-lng-terminals"
    storage_content = str(tags.get("content") or tags.get("substance") or "").lower()
    energy_storage_contents = ("lng", "liquefied natural gas", "gas", "natural gas", "natural_gas", "oil", "crude oil", "crude_oil", "petroleum", "fuel", "diesel", "petrol", "kerosene", "aviation fuel", "aviation_fuel", "hydrogen")
    if has("industrial", "tank_farm") or has("industrial", "storage") or ((has("man_made", "storage_tank") or has("building", "storage_tank")) and storage_content in energy_storage_contents):
        return "energy-storage-facilities"
    if str(tags.get("aeroway", "")).lower() in ("aerodrome", "airfield", "heliport", "helipad", "airstrip"):
        return "ports-airports"
    if has("industrial", "port") or has("harbour", "yes") or has("seamark:type", "harbour") or "seamark:harbour:category" in tags:
        return "ports-seaports"
    if has("barrier", "border_control") or has("border_control", "yes") or has("crossing", "border"):
        return "ports-border-crossings"
    if any(has(key, "spaceport") for key in ("aeroway", "disused:aeroway", "abandoned:aeroway", "construction:aeroway", "proposed:aeroway", "planned:aeroway")):
        return "ports-spaceports"
    return None

def _build_global_sample_query(bbox: tuple[float, float, float, float]) -> bytes:
    west, south, east, north = bbox
    bbox_text = f"{south},{west},{north},{east}"
    pairs = sorted({(str(key), str(value)) for _, key, value in global_data.TAG_REGISTER})
    broad_pairs = {("man_made", "pipeline"), ("man_made", "storage_tank"), ("building", "storage_tank"), ("man_made", "works"), ("man_made", "storage"), ("industrial", "storage")}
    selectors = [
        f'nwr["{key}"="{value}"]({bbox_text});'
        for key, value in pairs
        if key not in ("content", "substance", "product") and (key, value) not in broad_pairs
    ]
    energy_resources = ("gas", "natural_gas", "natural gas", "oil", "crude_oil", "crude oil", "petroleum", "refined_products", "refined products", "fuel", "diesel", "petrol", "kerosene", "aviation_fuel", "aviation fuel", "hydrogen", "LNG", "liquefied natural gas")
    resource_pattern = "|".join(re.escape(value) for value in energy_resources)
    for key in ("substance", "content", "product", "commodity", "resource", "pipeline", "pipeline:type"):
        selectors.append(f'nwr["man_made"="pipeline"]["{key}"~"(^|;)({resource_pattern})(;|$)",i]({bbox_text});')
    for lifecycle in ("disused", "abandoned", "construction", "proposed", "planned"):
        for key in ("substance", "content"):
            selectors.append(f'nwr["{lifecycle}:man_made"="pipeline"]["{key}"~"^({resource_pattern})$"]({bbox_text});')
    selectors.extend((
        f'nwr["man_made"="petroleum_pipeline"]({bbox_text});',
        f'nwr["man_made"="storage_tank"]["content"~"^({resource_pattern})$"]({bbox_text});',
        f'nwr["building"="storage_tank"]["content"~"^({resource_pattern})$"]({bbox_text});',
        f'nwr["industrial"="storage"]["content"~"^({resource_pattern})$"]({bbox_text});',
        f'nwr["man_made"="storage"]["content"~"^({resource_pattern})$"]({bbox_text});',
        f'nwr["man_made"="works"]["product"~"^(petroleum|oil)$"]({bbox_text});',
    ))
    query = f"[out:json][timeout:45][maxsize:{MAX_OVERPASS_RESPONSE_BYTES}];\n(\n" + "\n".join(selectors) + "\n);\nout body geom;"
    return urllib.parse.urlencode({"data": query}).encode("utf-8")

def run_global_data_sample_preflight() -> dict[str, Any]:
    samples = []
    for region_name, bbox in SAMPLE_PREFLIGHT_REGIONS:
        try:
            raw, provider, errors = fetch_overpass(_build_global_sample_query(bbox), bbox)
            if not raw:
                samples.append({"region": region_name, "status": "unavailable", "error": "No Overpass response."})
                continue
            payload = json.loads(raw.decode("utf-8-sig", errors="replace"))
            elements = payload.get("elements") if isinstance(payload, dict) else None
            if not isinstance(elements, list):
                raise ValueError("Overpass sample response did not contain an elements array.")
            grouped: dict[str, list[dict[str, Any]]] = {}
            seen: set[str] = set()
            converted = 0
            for element in elements[:MAX_OVERPASS_FEATURES]:
                tags = element.get("tags") if isinstance(element, dict) else None
                if not isinstance(tags, dict):
                    continue
                layer = _sample_layer_for_tags(tags)
                if not layer:
                    continue
                geometry = osm_element_geometry(element)
                if not geometry or not isinstance(geometry, dict):
                    continue
                identity = f"{element.get('type')}:{element.get('id')}"
                if identity in seen:
                    continue
                seen.add(identity)
                feature = {
                    "type": "Feature",
                    "geometry": geometry,
                    "properties": {
                        **tags,
                        "osm_type": str(element.get("type", "")),
                        "osm_id": int(element.get("id", 0) or 0),
                        "layer": layer,
                        "source": "openstreetmap",
                    },
                }
                grouped.setdefault(layer, []).append(feature)
                converted += 1
            with tempfile.TemporaryDirectory(prefix="context-global-preflight-") as folder:
                sample_dir = Path(folder)
                cache_info = global_data.initialize_global_cache(sample_dir)
                db_path = sample_dir / "context-global.sqlite3"
                before_bytes = db_path.stat().st_size if db_path.exists() else 0
                viewport_query_count = 0
                for layer, features in grouped.items():
                    global_data.upsert_global_features(layer, {"type": "FeatureCollection", "features": features}, data_dir=sample_dir)
                    viewport_result = global_data.query_global_features(layer, bbox, limit=MAX_OVERPASS_FEATURES, data_dir=sample_dir)
                    viewport_query_count += int(viewport_result.get("records") or 0)
                # SQLite uses WAL mode; checkpoint committed sample records before
                # measuring the main database file, otherwise the measured delta can
                # incorrectly be zero while all growth remains in the temporary WAL.
                with sqlite3.connect(db_path) as sample_db:
                    sample_db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                cache_status = global_data.global_cache_status(sample_dir)
                after_bytes = db_path.stat().st_size if db_path.exists() else 0
                db_delta = max(0, after_bytes - before_bytes)
                record_count = int(cache_status.get("record_count") or 0)
            provider_name = (provider.get("provider") or provider.get("name") or "unknown") if isinstance(provider, dict) else str(provider or "unknown")
            samples.append({
                "region": region_name,
                "status": "measured" if record_count and viewport_query_count else "viewport_query_miss" if record_count else "no_matching_features",
                "provider": provider_name,
                "response_bytes": len(raw),
                "osm_elements_returned": len(elements),
                "features_converted": converted,
                "features_stored": record_count,
                "layer_counts": {layer: len(grouped.get(layer, [])) for layer in sorted(global_data.GLOBAL_LAYER_KEYS)},
                "features_returned_by_viewport_query": viewport_query_count,
                "temporary_sqlite_bytes": db_delta,
                "json_bytes_per_feature": round(len(raw) / record_count, 2) if record_count else None,
                "sqlite_bytes_per_feature": round(db_delta / record_count, 2) if record_count else None,
                "truncated": len(elements) > MAX_OVERPASS_FEATURES,
                "provider_fallback_count": len(errors or []),
                "spatial_index": cache_info.get("spatial_index"),
            })
        except Exception as exc:
            samples.append({"region": region_name, "status": "unavailable", "error": str(exc)[:300]})
    usable = [sample for sample in samples if sample.get("status") == "measured" and sample.get("features_stored", 0) > 0 and sample.get("features_returned_by_viewport_query", 0) > 0]
    json_rates = [float(sample["json_bytes_per_feature"]) for sample in usable]
    db_rates = [float(sample["sqlite_bytes_per_feature"]) for sample in usable if sample.get("sqlite_bytes_per_feature") and float(sample["sqlite_bytes_per_feature"]) > 0]
    return {
        "status": "measured" if len(usable) == len(SAMPLE_PREFLIGHT_REGIONS) else "partial" if usable else "unavailable",
        "confidence": "low",
        "format": "Overpass JSON with full OSM geometry; uncompressed response bytes",
        "regions": samples,
        "successful_regions": len(usable),
        "sample_feature_count": sum(int(sample["features_stored"]) for sample in usable),
        "json_bytes_per_feature_min": min(json_rates) if json_rates else None,
        "json_bytes_per_feature_max": max(json_rates) if json_rates else None,
        "sqlite_bytes_per_feature_min": min(db_rates) if db_rates else None,
        "sqlite_bytes_per_feature_max": max(db_rates) if db_rates else None,
        "database_measurement_includes_spatial_index": True,
    }

def attach_global_sample_estimate(preflight: dict[str, Any], sample: dict[str, Any]) -> dict[str, Any]:
    preflight["sample_measurement"] = sample
    preflight["download_size_bytes"] = None
    preflight["download_size_low_bytes"] = None
    preflight["download_size_high_bytes"] = None
    preflight["temporary_processing_bytes"] = None
    preflight["temporary_processing_low_bytes"] = None
    preflight["temporary_processing_high_bytes"] = None
    preflight["final_database_bytes"] = None
    preflight["final_database_low_bytes"] = None
    preflight["final_database_high_bytes"] = None
    preflight["required_free_disk_bytes"] = None
    preflight["required_free_disk_low_bytes"] = None
    preflight["required_free_disk_high_bytes"] = None
    count_low = preflight.get("tag_count_high_overlap_scenario")
    count_high = preflight.get("tag_count_no_overlap_scenario")
    json_min = sample.get("json_bytes_per_feature_min")
    json_max = sample.get("json_bytes_per_feature_max")
    db_min = sample.get("sqlite_bytes_per_feature_min")
    db_max = sample.get("sqlite_bytes_per_feature_max")
    if count_low and json_min and db_min:
        download_low = int(count_low * json_min)
        database_low = int(count_low * db_min)
        download_high = int(count_high * json_max) if count_high and json_max else None
        database_high = int(count_high * db_max) if count_high and db_max else None
        processing_low = int((download_low + database_low) * 1.25)
        processing_high = int((download_high + database_high) * 1.25) if download_high is not None and database_high is not None else None
        preflight.update({
            "download_size_bytes": download_low,
            "download_size_low_bytes": download_low,
            "download_size_high_bytes": download_high,
            "temporary_processing_bytes": processing_low,
            "temporary_processing_low_bytes": processing_low,
            "temporary_processing_high_bytes": processing_high,
            "final_database_bytes": database_low,
            "final_database_low_bytes": database_low,
            "final_database_high_bytes": database_high,
            "required_free_disk_bytes": processing_low,
            "required_free_disk_low_bytes": processing_low,
            "required_free_disk_high_bytes": processing_high,
            "estimate_confidence": "low",
            "processing_headroom_percent": 25,
            "estimate_method": "High-overlap and no-overlap Taginfo count scenarios multiplied by measured per-feature Overpass JSON and SQLite/RTree sample ranges; 25% working headroom added to temporary processing space.",
            "tag_count_scenario_note": "High-overlap scenario assumes all matching tags refer to the same records as far as possible (largest single-tag count); no-overlap scenario assumes none of the returned tag counts overlap (sum). These are scenarios, not mathematical bounds or unique-feature counts.",
            "size_estimate_note": "LOW CONFIDENCE SCENARIO RANGE: extrapolated from six small representative samples, one per continent. Tag counts overlap and may be incomplete; some tags are broader than Context's final feature selectors. The high-overlap and no-overlap scenarios are not guaranteed bounds. Payload is uncompressed Overpass JSON, not the future compressed global extract. SQLite/RTree size is sample-derived. Temporary processing space includes an assumed 25% working headroom; existing cache occupancy is not counted as free space. No global download was started.",
        })
        available = preflight.get("available_disk_bytes")
        if available is not None:
            preflight["disk_space_assessment"] = "insufficient_for_lower_estimate" if available < processing_low else "upper_estimate_unknown" if processing_high is None else "sufficient_for_sample_high_estimate" if available >= processing_high else "between_sample_estimates"
    else:
        preflight["estimate_confidence"] = "unavailable"
        preflight["size_estimate_note"] = "No defensible byte estimate could be calculated: Taginfo did not provide a usable lower count or the bounded geometry/database samples returned no usable features. No global download was started."
    global_data._atomic_json(DATA_DIR / global_data.PREFLIGHT_PATH.name, preflight)
    return preflight

if __name__ == "__main__":
    main()
