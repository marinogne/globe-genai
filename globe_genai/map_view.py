import pandas as pd
import streamlit as st
import folium

from streamlit_folium import st_folium
from branca.element import MacroElement
from jinja2 import Template
from html import escape

from globe_genai.config import ICON_SIZE, CONTINENTS_COLORS
from globe_genai.data_validation import load_geojson
from globe_genai.icons import circular_icon_html, default_icon_html, map_icons
from globe_genai.styles import apply_map_styles
from globe_genai.utils import institution_key

class RaiseOnMouseover(MacroElement):
    """Bring the continent under the mouse to the front so its highlight is not hidden behind neighboring continents."""
    _template = Template("""
        {% macro script(this, kwargs) %}
        (function () {
            var map = {{ this._parent.get_name() }};
            map.eachLayer(function (layer) {
                var className = layer.options && layer.options.className;
                if (className && className.indexOf("continente") !== -1) {
                    layer.on("mouseover", function () { layer.bringToFront(); });
                }
            });
        })();
        {% endmacro %}
    """)


# Building the map
def build_map(df_institutions):
    geojson_data = load_geojson()

    map = folium.Map(
        location=[10, 0],
        zoom_start=2,
        min_zoom=2,
        tiles=None,
        max_bounds=True,
        min_lat=-85, max_lat=85,
        min_lon=-180, max_lon=180,
        max_bounds_viscosity=1.0,
    )

    apply_map_styles(map)

    DEFAULT_COLOR = "#cccccc"

    # Collect the name and color of each continent
    continents = []
    for feature in geojson_data["features"]:
        properties = feature.get("properties", {})
        name = properties.get("CONTINENT", "?")
        color = CONTINENTS_COLORS.get(name) or properties.get("fill") or DEFAULT_COLOR
        continents.append((feature, name, color))

    # 1) Neon glow effect (underneath): only a wide, blurred outline
    for feature, name, color in continents:
        folium.GeoJson(
            feature,
            style_function=lambda _f, color=color: {
                "fill": False,
                "color": color,
                "weight": 8,
                "opacity": 0.45,
                "className": "glow",
            },
        ).add_to(map)

    # 2) Translucent continents with thin outlines
    for feature, name, color in continents:
        folium.GeoJson(
            feature,
            name=name,
            style_function=lambda _f, color=color: {
                "fillColor": color,
                "fillOpacity": 0.28,
                "color": color,
                "weight": 1.2,
                "opacity": 0.9,
                "className": "continente",
            },
            highlight_function=lambda _f, color=color: {
                "fillColor": color,
                "fillOpacity": 0.72,
                "color": color,
                "weight": 2.2,
                "opacity": 1,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=["CONTINENT"],
                aliases=["Continent:"],
                sticky=True,
            ),
        ).add_to(map)

    # Institution markers
    icons = map_icons()

    for _, row in df_institutions.iterrows():
        if pd.isna(row["lat"]) or pd.isna(row["lon"]):
            continue

        continent_color = CONTINENTS_COLORS.get(row.get("Continent")) or "#007A94"
        icon_path = icons.get(institution_key(row["institution_id"]))

        icon_html = (
            circular_icon_html(icon_path, continent_color)
            or default_icon_html(continent_color)
        )

        icon = folium.DivIcon(
            html=icon_html,
            icon_size=(ICON_SIZE, ICON_SIZE),
            icon_anchor=(ICON_SIZE // 2, ICON_SIZE // 2),
            class_name="marcador-instituicao",
        )

        folium.Marker(
            location=[row["lat"], row["lon"]],
            tooltip=folium.Tooltip(
                f"<b>{escape(str(row['University / Institute']))}</b><br>"
                f"<span style='opacity:.7; font-size:.85em;'>{escape(str(row['Country']))}</span>",
                direction="top",
                offset=(0, -ICON_SIZE // 2),
            ),
            icon=icon,
        ).add_to(map)

    map.add_child(RaiseOnMouseover())
    return map


def render_map(filtered_df):
    # IMPORTANT: the map is rebuilt on EVERY execution, intentionally.
    # st_folium rewrites the `_id` values of folium object elements when generating
    # the map script. If the same object is reused (e.g., stored in
    # st.session_state), the script generated on the next rerun is different,
    # and the component key changes -> the map is recreated in a broken state
    # and "disappears".
    # With a new map, the script only changes when the markers change (filters),
    # so the component is recreated correctly.
    map = build_map(filtered_df)

    st_data = st_folium(
        map,
        use_container_width=True,
        height=780,
        key="mapa_instituicoes",
        returned_objects=["last_object_clicked", "last_object_clicked_count"],
    ) or {}

    point = st_data.get("last_object_clicked")
    click_count = st_data.get("last_object_clicked_count")

    # No click registered (for example, when the map has just been created
    # after changing a filter): allow the next click, even if it is on the same icon.
    if not point or "lat" not in point or "lng" not in point:
        st.session_state.pop("ultimo_clique_tratado", None)
        return None

    latitude = point["lat"]
    longitude = point["lng"]

    # The counter increases with each click, so clicking the same icon again
    # (after closing the modal) opens the modal again, while reruns caused by
    # other widgets (e.g., typing in the search field) do not reopen it.
    click = (click_count, latitude, longitude)
    if st.session_state.get("ultimo_clique_tratado") == click:
        return None

    selected = filtered_df[
        ((filtered_df["lat"] - latitude).abs() < 0.000001)
        & ((filtered_df["lon"] - longitude).abs() < 0.000001)
    ]

    # Click on a continent (not an icon): nothing to open
    if selected.empty:
        return None

    st.session_state["ultimo_clique_tratado"] = click
    return selected.iloc[0]