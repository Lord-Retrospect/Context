from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
APP=(ROOT/"Source/App/app.js").read_text(encoding="utf-8")
HTML=(ROOT/"Source/App/index.html").read_text(encoding="utf-8")
CSS=(ROOT/"Source/App/styles.css").read_text(encoding="utf-8")
SERVER=(ROOT/"Source/App/server.py").read_text(encoding="utf-8")
def check(name, condition):
    if not condition: raise AssertionError(name)
    print("PASS:",name)
check("server reports Context 0.8.0", '"version": "0.8.0"' in SERVER)
check("aircraft and orbital selection supports pin actions", "PIN '+assetLabel" in APP and "UNPIN '+assetLabel" in APP)
check("pin actions remain separate from tracking", "TRACK '+assetLabel" in APP and "toggleTracking(item)" in APP)
check("selected asset detail is protected from reverse-geocode overwrite", "place&&!state.map.selectedAssetKey" in APP)
check("pin/unpin refreshes pinned filter controls", "renderMap();renderLayerControls();notify(isPinned(item)" in APP)
check("manual layer colour inputs are absent from renderer", "color.type='color'" not in APP)
check("aircraft class colour selectors are removed", "makeSubColor('aircraftCommercial'" not in APP)
check("approved palette is migrated once", "context.layerColorsLockedVersion" in APP)
check("map controls no longer have 230px cap", ".map-control-body{max-width:230px" not in CSS and ".map-control-body{max-width:none;width:100%}" in CSS)
check("NASA date probes use zoom one", "GoogleMapsCompatible_Level9/1/0/0.jpg" in APP)
check("NASA raster source minimum zoom is one", "tileSize:256,minzoom:1,maxzoom:maxZoom" in APP)
check("style transition no longer reinstalls sources redundantly", "applyMapViewMode(state.map.viewMode,false);installMapSources()" not in APP)
check("page title identifies Context 0.8.0", "Context 0.8.0" in HTML)
print("Context 0.8.0 static acceptance checks passed.")
