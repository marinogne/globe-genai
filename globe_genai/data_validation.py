import pandas as pd
import streamlit as st
import json

from globe_genai.config import DATA_DIR, CONTINENTS_GEOJSON 

def load_data():
  institutions = pd.read_csv(DATA_DIR / "processed" / "institutions.csv")
  researchers = pd.read_csv(DATA_DIR / "processed" / "researchers.csv")
  return institutions, researchers

@st.cache_data
def load_dataframe():
  return pd.read_excel(DATA_DIR / "raw" / "institutions_and_researchers.xlsx")

@st.cache_data
def load_geojson():
  with open(CONTINENTS_GEOJSON, "r", encoding="utf-8") as f:
      return json.load(f)

def find_empty_coordinates(institutions):
  # Checks whether the lat or lon columns contain empty values by creating a filter that stores those rows
  empty_latitude = institutions["lat"].isna()
  empty_longitude = institutions["lon"].isna()
  empty_rows = empty_latitude | empty_longitude
  return institutions[empty_rows]

def find_invalid_coordinates(institutions):
  # Checks whether the lat and lon columns contain values outside the minimum and maximum allowed ranges, storing matching rows in a filter
  invalid_latitude = ~institutions["lat"].between(-90, 90) & institutions["lat"].notna()
  invalid_longitude = ~institutions["lon"].between(-180, 180) & institutions["lon"].notna()
  invalid_coordinates = invalid_latitude | invalid_longitude
  return institutions[invalid_coordinates]

def find_researcher_with_unknown_institution(institutions, researchers):
  # Checks which researchers have a non-existent institution ID
  orphan_researcher = ~researchers["institution_id"].isin(institutions["institution_id"]) & researchers["institution_id"].notna()

  return researchers[orphan_researcher]

def find_researcher_without_institution(researchers):
  # Checks for rows where the researcher's institution ID is empty
  empty_institution_id = researchers["institution_id"].isna()
  return researchers[empty_institution_id]

def find_institution_without_researchers(institutions, researchers):
  # Checks for rows where the institution has no associated researchers
  empty_researcher_id = ~institutions["institution_id"].isin(researchers["institution_id"]) & institutions["institution_id"].notna()

  return institutions[empty_researcher_id]

def drop_invalid_rows(institutions, researchers):
  # Returns the cleaned tables
  missing_coordinates = find_empty_coordinates(institutions)
  invalid_coordinates = find_invalid_coordinates(institutions)

  cleaned_institutions = institutions[~institutions["institution_id"].isin(missing_coordinates["institution_id"])
  & ~institutions["institution_id"].isin(invalid_coordinates["institution_id"])
  ]

  cleaned_researchers = researchers[researchers["institution_id"].isin(cleaned_institutions["institution_id"])
  ]

  # Returns two new tables. The original tables are not modified.
  return cleaned_institutions, cleaned_researchers

def build_warnings(institutions, researchers):
  warnings = []

  empty_coordinates = find_empty_coordinates(institutions)
  if len(empty_coordinates) > 0:
      warnings.append({"id": "coordenada_vazia", "texto": f"Found {len(empty_coordinates)} rows with empty coordinates.", "detalhes": empty_coordinates})

  invalid_coordinates = find_invalid_coordinates(institutions)
  if len(invalid_coordinates) > 0:
      warnings.append({"id": "coordenada_invalida", "texto": f"Found {len(invalid_coordinates)} invalid coordinates.", "detalhes": invalid_coordinates})

  researcher_with_invalid_institution = find_researcher_with_unknown_institution(institutions, researchers)
  if len(researcher_with_invalid_institution) > 0:
      warnings.append({"id": "pesquisador_com_id_de_instituicao_inexistente", "texto": f"Found {len(researcher_with_invalid_institution)} researchers with non-existent institution IDs.", "detalhes": researcher_with_invalid_institution})

  researcher_without_institution = find_researcher_without_institution(researchers)
  if len(researcher_without_institution) > 0:
      warnings.append({"id": "pesquisador_sem_id_de_instituicao", "texto": f"Found {len(researcher_without_institution)} researchers without an institution ID.", "detalhes": researcher_without_institution})

  institution_without_researchers = find_institution_without_researchers(institutions, researchers)
  if len(institution_without_researchers) > 0:
      warnings.append({"id": "instituicao_sem_pesquisador_relacionado", "texto": f"Found {len(institution_without_researchers)} institutions without associated researcher IDs.", "detalhes": institution_without_researchers})

  return warnings