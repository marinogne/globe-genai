import streamlit as st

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

