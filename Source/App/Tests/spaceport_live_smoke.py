"""Small live smoke test for Wikidata/Commons logo metadata; no bulk download."""
import json
import tempfile
import sys
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from spaceport_data import load_spaceport_entity_logo

def main():
    results = []
    with tempfile.TemporaryDirectory(prefix="context-spaceport-logo-smoke-") as folder:
        for qid in ("Q23548", "Q42262"):  # NASA and European Space Agency
            result = load_spaceport_entity_logo(qid, data_dir=Path(folder))
            if result.get("status") not in {"verified", "excluded", "no_verified_logo"}:
                raise RuntimeError(f"Unexpected live logo resolver status for {qid}: {result.get('status')}")
            if result.get("status") == "verified" and not result.get("license"):
                raise RuntimeError(f"Verified logo for {qid} has no recorded licence")
            results.append({
                "qid": qid,
                "status": result.get("status"),
                "entity_name": result.get("entity_name"),
                "license": result.get("license"),
                "attribution_present": bool(result.get("attribution")),
                "logo_url_present": bool(result.get("logo_url")),
            })
    evidence = {"status": "passed", "live_entities": results, "bulk_download_started": False}
    path = Path("Validation/spaceport-live-smoke.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(json.dumps(evidence, indent=2))

if __name__ == "__main__":
    main()
