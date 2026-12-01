import base64
import io
import streamlit as st

from pathlib import Path
from PIL import Image

from globe_genai.config import ICONS_DIR, ICON_EXTENSIONS, ICON_SIZE

def map_icons():
  """Scan ./data/icons and return {institution_id: file_path}."""
  if not ICONS_DIR.is_dir():
      return {}

  icons = {}
  for file in sorted(ICONS_DIR.iterdir()):
      if file.is_file() and file.suffix.lower() in ICON_EXTENSIONS:
          icons.setdefault(file.stem, file)
  return icons

@st.cache_data(show_spinner=False)
def load_icon_base64(path):
  """Read the image and return a data URI (or None if the file is corrupted).

  Raster images are reduced to a maximum of 96 px so the map does not become
  too heavy with hundreds of large logos embedded in the HTML.
  """
  try:
      path = Path(path)

      if path.suffix.lower() == ".svg":
          data = base64.b64encode(path.read_bytes()).decode("ascii")
          return f"data:image/svg+xml;base64,{data}"

      with Image.open(path) as image:
          image = image.convert("RGBA")
          image.thumbnail((96, 96), Image.LANCZOS) # type: ignore
          buffer = io.BytesIO()
          image.save(buffer, format="PNG")

      data = base64.b64encode(buffer.getvalue()).decode("ascii")
      return f"data:image/png;base64,{data}"
  except Exception:
      return None

def circular_icon_html(path, color="#007A94", size=ICON_SIZE):
  """Institution logo inside a white circle with a ring in the continent's color."""
  if path is None:
      return None

  uri = load_icon_base64(str(path))
  if uri is None:
      return None

  inner_size = int(size * 0.68)
  return f"""
      <div class="icone-instituicao" style="
          --cor:{color};
          width:{size}px; height:{size}px;
          box-sizing:border-box;
          border-radius:50%;
          background:#ffffff;
          border:2.5px solid {color};
          box-shadow:0 0 0 3px {color}33, 0 4px 12px rgba(10,37,64,0.35);
          display:flex; align-items:center; justify-content:center;
          overflow:hidden;">
          <img src="{uri}"
                style="width:{inner_size}px; height:{inner_size}px; object-fit:contain;" />
      </div>
  """


def default_icon_html(color="#007A94", size=ICON_SIZE):
  """Marker for institutions without a logo: colored circle with a school icon."""
  inner_size = int(size * 0.52)
  return f"""
      <div class="icone-instituicao" style="
          --cor:{color};
          width:{size}px; height:{size}px;
          box-sizing:border-box;
          border-radius:50%;
          background:{color};
          border:2.5px solid #ffffff;
          box-shadow:0 0 0 3px {color}55, 0 4px 12px rgba(10,37,64,0.35);
          display:flex; align-items:center; justify-content:center;">
          <svg viewBox="0 0 24 24" width="{inner_size}" height="{inner_size}" fill="#ffffff">
              <path d="M5 13.18v4L12 21l7-3.82v-4L12 17l-7-3.82zM12 3L1 9l11 6 9-4.91V17h2V9L12 3z"/>
          </svg>
      </div>
  """
