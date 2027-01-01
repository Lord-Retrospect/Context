"""Live evidence for the 1.2.3.3 historical date matrix: boundaries, colours, dated flags and capitals."""
import json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import empire_data

with tempfile.TemporaryDirectory() as directory:
    timeline = empire_data.load_cliopatria_timeline(Path(directory))
    print("timeline segments:", len(timeline["segments"]))
    assert timeline["segments"]
    for year in (-666, -91, 1066, 1500, 1800, 1914, 1980, 1991):
        polities = empire_data.load_cliopatria_polities(year, (-15, 25, 60, 60), Path(directory))["geojson"]["features"]
        assert polities, f"no polities for {year}"
        assert all(f["properties"]["Color"].startswith("#") for f in polities)
        largest = sorted(polities, key=lambda f: -float(f["properties"].get("AreaSqKM") or 0))[:15]
        qids = [str(f["properties"].get("Wikidata") or "") for f in largest]
        styles = empire_data.load_polity_styles(qids, year, Path(directory))["polities"]
        print(json.dumps({"year": year, "polities": len(polities), "checked": len(styles),
                          "dated_flags": sum(bool(s["flag"]) for s in styles.values()),
                          "dated_emblems": sum(bool(s["emblem"]) for s in styles.values()),
                          "dated_capitals": sum(bool(s["capital"]) for s in styles.values())}))
