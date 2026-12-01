import pandas as pd
import streamlit as st
import folium

from streamlit_folium import st_folium
from branca.element import MacroElement
from jinja2 import Template
from html import escape

from globe_genai.config import ICON_SIZE, CONTINENTS_COLORS
from globe_genai.data_validation import load_geojson
from globe_genai.institution_dialog import circular_icon_html, default_icon_html, map_icons, institution_key
from globe_genai.styles import apply_map_styles

class ElevarAoPassarMouse(MacroElement):
    """Traz o continente sob o mouse para a frente, para a elevação não ficar escondida atrás dos vizinhos."""
    _template = Template("""
        {% macro script(this, kwargs) %}
        (function () {
            var mapa = {{ this._parent.get_name() }};
            mapa.eachLayer(function (camada) {
                var classe = camada.options && camada.options.className;
                if (classe && classe.indexOf("continente") !== -1) {
                    camada.on("mouseover", function () { camada.bringToFront(); });
                }
            });
        })();
        {% endmacro %}
    """)
    
# Construindo o mapa
def build_map(df_institutions):

    geojson_data = load_geojson()

    mapa = folium.Map(
        location=[10, 0],
        zoom_start=2,
        min_zoom=2,
        tiles=None,
        max_bounds=True,
        min_lat=-85, max_lat=85,
        min_lon=-180, max_lon=180,
        max_bounds_viscosity=1.0,
    )

    apply_map_styles(mapa)

    COR_PADRAO = "#cccccc"

    # Reúne nome e cor de cada continente
    continentes = []
    for feature in geojson_data["features"]:
        props = feature.get("properties", {})
        nome = props.get("CONTINENT", "?")
        cor = CONTINENTS_COLORS.get(nome) or props.get("fill") or COR_PADRAO
        continentes.append((feature, nome, cor))

    # 1) Efeito Aura Neon (por baixo): só contorno largo e borrado
    for feature, nome, cor in continentes:
        folium.GeoJson(
            feature,
            style_function=lambda _f, cor=cor: {
                "fill": False,
                "color": cor,
                "weight": 8,
                "opacity": 0.45,
                "className": "glow",
            },
        ).add_to(mapa)

    # 2) Continentes translúcidos, com contorno fino
    for feature, nome, cor in continentes:
        folium.GeoJson(
            feature,
            name=nome,
            style_function=lambda _f, cor=cor: {
                "fillColor": cor,
                "fillOpacity": 0.28,
                "color": cor,
                "weight": 1.2,
                "opacity": 0.9,
                "className": "continente",
            },
            highlight_function=lambda _f, cor=cor: {
                "fillColor": cor,
                "fillOpacity": 0.72,
                "color": cor,
                "weight": 2.2,
                "opacity": 1,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=["CONTINENT"],
                aliases=["Continente:"],
                sticky=True,
            ),
        ).add_to(mapa)

    # Marcadores das instituições
    icones = map_icons()

    for _, linha in df_institutions.iterrows():
        if pd.isna(linha["lat"]) or pd.isna(linha["lon"]):
            continue

        cor_continente = CONTINENTS_COLORS.get(linha.get("Continent")) or "#007A94"
        caminho_icone = icones.get(institution_key(linha["institution_id"]))

        icone_html = (
            circular_icon_html(caminho_icone, cor_continente)
            or default_icon_html(cor_continente)
        )

        icone = folium.DivIcon(
            html=icone_html,
            icon_size=(ICON_SIZE, ICON_SIZE),
            icon_anchor=(ICON_SIZE // 2, ICON_SIZE // 2),
            class_name="marcador-instituicao",
        )

        folium.Marker(
            location=[linha["lat"], linha["lon"]],
            tooltip=folium.Tooltip(
                f"<b>{escape(str(linha['University / Institute']))}</b><br>"
                f"<span style='opacity:.7; font-size:.85em;'>{escape(str(linha['Country']))}</span>",
                direction="top",
                offset=(0, -ICON_SIZE // 2),
            ),
            icon=icone,
        ).add_to(mapa)

    mapa.add_child(ElevarAoPassarMouse())
    return mapa
  
def render_map(filtered_df):
  # ATENÇÃO: o mapa é reconstruído a CADA execução, de propósito.
  # O st_folium reescreve os `_id` dos elementos do objeto folium ao gerar o
  # script do mapa. Se o mesmo objeto for reaproveitado (ex.: guardado no
  # st.session_state), o script gerado no rerun seguinte vem diferente e a
  # chave do componente muda -> o mapa é recriado quebrado e "some".
  # Com um mapa novo, o script só muda quando os marcadores mudam (filtros),
  # e aí o componente é recriado do jeito certo.
  mapa = build_map(filtered_df)

  st_data = st_folium(
      mapa,
      use_container_width=True,
      height=780,
      key="mapa_instituicoes",
      returned_objects=["last_object_clicked", "last_object_clicked_count"],
  ) or {}

  ponto = st_data.get("last_object_clicked")
  contagem = st_data.get("last_object_clicked_count")

  # Sem clique registrado (mapa recém-criado, por exemplo após mudar um
  # filtro): libera o próximo clique, mesmo que seja no mesmo ícone.
  if not ponto or "lat" not in ponto or "lng" not in ponto:
      st.session_state.pop("ultimo_clique_tratado", None)
      return None

  latitude = ponto["lat"]
  longitude = ponto["lng"]

  # O contador sobe a cada clique, então clicar de novo no mesmo ícone
  # (depois de fechar o modal) também abre o modal outra vez, enquanto
  # reruns causados por outros widgets (ex.: digitar na busca) não reabrem.
  clique = (contagem, latitude, longitude)
  if st.session_state.get("ultimo_clique_tratado") == clique:
      return None

  selecionada = filtered_df[
      ((filtered_df["lat"] - latitude).abs() < 0.000001)
      & ((filtered_df["lon"] - longitude).abs() < 0.000001)
  ]

  # Clique em um continente (e não em um ícone): nada a abrir
  if selecionada.empty:
      return None

  st.session_state["ultimo_clique_tratado"] = clique
  return selecionada.iloc[0]

