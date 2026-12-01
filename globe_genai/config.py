from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ICONS_DIR = DATA_DIR / "icons"
CONTINENTS_GEOJSON = DATA_DIR / "geo" / "continents.geojson"
LOGO_PATH = BASE_DIR / "assets" / "logo.png"
STYLES_PATH = BASE_DIR / "assets" / "styles" / "styles.css"
MAP_STYLES_PATH = BASE_DIR / "assets" / "styles" / "map.css"

ICON_EXTENSIONS = {".png", ".svg", ".jpg", ".jpeg", ".webp", ".gif", ".ico"}
ICON_SIZE = 44

CONTINENTS_COLORS = {
  "North America": "#7C83FD",
  "South America": "#2FBF8F",
  "Europe": "#4FA3F7",
  "Africa": "#F2A65A",
  "Asia": "#F26D85",
  "Oceania": "#2EC4B6",
  "Australia": "#2EC4B6",
  "Antarctica": "#9FB3C8",
}