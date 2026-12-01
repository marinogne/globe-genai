import streamlit as st
from PIL import Image

from globe_genai.countries_in_continents import identify_continent
from globe_genai.config import LOGO_PATH
from globe_genai.data_validation import load_data, load_dataframe, build_warnings, drop_invalid_rows
from globe_genai.filters import apply_filters
from globe_genai.institution_dialog import show_institution
from globe_genai.map_view import render_map
from globe_genai.styles import apply_styles

apply_styles()

st.html(
    """
    <style>
    .block-container { max-width: 1100px; }
    </style>
    """
)

# Loading the data
institutions, researchers = load_data()
warnings = build_warnings(institutions, researchers)
df_institutions, df_researchers = drop_invalid_rows(institutions, researchers)
                     # white circle diameter, in pixels

df = load_dataframe()

def show_warnings(warnings):
    for warning in warnings:
        show = f"mostrar_{warning['id']}"
        ignore = f"ignorar_{warning['id']}"

        if not st.session_state.get(show, True):
            continue

        # Render the warning inside a container styled with CSS

        with st.container(key=f"avisos_{warning['id']}"):
            st.warning(warning["texto"])
        with st.container(key=f"detalhes_{warning['id']}"):
            with st.expander("View details"):
                st.dataframe(warning["detalhes"])

        if st.button("Ignore", key=ignore):
            st.session_state[show] = False
            st.rerun()

# Display title and logo
logo = Image.open(LOGO_PATH)
image_col, title_col = st.columns([1, 12], vertical_alignment="center")
with image_col:
    st.image(logo, width=80)
with title_col:
    st.markdown(
        '<link href="https://googleapis.com" rel="stylesheet">'
        '<h1 style="color: #0A253F; font-family: \'Plus Jakarta Sans\', sans-serif; font-weight: 700;">Globe GenAI</h1>',
    unsafe_allow_html=True)

# Warnings
show_warnings(warnings)

with st.container(key="descricao"):
    st.markdown("\tThe project consists of developing a *web software* that allows institutions registered in a given `dataset` to be visualized on a world map.")

# Identifying the continent of each institution and saving it in a dataframe
df_institutions_continents = df_institutions.copy()

df_institutions_continents["Continent"] = (
    df_institutions_continents["Country"]
    .apply(identify_continent)
)

# Filter and search interface
with st.container(key="filtros_titulo"):
    st.subheader("Filters and Search", anchor=False)
col1, col2 = st.columns(2)

# Filter options
continents = sorted(
    df_institutions_continents["Continent"].dropna().unique()
)

with col1:
    selected_continent = st.selectbox(
        "Continent",
        ["All"] + continents,
        key="filtro_continente"
    )

# Show only the countries in the selected continent
df_country_options = df_institutions_continents

if selected_continent != "All":
    df_country_options = df_country_options[
        df_country_options["Continent"] == selected_continent
    ]

countries = sorted(
    df_country_options["Country"].dropna().unique()
)

# Reset the country filter when the continent changes
if st.session_state.get("previous_continent") != selected_continent:
    st.session_state["filtro_pais"] = "All"
    st.session_state["previous_continent"] = selected_continent

with col2:
    selected_country = st.selectbox(
        "Region / Country",
        ["All"] + countries,
        key="filtro_pais"
    )

search = st.text_input(
    "Search for a researcher, continent or university",
    placeholder="Type a name, continent or university...",
    key="filtro_pesquisa",
)

filtered_df = apply_filters(
    df_institutions_continents,
    df_researchers,
    selected_continent,
    selected_country,
    search
)

# Display the results
st.caption(
    f"{len(filtered_df)} institutions found"
)

if filtered_df.empty:
    st.info(
        "No institutions found for the selected filters."
    )

# Collapsible menu
if "country_menu" not in st.session_state:
    st.session_state["country_menu"] = None

def open_country(country):
    st.session_state["country_menu"] = country

def go_back():
    st.session_state["country_menu"] = None

@st.fragment
def regions_menu(df_inst, df_researchers):
    df_pi = df_researchers.merge(df_inst, on="institution_id", how="inner")

    researchers_by_country = df_pi.groupby("Country")["researcher_id"].nunique()
    menu_countries = sorted(df_inst["Country"].dropna().unique())

    if st.session_state["country_menu"] not in menu_countries:
        st.session_state["country_menu"] = None

    open_country_name = st.session_state["country_menu"]

    with st.container(key="regions_menu", horizontal_alignment="right"):
        with st.popover("More information"):

            if open_country_name is None:
                st.subheader("All regions")
                st.caption(
                    f"{df_pi['researcher_id'].nunique()} researchers · "
                    f"{df_inst['institution_id'].nunique()} institutions · "
                    f"{df_inst['Country'].nunique()} countries"
                )

                with st.container(height=420, border=False):
                    for country in menu_countries:
                        st.button(
                            f"{country} · {int(researchers_by_country.get(country, 0))}",
                            key=f"pais_{country}",
                            on_click=open_country,
                            args=(country,),
                            width="stretch",
                        )

            else:
                st.button(
                    "← All regions",
                    key="voltar_menu",
                    on_click=go_back,
                )

                country_institutions = df_inst[df_inst["Country"] == open_country_name]
                country_researchers = df_pi[df_pi["Country"] == open_country_name]
                continent = ", ".join(
                    sorted(country_institutions["Continent"].dropna().unique())
                )

                st.subheader(open_country_name)
                st.caption(
                    f"{country_researchers['researcher_id'].nunique()} researchers · "
                    f"{country_institutions['institution_id'].nunique()} institutions · "
                    f"{continent or '-'}"
                )

                with st.container(height=420, border=False):
                    for _, institution in country_institutions.sort_values(
                        "University / Institute"
                    ).iterrows():
                        names = (
                            country_researchers[
                                country_researchers["institution_id"]
                                == institution["institution_id"]
                            ]["Research Name"]
                            .dropna()
                            .astype(str)
                            .str.strip()
                            .sort_values()
                            .tolist()
                        )
                        st.markdown(f"**{institution['University / Institute']}**")
                        if names:
                            st.markdown("\n".join(f"- {name}" for name in names))
                        else:
                            st.caption("No information found.")


regions_menu(filtered_df, df_researchers)

selected_institution = render_map(filtered_df)

if selected_institution is not None:
    show_institution(
        selected_institution,
        df_researchers
    )