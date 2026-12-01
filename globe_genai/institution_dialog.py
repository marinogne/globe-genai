import streamlit as st

from html import escape

from globe_genai.config import CONTINENTS_COLORS
from globe_genai.icons import map_icons, circular_icon_html, default_icon_html
from globe_genai.utils import get_initials, institution_key

# Modal (dialog window)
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