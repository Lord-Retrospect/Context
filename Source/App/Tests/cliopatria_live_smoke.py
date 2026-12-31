"""Bounded public Cliopatria query smoke test; no bulk archive download."""
import json
import urllib.parse
import urllib.request
from pathlib import Path

SERVICE = "https://services2.arcgis.com/wx8u046p68e0iGuj/arcgis/rest/services/Aligned_Cliopatria_v1_2_WGS84/FeatureServer/0"


def main():
    params = urllib.parse.urlencode({
        "where": "Year = -675 AND Type = 'POLITY'",
        "geometry": "-10,10,120,50",
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "OBJECTID,Year,Name,AreaSqKM,Color,Type,Wikipedia,Wikidata,SeshatID",
        "returnGeometry": "true",
        "outSR": "4326",
        "resultRecordCount": "1000",
        "f": "geojson",
    })
    url = SERVICE + "/query?" + params
    request = urllib.request.Request(url, headers={"User-Agent": "Context/1.2.3.2 historical source verification", "Accept": "application/geo+json, application/json"})
    with urllib.request.urlopen(request, timeout=35) as response:
        if response.status != 200:
            raise RuntimeError(f"Cliopatria returned HTTP {response.status}")
        payload = json.loads(response.read(8_000_000).decode("utf-8-sig"))
    features = payload.get("features")
    if not isinstance(features, list):
        raise RuntimeError(f"Cliopatria query returned no feature list: {str(payload)[:300]}")
    polities = [feature for feature in features if str((feature.get("properties") or {}).get("Type") or "").upper() == "POLITY"]
    if not polities:
        raise RuntimeError("Cliopatria returned no polity features for the published 675 BCE panel.")
    names = sorted({str((feature.get("properties") or {}).get("Name") or "") for feature in polities if (feature.get("properties") or {}).get("Name")})
    colors = sorted({str((feature.get("properties") or {}).get("Color") or "").strip() for feature in polities if (feature.get("properties") or {}).get("Color")})
    wikidata_ids = sorted({str((feature.get("properties") or {}).get("Wikidata") or "").strip() for feature in polities if (feature.get("properties") or {}).get("Wikidata")})
    sample_polities = [
        {key: (feature.get("properties") or {}).get(key) for key in ("OBJECTID", "Name", "Color", "Wikidata", "Wikipedia", "AreaSqKM") if (feature.get("properties") or {}).get(key) not in (None, "")}
        for feature in polities[:15]
    ]
    result = {
        "status": "passed",
        "provider": SERVICE,
        "source_release": "https://github.com/ucmerced-giscenter/cliopatria/releases/tag/v1.2-dev",
        "license": "CC BY 4.0",
        "requested_year": -666,
        "snapshot_year": -675,
        "snapshot_offset_years": -9,
        "feature_count": len(polities),
        "named_polities": names[:25],
        "unique_color_count": len(colors),
        "sample_colors": colors[:20],
        "wikidata_linked_count": len(wikidata_ids),
        "sample_wikidata_ids": wikidata_ids[:20],
        "sample_polities": sample_polities,
        "geometry_types": sorted({str((feature.get("geometry") or {}).get("type")) for feature in polities}),
        "bulk_download_started": False,
    }
    target = Path("Validation/cliopatria-live-smoke.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
