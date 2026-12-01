import base64
import io
import streamlit as st

from pathlib import Path
from PIL import Image

from html import escape

from globe_genai.config import ICONS_DIR, ICON_EXTENSIONS, ICON_SIZE, CONTINENTS_COLORS

# Modal (dialog window)
def get_initials(name):
  """'Ada Lovelace' -> 'AL'; single-word names return only the initial."""
  parts = name.split()
  if not parts:
      return "?"
  if len(parts) == 1:
      return parts[0][0].upper()
  return (parts[0][0] + parts[-1][0]).upper()

def institution_key(value):
  """Normalize the ID (0, 0.0, '0') to the same text key used in the filename."""
  try:
      return str(int(float(value)))
  except (TypeError, ValueError):
      return str(value).strip()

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


@st.dialog("Informations about the institution", dismissible=True)
def show_institution(institution, df_researchers):
  continent = institution.get("Continent") or ""
  color = CONTINENTS_COLORS.get(continent) or "#007A94"

  path = map_icons().get(institution_key(institution["institution_id"]))
  logo = circular_icon_html(path, color, 64) or default_icon_html(color, 64)

  # IMPORTANT: do not leave blank lines inside the HTML, or Markdown will break it
  continent_chip = (
      f'<span class="chip-continente">{escape(continent)}</span>' if continent else ""
  )
  st.markdown(
      f'<div class="modal-cabecalho" style="--cor:{color};">'
      f'{logo}'
      f'<div>'
      f'<div class="modal-nome">{escape(str(institution["University / Institute"]))}</div>'
      f'<div class="modal-meta">'
      f'<span class="chip-pais">📍 {escape(str(institution["Country"]))}</span>'
      f'{continent_chip}'
      f'</div></div></div>',
      unsafe_allow_html=True,
  )

  researchers = df_researchers[
      df_researchers["institution_id"].astype(str)
      == str(institution["institution_id"])
  ]
  names = sorted(
      {
          name.strip()
          for name in researchers["Research Name"].dropna().astype(str)
          if name.strip()
      },
      key=str.lower,
  )

  st.markdown(
      f'<div class="modal-secao">Researchers <span class="contagem">{len(names)}</span></div>',
      unsafe_allow_html=True,
  )

  if not names:
      st.markdown(
          '<div class="modal-vazio">No researchers found.</div>',
          unsafe_allow_html=True,
      )
  else:
      items = "".join(
          f'<li><span class="avatar" style="background:{color};">{escape(get_initials(name))}</span>'
          f'<span>{escape(name)}</span></li>'
          for name in names
      )
      st.markdown(
          f'<ul class="lista-pesquisadores">{items}</ul>',
          unsafe_allow_html=True,
      )