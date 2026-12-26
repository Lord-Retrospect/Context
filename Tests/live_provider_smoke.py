from __future__ import annotations

import csv
import io
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "live-provider-checks.json"
USER_AGENT = "ContextLocal/0.8.7 (provider smoke test; no user data)"


def get_bytes(url: str, accept: str = "application/json", timeout: int = 25) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}")
        return response.read()


def main() -> int:
    wdi_rows = {}
    population_rows = {}
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "scope": "Small live-provider availability/schema checks only; no geographic sync or user cache access.",
        "checks": [],
    }

    def record(name: str, fn):
        try:
            detail = fn()
            report["checks"].append({"name": name, "status": "passed", "detail": detail})
        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"
            status = "archived" if "indicator was not found. it may have been deleted or archived" in message.lower() else "failed"
            report["checks"].append({"name": name, "status": status, "error": message})

    indicators = {
        "EN.ATM.CO2E.PC": "CO2 emissions per capita",
        "EG.USE.COMM.KT.OE": "Total energy use",
        "EG.USE.PCAP.KG.OE": "Energy use per capita",
    }

    for country in ("WLD", "UGA"):
        for code, label in indicators.items():
            def check_wdi(country=country, code=code):
                query = urllib.parse.urlencode({"format": "json", "source": "2", "per_page": "5"})
                explicit_url = f"https://api.worldbank.org/v2/country/{country}/indicator/{code}?{query}"

                def parse_response(url):
                    raw = get_bytes(url)
                    payload = json.loads(raw.decode("utf-8-sig"))
                    if isinstance(payload, list) and payload and isinstance(payload[0], dict) and payload[0].get("message"):
                        raise RuntimeError("World Bank API error: " + str(payload[0]["message"]))
                    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[0], dict):
                        excerpt = raw[:240].decode("utf-8", errors="replace").strip().replace("\\n", " ")
                        raise RuntimeError("World Bank response did not match the expected JSON envelope: " + excerpt)
                    rows = payload[1] if isinstance(payload[1], list) else []
                    return rows

                source_mode = "WDI source 2"
                primary_error = None
                try:
                    rows = parse_response(explicit_url)
                    used_url = explicit_url
                except Exception as primary:
                    primary_error = str(primary)
                    fallback_url = f"https://api.worldbank.org/v2/country/{country}/indicator/{code}?format=json&per_page=5"
                    rows = parse_response(fallback_url)
                    used_url = fallback_url
                    source_mode = "default-source fallback"

                wdi_rows[(country, code)] = rows
                valid = [row for row in rows if isinstance(row, dict) and row.get("value") is not None]
                latest = max(valid, key=lambda row: int(row.get("date") or 0)) if valid else None
                return {
                    "country": country,
                    "indicator": code,
                    "indicator_name": label,
                    "source_mode": source_mode,
                    "primary_source_error": primary_error,
                    "rows_returned": len(rows),
                    "non_empty_observations": len(valid),
                    "latest_year": latest.get("date") if latest else None,
                    "latest_value": latest.get("value") if latest else None,
                    "valid_empty": not rows or not valid,
                    "url": used_url,
                }
            record(f"World Bank {country} {code}", check_wdi)

    for country in ("WLD", "UGA"):
        def check_population(country=country):
            query = urllib.parse.urlencode({"format": "json", "source": "2", "per_page": "5"})
            url = f"https://api.worldbank.org/v2/country/{country}/indicator/SP.POP.TOTL?{query}"
            raw = get_bytes(url)
            payload = json.loads(raw.decode("utf-8-sig"))
            if isinstance(payload, list) and payload and isinstance(payload[0], dict) and payload[0].get("message"):
                raise RuntimeError("World Bank population API error: " + str(payload[0]["message"]))
            if not isinstance(payload, list) or len(payload) < 2:
                raise RuntimeError("World Bank population response did not match the expected envelope.")
            rows = payload[1] if isinstance(payload[1], list) else []
            population_rows[country] = rows
            valid = [row for row in rows if isinstance(row, dict) and row.get("value") is not None]
            latest = max(valid, key=lambda row: int(row.get("date") or 0)) if valid else None
            return {"country": country, "rows_returned": len(rows),
                    "latest_year": latest.get("date") if latest else None,
                    "latest_population": latest.get("value") if latest else None, "url": url}
        record(f"World Bank population {country}", check_population)

    def check_derived_energy_totals():
        results = {}
        for country in ("WLD", "UGA"):
            energy = wdi_rows.get((country, "EG.USE.PCAP.KG.OE"), [])
            population = population_rows.get(country, [])
            pop_by_year = {}
            for row in population:
                try:
                    pop_by_year[int(row.get("date"))] = float(row.get("value"))
                except (TypeError, ValueError):
                    continue
            totals = []
            for row in energy:
                try:
                    year = int(row.get("date"))
                    per_capita = float(row.get("value"))
                    people = pop_by_year[year]
                except (TypeError, ValueError, KeyError):
                    continue
                totals.append({"year": year, "value_kt_oil_equivalent": per_capita * people / 1_000_000})
            if not totals:
                raise RuntimeError(f"No same-year energy-use-per-capita and population observations for {country}.")
            results[country] = max(totals, key=lambda item: item["year"])
        return results

    record("Derived total energy use (same-year IEA per-capita × World Bank population)", check_derived_energy_totals)

    def check_owid_co2_per_capita():
        params = urllib.parse.urlencode({
            "v": "1", "csvType": "full", "useColumnShortNames": "false",
            "gas": "co2", "accounting": "territorial", "fuel": "all_fossil",
            "count": "per_capita", "relative_to_world": "total",
        })
        url = f"https://ourworldindata.org/grapher/co2.csv?{params}"
        raw = get_bytes(url, accept="text/csv, text/plain;q=0.9, */*;q=0.5", timeout=35)
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
        fields = reader.fieldnames or []
        entity_field = next((x for x in fields if x.lower() in {"entity", "country"}), None)
        year_field = next((x for x in fields if x.lower() == "year"), None)
        value_field = next((x for x in fields if "per capita" in x.lower() or "emissions_total_per_capita" in x.lower()), None)
        if not entity_field or not year_field or not value_field:
            raise RuntimeError("OWID CO2 CSV did not contain recognizable entity, year and per-capita fields: " + repr(fields))
        latest_by_entity = {}
        row_count = 0
        for row in reader:
            row_count += 1
            entity = row.get(entity_field)
            try:
                year = int(row.get(year_field) or 0)
                value = float(row.get(value_field) or "")
            except (TypeError, ValueError):
                continue
            if entity in {"World", "Uganda"} and (entity not in latest_by_entity or year > latest_by_entity[entity]["year"]):
                latest_by_entity[entity] = {"year": year, "value": value}
        if not {"World", "Uganda"}.issubset(latest_by_entity):
            raise RuntimeError("OWID CO2 per-capita CSV did not include both World and Uganda: " + repr(latest_by_entity))
        return {"source_bytes": len(raw), "rows": row_count, "value_field": value_field,
                "world": latest_by_entity["World"], "uganda": latest_by_entity["Uganda"],
                "source": "Global Carbon Budget 2026; Our World in Data processing",
                "url": url}
    record("Our World in Data CO2 emissions per capita", check_owid_co2_per_capita)

    def check_frankfurter_currencies():
        url = "https://api.frankfurter.dev/v2/currencies"
        payload = json.loads(get_bytes(url).decode("utf-8-sig"))
        if not isinstance(payload, list):
            raise RuntimeError("Expected a JSON array of currencies.")
        codes = sorted({str(row.get("iso_code") or "").upper() for row in payload
                        if isinstance(row, dict) and re.fullmatch(r"[A-Z]{3}", str(row.get("iso_code") or "").upper())})
        if not codes:
            raise RuntimeError("No valid ISO currency codes were returned.")
        return {"currency_count": len(codes), "contains_UGX": "UGX" in codes, "url": url}

    record("Frankfurter v2 currency catalogue", check_frankfurter_currencies)

    def check_frankfurter_rates():
        url = "https://api.frankfurter.dev/v2/rates?base=USD"
        payload = json.loads(get_bytes(url).decode("utf-8-sig"))
        if not isinstance(payload, list):
            raise RuntimeError("Expected a JSON array of dated reference rates.")
        rows = [row for row in payload if isinstance(row, dict) and row.get("quote") and row.get("rate") is not None]
        if not rows:
            raise RuntimeError("No valid dated reference rates were returned.")
        ugx = next((row for row in rows if str(row.get("quote")).upper() == "UGX"), None)
        return {"rate_count": len(rows), "USD_UGX_available": ugx is not None,
                "UGX_date": ugx.get("date") if ugx else None, "url": url}

    record("Frankfurter v2 USD reference rates", check_frankfurter_rates)

    def check_celestrak_stations():
        url = "https://celestrak.org/NORAD/elements/gp.php?GROUP=STATIONS&FORMAT=CSV"
        raw = get_bytes(url, accept="text/csv, text/plain;q=0.9, */*;q=0.5", timeout=35)
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
        required = {"OBJECT_NAME", "EPOCH", "NORAD_CAT_ID", "MEAN_MOTION", "ECCENTRICITY",
                    "INCLINATION", "RA_OF_ASC_NODE", "ARG_OF_PERICENTER", "MEAN_ANOMALY"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise RuntimeError("CelesTrak CSV did not contain the required OMM fields.")
        rows = list(reader)
        valid = [row for row in rows if row.get("OBJECT_NAME") and row.get("EPOCH")
                 and row.get("NORAD_CAT_ID") and all(row.get(key) for key in required - {"OBJECT_NAME", "EPOCH", "NORAD_CAT_ID"})]
        if not valid:
            raise RuntimeError("No valid station OMM rows were returned.")
        return {"source_bytes": len(raw), "rows_returned": len(rows),
                "valid_omm_rows": len(valid), "sample_station": valid[0].get("OBJECT_NAME"), "url": url}

    record("CelesTrak stations OMM CSV", check_celestrak_stations)

    specialist_groups = (
        "visual", "geo", "starlink", "oneweb", "kuiper", "qianfan", "hulianwang",
        "iridium-next", "orbcomm", "globalstar", "intelsat", "ses", "eutelsat",
        "telesat", "other-comm", "gnss", "weather", "resource", "sar", "sarsat", "argos", "planet", "spire", "tdrss",
        "geodetic", "education", "science", "military", "cubesat",
    )
    for group in specialist_groups:
        def check_celestrak_group(group=group):
            url = "https://celestrak.org/NORAD/elements/gp.php?" + urllib.parse.urlencode({
                "GROUP": group.upper(), "FORMAT": "JSON",
            })
            raw = get_bytes(url, timeout=35)
            payload = json.loads(raw.decode("utf-8-sig"))
            if not isinstance(payload, list):
                raise RuntimeError("CelesTrak response was not a JSON array.")
            valid = [row for row in payload if isinstance(row, dict)
                     and row.get("OBJECT_NAME") and row.get("NORAD_CAT_ID") and row.get("EPOCH")]
            if not valid:
                raise RuntimeError("No valid OMM JSON records returned for group " + group + ".")
            return {"group": group, "source_bytes": len(raw), "rows_returned": len(payload),
                    "valid_omm_rows": len(valid), "sample_object": valid[0].get("OBJECT_NAME"), "url": url}
        record("CelesTrak " + group + " OMM JSON", check_celestrak_group)
        time.sleep(0.35)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if all(item["status"] in {"passed", "archived"} for item in report["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main())
