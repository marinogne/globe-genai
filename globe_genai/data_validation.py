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
  # verifica se as colunas lat ou lon estao vazias passando por um filtro que armazena essas linhas vazias
  lat_vazia = institutions["lat"].isna()
  lon_vazia = institutions["lon"].isna()
  linha_vazia = lat_vazia | lon_vazia
  return institutions[linha_vazia]

def find_invalid_coordinates(institutions):
  # verifica se as colunas lat e lon estão fora do padrão número minimo e maximo utilizado, aramazenando em um filtro os que forem True
  lat_invalida = ~institutions["lat"].between(-90, 90) & institutions["lat"].notna()
  lon_invalida = ~institutions["lon"].between(-180, 180) & institutions["lon"].notna()
  coord_fora = lat_invalida | lon_invalida
  return institutions[coord_fora]

def find_researcher_with_unknown_institution(institutions, researchers):
  # faz a verificacao de quais pesquisadores estao com um id inexistente de instituicoes
  pesquisador_orfao = ~researchers["institution_id"].isin(institutions["institution_id"]) & researchers["institution_id"].notna()
  
  return researchers[pesquisador_orfao]

def find_researcher_without_institution(researchers):
  # verifica linhas no qual o pesquisador esta com id de instituicao vaiza
  id_inst_vazio = researchers["institution_id"].isna()
  return researchers[id_inst_vazio]

def find_institution_without_researchers(institutions, researchers):
  # verifica linhas no qual a instituicao não tem nenhum pesquisador alocado
  id_pesq_vazio = ~institutions["institution_id"].isin(researchers["institution_id"]) & institutions["institution_id"].notna()

  return institutions[id_pesq_vazio]

def drop_invalid_rows(institutions, researchers):
  # devolve as tabelas limpas
  sem_coord = find_empty_coordinates(institutions)
  invalidas = find_invalid_coordinates(institutions)
 
  institutions_limpas = institutions[~institutions["institution_id"].isin(sem_coord["institution_id"])
  & ~institutions["institution_id"].isin(invalidas["institution_id"])
  ]

  researchers_limpos = researchers[researchers["institution_id"].isin(institutions_limpas["institution_id"])
  ]

  # devolve duas tabelas novas. as originais não são alteradas.
  return institutions_limpas, researchers_limpos

def build_warnings(institutions, researchers):
  avisos = []
  
  coord_vazia = find_empty_coordinates(institutions)
  if len(coord_vazia) > 0:
    avisos.append({"id": "coordenada_vazia", "texto": f"Foram encontradas {len(coord_vazia)} linhas com coordenadas vazias.", "detalhes": coord_vazia})
    
  coord_invalida = find_invalid_coordinates(institutions)
  if len(coord_invalida) > 0:
    avisos.append({"id": "coordenada_invalida", "texto": f"Foram encontradas {len(coord_invalida)} coordenadas inválidas.", "detalhes": coord_invalida})
    
  pesq_cinsti_inv = find_researcher_with_unknown_institution(institutions, researchers)
  if len(pesq_cinsti_inv) > 0:
    avisos.append({"id": "pesquisador_com_id_de_instituicao_inexistente", "texto": f"Foram encontrados {len(pesq_cinsti_inv)} pesquisadores com ID de Instituições Inexistentes.", "detalhes": pesq_cinsti_inv})
    
  pesq_sinst = find_researcher_without_institution(researchers)
  if len(pesq_sinst) > 0:
    avisos.append({"id": "pesquisador_sem_id_de_instituicao", "texto": f"Foram encontrados {len(pesq_sinst)} pesquisadores sem ID de Instituição.", "detalhes": pesq_sinst})
    
  inst_spesq = find_institution_without_researchers(institutions, researchers)
  if len(inst_spesq) > 0:
    avisos.append({"id": "instituicao_sem_pesquisador_relacionado", "texto": f"Foram encontradas {len(inst_spesq)} instituições sem ID de Pesquisadores Relacionados.", "detalhes": inst_spesq})
  
  return avisos
  
