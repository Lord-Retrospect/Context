"""Build assets/empire-register.json: OHM boundary relations that Wikidata classes as empires.

Sources: OpenHistoricalMap Overpass (CC0 unless a feature says otherwise) and Wikidata (CC0).
Inclusion rule: admin_level 1-4 administrative relation with a wikidata tag whose item is an
instance of a subclass of "empire" (Q48349), plus level 1-2 relations whose name contains
"Empire" or "Caliphate".
"""
import gzip, json, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = {"User-Agent": "Context/1.2.3.4 empire register (github.com/Lord-Retrospect/Context)",
      "Referer": "https://www.openhistoricalmap.org/"}

def get(url, data=None, accept=None):
    headers = dict(UA)
    if accept: headers["Accept"] = accept
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=180) as r:
        body = r.read()
    return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body


def get_json(url, data=None, accept="application/json"):
    last_error = None
    for attempt in range(4):
        try:
            payload = json.loads(get(url, data=data, accept=accept))
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object from " + url)
            return payload
        except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(5 * (attempt + 1))
    raise RuntimeError("JSON provider response remained invalid after four attempts: " + url) from last_error

def main(out):
    query = '[out:json][timeout:170];rel["boundary"="administrative"]["admin_level"~"^[1-4]$"];out tags;'
    elements = get_json("https://overpass-api.openhistoricalmap.org/api/interpreter",
                        urllib.parse.urlencode({"data": query}).encode()).get("elements", [])
    if not isinstance(elements, list):
        raise ValueError("OpenHistoricalMap returned no usable relation list.")
    ids = sorted({e["tags"]["wikidata"] for e in elements
                  if e.get("tags", {}).get("wikidata", "").startswith("Q") and e["tags"]["wikidata"][1:].isdigit()})
    empires = set()
    for i in range(0, len(ids), 250):
        sparql = "SELECT DISTINCT ?i WHERE { VALUES ?i {%s} ?i wdt:P31/wdt:P279* wd:Q48349 }" % " ".join("wd:" + q for q in ids[i:i+250])
        rows = get_json("https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": sparql}).encode(),
                        "application/sparql-results+json")["results"]["bindings"]
        empires.update(r["i"]["value"].rsplit("/", 1)[1] for r in rows)
        time.sleep(1)
    records = []
    for e in elements:
        t = e.get("tags", {})
        name = t.get("name:en") or t.get("name") or ""
        by_class = t.get("wikidata") in empires
        by_name = t.get("admin_level") in ("1", "2") and ("Empire" in name or "Caliphate" in name)
        if by_class or by_name:
            records.append({"osm_id": e["id"], "name": name, "admin_level": t.get("admin_level"),
                            "start_date": t.get("start_date"), "end_date": t.get("end_date"),
                            "wikidata": t.get("wikidata"), "basis": "wikidata-class" if by_class else "name"})
    records.sort(key=lambda r: (r["name"], r["start_date"] or ""))
    payload = {"generated_at": datetime.now(timezone.utc).isoformat(), "relations_examined": len(elements),
               "sources": ["OpenHistoricalMap", "Wikidata (CC0)"],
               "rule": "Wikidata instance of a subclass of empire (Q48349), or level 1-2 name containing Empire/Caliphate",
               "records": records}
    Path(out).write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("relations", len(elements), "records", len(records))

if __name__ == "__main__":
    main(sys.argv[1])
