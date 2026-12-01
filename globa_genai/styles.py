import streamlit as st
import folium
from globa_genai.config import STYLES_PATH, MAP_STYLES_PATH

def apply_styles() -> None:
  css = STYLES_PATH.read_text(encoding="utf-8")
  st.markdown(f"<styless>{css}</styles>", unsafe_allow_html=True)
  
def apply_map_styles(map: folium.Map) -> None:
  css = MAP_STYLES_PATH.read_text(encoding="utf-8")
  map.get_root().header.add_child( # type: ignore
    folium.Element(
        f"""
        <style>
        {css}
        </style>
        """
    )
)
  