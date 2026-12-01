from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ICONS_DIR = BASE_DIR / "icons"
INSTITUTIONS_CSV = DATA_DIR / "processed" / "institutions.csv"
RESEARCHERS_CSV = DATA_DIR / "processed" / "researchers.csv"
CONTINENTS_GEOJSON = DATA_DIR / "geo" / "continents.geojson"
LOGO_PATH = BASE_DIR / "assets" / "logo.png"
STYLES_PATH = BASE_DIR / "assets" / "styles" / "styles.css"
MAP_STYLES_PATH = BASE_DIR / "assets" / "styles" / "map.css"

ICON_EXTENSIONS = {".png", ".svg", ".jpg", ".jpeg", ".webp", ".gif", ".ico"}
ICON_SIZE = 44