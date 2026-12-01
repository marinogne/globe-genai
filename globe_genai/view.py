import streamlit as st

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