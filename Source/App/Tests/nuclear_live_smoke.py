"""Live check of the worldwide Wikidata nuclear power plant supplement."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from energy_data import load_wikidata_nuclear_plants  # noqa: E402

with tempfile.TemporaryDirectory() as folder:
    catalogue = load_wikidata_nuclear_plants(Path(folder), force_refresh=True)
records = catalogue["records"]
countries = sorted({r["country"] for r in records if r.get("country")})
capacities = [float(r["capacity"].split()[0]) for r in records if r.get("capacity")]
turkey = [r for r in records if "turkey point" in r["name"].casefold()]
print(f"records={len(records)} countries={len(countries)} with_capacity={len(capacities)}")
print("countries:", ", ".join(countries))
print("capacity MW range:", (min(capacities), max(capacities)) if capacities else None)
print("Turkey Point:", turkey)
assert len(records) >= 100, "Unexpectedly small worldwide nuclear catalogue"
assert len(countries) >= 20, "Nuclear catalogue does not look worldwide"
assert capacities and max(capacities) < 20000, "Nuclear capacity units look implausible"
