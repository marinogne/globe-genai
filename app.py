import base64
import io
import json
from pathlib import Path

import pandas as pd
import folium
import streamlit as st
from streamlit_folium import st_folium
from globe_genai.data_validation import carregarDados, montarAvisos, limparLinhasInvalidas
from globe_genai.countries_in_continents import identificar_continente
from PIL import Image

import re
from branca.element import MacroElement
from jinja2 import Template

from html import escape

PALETA_CONTINENTES = {
    "North America": "#7C83FD",
    "South America": "#2FBF8F",
    "Europe": "#4FA3F7",
    "Africa": "#F2A65A",
    "Asia": "#F26D85",
    "Oceania": "#2EC4B6",
    "Australia": "#2EC4B6",
    "Antarctica": "#9FB3C8",
}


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

def aplicarEstilos():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600&family=Plus+Jakarta+Sans:wght@700&display=swap');
    /*Aviso Inicial*/
        /* Retângulo arredondado*/
    [class*="st-key-avisos_"] [data-testid="stAlert"],
    [class*="st-key-avisos_"] [data-testid="stAlert"] > div {
        background-color: #354b62 !important;   /* cor do fundo */
        border: 1px solid #007A94;              /* borda opcional */
        border-radius: 0.5rem;
    }

        /* Texto dentro do aviso */
    [class*="st-key-avisos_"] [data-testid="stAlert"] p,
    [class*="st-key-avisos_"] [data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
        color: #FFFFFF !important;              /* cor do texto */
    }

        /* Fundo do container (qualquer key que comece com "aviso_") */
    [class*="st-key-aviso_"] {
        background-color: #E8F4FD;
        padding: 1rem;
        border-radius: 0.5rem;
    }

    /*Botão Ignorar*/
        /* Fundo do botão (qualquer key que comece com "ignorar_") */
    [class*="st-key-ignorar_"] button {
        background-color: #00E676;
        color: white;
        border: none;
    }
    [class*="st-key-ignorar_"] button:hover {
        background-color: #09A869;
        color: white;
    }

    /* Tabela ver mais*/
        /* Caixa do expander */
    [class*="st-key-detalhes_"] [data-testid="stExpander"] details {
        background-color: #DBFBEC;
        border: 1px solid #7C5CFF;
        border-radius: 0.5rem;
    }

        /* Título ("Ver mais") */
    [class*="st-key-detalhes_"] [data-testid="stExpander"] summary p {
        color: #0A2540;
        font-family: 'Poppins', sans-serif;
        font-size: 1.05rem;
        font-weight: 600;
    }

    /*Texto Descrição*/
    .st-key-descricao p {
    color: #1B2A3A;
    font-family: 'Poppins', sans-serif;
    font-size: 1.1rem;
    }

    /*Filtro de Pesquisa*/
        /*Subtitulo Filters and Search*/
    .st-key-filtros_titulo h3 {
        color: #0A2540;
        font-family: 'Poppins', sans-serif;
        font-size: 2rem;
        font-weight: 600;
    }

    /* Filtros (dropdowns) */
        /* Rótulo ("Continent") */
    [class*="st-key-filtro_"] label p {
        color: #0A2540;
        font-family: 'Poppins', sans-serif;
        font-weight: 600;
    }

        /* Caixa fechada (fundo e borda) */
    [class*="st-key-filtro_"] [role="combobox"],
    [class*="st-key-filtro_"] div:has(> [role="combobox"]) {
        background-color: #DBFBEC !important;
        border-radius: 0.5rem !important;
    }
    [class*="st-key-filtro_"] [role="combobox"] {
        border: 1px solid #7FE3FF !important;
    }

        /* Texto e elementos internos */
    [class*="st-key-filtro_"] [role="combobox"] * {
        color: #0A2540 !important;
        font-family: 'Poppins', sans-serif !important;
        background-color: transparent !important;
    }

        /* Setinha */
    [class*="st-key-filtro_"] [role="combobox"] svg {
        fill: #0A2540 !important;
    }

        /* Lista de opções (quando abre) */
    [role="listbox"] {
        background-color: #F4F5F7 !important;   /* cinza fantasma */
    }

        /* Estado normal: letra escura */
    [role="listbox"] [role="option"],
    [role="listbox"] [role="option"] * {
        color: #0A2540 !important;
        font-family: 'Poppins', sans-serif !important;
        background-color: transparent !important;
    }

        /* Mouse em cima: fundo escuro e letra branca */
    [role="listbox"] [role="option"]:hover,
    [role="listbox"] [role="option"]:hover * {
        background-color: #0A2540 !important;
        color: #FFFFFF !important;
    }

    /* Menu retrátil */
        /* Botão que abre o popover */
    .st-key-menu_regioes [data-testid="stPopover"] button {
        background-color: #00E676;
        color: #FFFFFF;
        border: none;
        font-family: 'Poppins', sans-serif;
        font-weight: 600;
    }
    .st-key-menu_regioes [data-testid="stPopover"] button:hover {
        background-color: #09A869;
        color: white;
    }

        /* Painel que abre (fundo e borda) */
    [data-testid="stPopoverBody"] {
        background-color: #DBFBEC;
        border: 1px solid #007A94;
        border-radius: 0.5rem;
    }

        /* Título (nome do país / "All regions") */
    [data-testid="stPopoverBody"] h3 {
        color: #0A2540;
        font-family: 'Poppins', sans-serif;
        font-weight: 600;
    }

        /* Legenda (contagem de pesquisadores, instituições...) */
    [data-testid="stPopoverBody"] [data-testid="stCaptionContainer"] {
        color: #354b62;
        font-family: 'Poppins', sans-serif;
    }

        /* Texto das instituições e lista de pesquisadores */
    [data-testid="stPopoverBody"] [data-testid="stMarkdown"] p,
    [data-testid="stPopoverBody"] [data-testid="stMarkdown"] li {
        color: #0A2540;
        font-family: 'Poppins', sans-serif;
    }

        /* Botões de países e botão voltar */
    [class*="st-key-pais_"] button,
    .st-key-voltar_menu button {
        background-color: #FFFFFF;
        color: #0A2540;
        border: 1px solid #007A94;
        font-family: 'Poppins', sans-serif;
        justify-content: flex-start;   /* texto alinhado à esquerda */
    }
    [class*="st-key-pais_"] button:hover,
    .st-key-voltar_menu button:hover {
        background-color: #354B62;
        color: #FFFFFF;
    }

    /* Campo de pesquisa */
        /* Caixa (fundo e borda) */
    [class*="st-key-filtro_pesquisa"] [data-testid="stTextInputRootElement"] {
        background-color: #DBFBEC !important;
        border: 1px solid #007A94 !important;
        border-radius: 0.5rem !important;
    }

        /* Elementos internos transparentes, para o fundo de fora aparecer */
    [class*="st-key-filtro_pesquisa"] [data-testid="stTextInputRootElement"] div {
        background-color: transparent !important;
    }

        /* Texto digitado */
    [class*="st-key-filtro_pesquisa"] input {
        background-color: transparent !important;
        color: #0A2540 !important;
        font-family: 'Poppins', sans-serif !important;
    }

        /* Texto de exemplo (placeholder) */
    [class*="st-key-filtro_pesquisa"] input::placeholder {
        color: #5B7083 !important;
        opacity: 1;
    }

        /* Quando o campo está selecionado (clicado) */
    [class*="st-key-filtro_pesquisa"] [data-testid="stTextInputRootElement"]:focus-within {
        border-color: #043f77 !important;
        box-shadow: 0 0 0 1px #09A869 !important;
    }

    /* ===== Modal (st.dialog) ===== */
    /* Fundo escurecido e desfocado atrás do modal */
    div[data-testid="stDialog"] {
        background-color: rgba(10, 37, 64, 0.45) !important;
        backdrop-filter: blur(4px);
    }

        /* Caixa do modal */
    div[data-testid="stDialog"] div[role="dialog"] {
        background: linear-gradient(180deg, #FFFFFF 0%, #F1FDF7 100%);
        border: 1px solid #007A94;
        border-radius: 1rem;
        box-shadow: 0 20px 50px rgba(10, 37, 64, 0.35);
        font-family: 'Poppins', sans-serif;
    }

        /* Título e botão de fechar */
    div[data-testid="stDialog"] div[role="dialog"] h2 {
        color: #0A2540;
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 700;
        font-size: 1.25rem;
    }
    div[data-testid="stDialog"] button[aria-label="Close"] {
        color: #0A2540;
        border-radius: 50%;
    }
    div[data-testid="stDialog"] button[aria-label="Close"]:hover {
        background-color: #DBFBEC;
        color: #007A94;
    }

        /* Cabeçalho da instituição (logo + nome + chips) */
    .modal-cabecalho {
        display: flex;
        align-items: center;
        gap: 1rem;
        padding: 1rem;
        margin-bottom: 1.25rem;
        background: #DBFBEC;
        border: 1px solid #7FE3FF;
        border-left: 6px solid var(--cor);
        border-radius: 0.75rem;
    }
    .modal-nome {
        color: #0A2540;
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 700;
        font-size: 1.3rem;
        line-height: 1.25;
        margin-bottom: 0.4rem;
    }
    .modal-meta { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .chip-pais, .chip-continente {
        font-family: 'Poppins', sans-serif;
        font-size: 0.8rem;
        font-weight: 600;
        padding: 0.15rem 0.65rem;
        border-radius: 999px;
    }
    .chip-pais { background: #FFFFFF; color: #0A2540; border: 1px solid #007A94; }
    .chip-continente { background: var(--cor); color: #FFFFFF; }

        /* Seção "Researchers" */
    .modal-secao {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.6rem;
        color: #0A2540;
        font-family: 'Poppins', sans-serif;
        font-weight: 600;
        font-size: 1.05rem;
    }
    .modal-secao .contagem {
        background: #0A2540;
        color: #FFFFFF;
        font-size: 0.75rem;
        padding: 0.05rem 0.6rem;
        border-radius: 999px;
    }

        /* Lista de pesquisadores */
    .lista-pesquisadores {
        list-style: none;
        margin: 0;
        padding: 0 0.25rem 0 0;
        max-height: 320px;
        overflow-y: auto;
        display: flex;
        flex-direction: column;
        gap: 0.4rem;
    }
    .lista-pesquisadores li {
        display: flex;
        align-items: center;
        gap: 0.7rem;
        margin: 0;
        padding: 0.45rem 0.7rem;
        background: #FFFFFF;
        border: 1px solid #7FE3FF;
        border-radius: 0.6rem;
        color: #0A2540;
        font-family: 'Poppins', sans-serif;
        transition: transform 0.2s ease, background-color 0.2s ease, border-color 0.2s ease;
    }
    .lista-pesquisadores li:hover {
        background: #DBFBEC;
        border-color: #007A94;
        transform: translateX(3px);
    }
    .lista-pesquisadores .avatar {
        flex: 0 0 auto;
        width: 32px;
        height: 32px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #FFFFFF;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .modal-vazio {
        padding: 0.8rem 1rem;
        background: #FFFFFF;
        border: 1px dashed #007A94;
        border-radius: 0.6rem;
        color: #354b62;
        font-family: 'Poppins', sans-serif;
    }
    </style>
    """, unsafe_allow_html=True)

#Aplica os estilos de imediato.
aplicarEstilos()

st.html(
    """
    <style>
    .block-container { max-width: 1100px; }
    </style>
    """
)

# Carregamento dos dados
institutions, researchers = carregarDados()
avisos = montarAvisos(institutions, researchers)
df_institutions, df_researchers = limparLinhasInvalidas(institutions, researchers)

DATA_PATH = "./data"
ICONS_PATH = Path(DATA_PATH) / "icons"      # ./data/icons/[ID_DA_INSTITUIÇÃO].[EXTENSÃO]
EXTENSOES_ICONE = {".png", ".svg", ".jpg", ".jpeg", ".webp", ".gif", ".ico"}
TAMANHO_ICONE = 44                          # diâmetro do círculo branco, em pixels

@st.cache_data
def carregar_dados():
    return pd.read_excel(DATA_PATH + "/institutions-and-researchers.xlsx")

df = carregar_dados()


@st.cache_data
def carregar_geojson():
    with open("continents.geojson", "r", encoding="utf-8") as f:
        return json.load(f)


def mostrarAvisos(avisos):
    for aviso in avisos:
        mostrar = f"mostrar_{aviso['id']}"
        ignorar = f"ignorar_{aviso['id']}"

        if not st.session_state.get(mostrar, True):
            continue

        #Renderiza Aviso dentro de um container que recebe o CSS
        
        with st.container(key=f"avisos_{aviso['id']}"):
            st.warning(aviso["texto"])
        with st.container(key=f"detalhes_{aviso['id']}"):
            with st.expander("Ver mais"):
                st.dataframe(aviso["detalhes"])

        if st.button("Ignorar", key=ignorar):
            st.session_state[mostrar] = False
            st.rerun()

#Exibir titulo e logo
logo = Image.open("Globe-genAiLogo-removebg-preview.png")
col_Imagem, col_Titulo = st.columns([1, 12], vertical_alignment="center")
with col_Imagem:
    st.image(logo, width=80)
with col_Titulo:
    st.markdown(
        '<link href="https://googleapis.com" rel="stylesheet">'
        '<h1 style="color: #0A253F; font-family: \'Plus Jakarta Sans\', sans-serif; font-weight: 700;">Globe GenAI</h1>',
    unsafe_allow_html=True)
    
# --- ÍCONES DAS INSTITUIÇÕES ---------------------------------------------------

def chave_instituicao(valor):
    """Normaliza o ID (0, 0.0, '0') para a mesma chave de texto usada no nome do arquivo."""
    try:
        return str(int(float(valor)))
    except (TypeError, ValueError):
        return str(valor).strip()


def mapear_icones():
    """Varre ./data/icons e devolve {id_da_instituicao: caminho_do_arquivo}."""
    if not ICONS_PATH.is_dir():
        return {}

    icones = {}
    for arquivo in sorted(ICONS_PATH.iterdir()):
        if arquivo.is_file() and arquivo.suffix.lower() in EXTENSOES_ICONE:
            icones.setdefault(arquivo.stem, arquivo)
    return icones


# O cache usa o caminho + data de modificação, então trocar um ícone atualiza o mapa
@st.cache_data(show_spinner=False)
def carregar_icone_base64(caminho, modificado_em):
    """Lê a imagem e devolve um data URI (ou None se o arquivo estiver corrompido).

    Imagens raster são reduzidas para no máximo 96 px para o mapa não ficar pesado
    com centenas de logos grandes embutidas no HTML.
    """
    try:
        caminho = Path(caminho)

        if caminho.suffix.lower() == ".svg":
            dados = base64.b64encode(caminho.read_bytes()).decode("ascii")
            return f"data:image/svg+xml;base64,{dados}"

        with Image.open(caminho) as imagem:
            imagem = imagem.convert("RGBA")
            imagem.thumbnail((96, 96), Image.LANCZOS)
            buffer = io.BytesIO()
            imagem.save(buffer, format="PNG")

        dados = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/png;base64,{dados}"
    except Exception:
        return None


def icone_circular_html(caminho, cor="#007A94", tamanho=TAMANHO_ICONE):
    """Logo da instituição dentro de um círculo branco com anel na cor do continente."""
    if caminho is None:
        return None

    uri = carregar_icone_base64(str(caminho), caminho.stat().st_mtime)
    if uri is None:
        return None

    interno = int(tamanho * 0.68)
    return f"""
        <div class="icone-instituicao" style="
            --cor:{cor};
            width:{tamanho}px; height:{tamanho}px;
            box-sizing:border-box;
            border-radius:50%;
            background:#ffffff;
            border:2.5px solid {cor};
            box-shadow:0 0 0 3px {cor}33, 0 4px 12px rgba(10,37,64,0.35);
            display:flex; align-items:center; justify-content:center;
            overflow:hidden;">
            <img src="{uri}"
                 style="width:{interno}px; height:{interno}px; object-fit:contain;" />
        </div>
    """


def icone_padrao_html(cor="#007A94", tamanho=TAMANHO_ICONE):
    """Marcador para instituições sem logo: círculo colorido com um ícone de escola."""
    interno = int(tamanho * 0.52)
    return f"""
        <div class="icone-instituicao" style="
            --cor:{cor};
            width:{tamanho}px; height:{tamanho}px;
            box-sizing:border-box;
            border-radius:50%;
            background:{cor};
            border:2.5px solid #ffffff;
            box-shadow:0 0 0 3px {cor}55, 0 4px 12px rgba(10,37,64,0.35);
            display:flex; align-items:center; justify-content:center;">
            <svg viewBox="0 0 24 24" width="{interno}" height="{interno}" fill="#ffffff">
                <path d="M5 13.18v4L12 21l7-3.82v-4L12 17l-7-3.82zM12 3L1 9l11 6 9-4.91V17h2V9L12 3z"/>
            </svg>
        </div>
    """

# --- FIM ÍCONES ----------------------------------------------------------------
 
#Avisos
mostrarAvisos(avisos)
with st.container(key="descricao"):
    st.markdown("\tO projeto consiste na elaboração de um *software web* que permita a visualização em um mapa mundi das instituições registradas em um determinado `dataset`.")

# Modal (janela de diálogo dialog)
def iniciais(nome):
    """'Ada Lovelace' -> 'AL'; nomes de uma palavra só viram a inicial."""
    partes = nome.split()
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][0].upper()
    return (partes[0][0] + partes[-1][0]).upper()


@st.dialog("Informations about the institution", dismissible=True)
def mostrar_instituicao(instituicao):
    continente = instituicao.get("Continent") or ""
    cor = PALETA_CONTINENTES.get(continente) or "#007A94"

    caminho = mapear_icones().get(chave_instituicao(instituicao["institution_id"]))
    logo = icone_circular_html(caminho, cor, 64) or icone_padrao_html(cor, 64)

    # IMPORTANTE: sem linhas em branco dentro do HTML, senão o markdown o quebra
    chip_continente = (
        f'<span class="chip-continente">{escape(continente)}</span>' if continente else ""
    )
    st.markdown(
        f'<div class="modal-cabecalho" style="--cor:{cor};">'
        f'{logo}'
        f'<div>'
        f'<div class="modal-nome">{escape(str(instituicao["University / Institute"]))}</div>'
        f'<div class="modal-meta">'
        f'<span class="chip-pais">📍 {escape(str(instituicao["Country"]))}</span>'
        f'{chip_continente}'
        f'</div></div></div>',
        unsafe_allow_html=True,
    )

    pesquisadores = df_researchers[
        df_researchers["institution_id"].astype(str)
        == str(instituicao["institution_id"])
    ]
    nomes = sorted(
        {
            n.strip()
            for n in pesquisadores["Research Name"].dropna().astype(str)
            if n.strip()
        },
        key=str.lower,
    )

    st.markdown(
        f'<div class="modal-secao">Researchers <span class="contagem">{len(nomes)}</span></div>',
        unsafe_allow_html=True,
    )

    if not nomes:
        st.markdown(
            '<div class="modal-vazio">No researchers found.</div>',
            unsafe_allow_html=True,
        )
    else:
        itens = "".join(
            f'<li><span class="avatar" style="background:{cor};">{escape(iniciais(n))}</span>'
            f'<span>{escape(n)}</span></li>'
            for n in nomes
        )
        st.markdown(
            f'<ul class="lista-pesquisadores">{itens}</ul>',
            unsafe_allow_html=True,
        )
        
# Identificando o continente de cada instituição e salvando num df
df_institutions_continents = df_institutions.copy()

df_institutions_continents["Continent"] = (
    df_institutions_continents["Country"]
    .apply(identificar_continente)
)

# Interface do filtro e pesquisa
with st.container(key="filtros_titulo"):
    st.subheader("Filters and Search", anchor=False)
col1, col2 = st.columns(2)

# Opções dos filtros
continentes = sorted(
    df_institutions_continents["Continent"].dropna().unique()
)

with col1:
    continente_selecionado = st.selectbox(
        "Continent",
        ["Todos"] + continentes,
        key="filtro_continente"
    )

# Mostra somente os países do continente selecionado
df_opcoes_pais = df_institutions_continents

if continente_selecionado != "Todos":
    df_opcoes_pais = df_opcoes_pais[
        df_opcoes_pais["Continent"] == continente_selecionado
    ]

paises = sorted(
    df_opcoes_pais["Country"].dropna().unique()
)

# Ao trocar o continente, reinicia o filtro de país
if st.session_state.get("continente_anterior") != continente_selecionado:
    st.session_state["filtro_pais"] = "Todos"
    st.session_state["continente_anterior"] = continente_selecionado

with col2:
    pais_selecionado = st.selectbox(
        "Region / Country",
        ["Todos"] + paises,
        key="filtro_pais"
    )

pesquisa = st.text_input(
    "Search for a researcher, continent or university",
    placeholder="Type a name, continent or university...",
    key="filtro_pesquisa",
)

# O que o filtro faz em cada caso
def aplicar_filtros(df_institutions, df_researchers, continente, pais, pesquisa):
    
    df_filtrado = df_institutions.copy()

    if continente != "Todos":
        df_filtrado = df_filtrado[df_filtrado["Continent"] == continente]

    if pais != "Todos":
        df_filtrado = df_filtrado[df_filtrado["Country"] == pais]

    termo = pesquisa.strip()

    # Verificando quais instituições cumprem o filtro
    if termo:
        nomes_instituicoes = (df_filtrado["University / Institute"].fillna("").astype(str))
        nomes_continentes = (df_filtrado["Continent"].fillna("").astype(str))

        instituicoes_encontradas = (
            nomes_instituicoes.str.contains(termo,case=False,na=False)
            |
            nomes_continentes.str.contains(termo,case=False,na=False)
        )

        ids_instituicoes = set(
            df_filtrado.loc[instituicoes_encontradas,"institution_id"].dropna()
        )

        ids_disponiveis = set(
            df_filtrado["institution_id"].dropna()
        )

        pesquisadores_disponiveis = df_researchers[
            df_researchers["institution_id"].isin(ids_disponiveis)
        ]

        pesquisadores_encontrados = (
            pesquisadores_disponiveis["Research Name"]
            .fillna("")
            .astype(str)
            .str.contains(
                termo,
                case=False,
                regex=False,
                na=False
            )
        )

        ids_pesquisadores = set(
            pesquisadores_disponiveis.loc[
                pesquisadores_encontrados,
                "institution_id"
            ].dropna()
        )

        ids_encontrados = ids_instituicoes | ids_pesquisadores

        df_filtrado = df_filtrado[
            df_filtrado["institution_id"].isin(ids_encontrados)
        ]

    return df_filtrado

df_filtrado = aplicar_filtros(
    df_institutions_continents,
    df_researchers,
    continente_selecionado,
    pais_selecionado,
    pesquisa
)

# Mostrando o resultado
st.caption(
    f"{len(df_filtrado)} institutions found"
)

if df_filtrado.empty:
    st.info(
        "No institutions found for the selected filters."
    )


# Construindo o mapa
def construir_mapa(df_institutions):

    geojson_data = carregar_geojson()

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

    mapa.get_root().header.add_child(
        folium.Element(
            """
            <style>
            @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600&display=swap');

            /* Oceano: cinza-azulado bem claro, com degradê suave */
            .leaflet-container {
                background: radial-gradient(circle at 50% 35%, #F6F8FB 0%, #E6ECF2 100%);
            }

            /* Aura: camada só de contorno, borrada, sem receber o mouse */
            .glow {
                filter: blur(5px);
                pointer-events: none !important;
            }

            /* Continentes: elevação ao passar o mouse */
            .continente {
                cursor: pointer;
                transition: transform 0.25s ease, filter 0.25s ease, fill-opacity 0.25s ease;
            }
            .continente:hover {
                transform: translate(-2px, -5px);
                filter: drop-shadow(4px 10px 8px rgba(10, 37, 64, 0.35));
            }

            /* Tooltips com aspecto de vidro */
            .leaflet-tooltip {
                background: rgba(255, 255, 255, 0.75);
                backdrop-filter: blur(6px);
                border: 1px solid rgba(255, 255, 255, 0.8);
                border-radius: 8px;
                box-shadow: 0 4px 14px rgba(10, 37, 64, 0.15);
                color: #0A2540;
                font-family: 'Poppins', sans-serif;
            }

            /* Ícones das instituições: sobem e brilham na cor do continente */
            .marcador-instituicao { cursor: pointer; }
            .marcador-instituicao .icone-instituicao {
                transition: transform 0.25s ease, filter 0.25s ease;
            }
            .marcador-instituicao:hover {
                z-index: 100000 !important;
            }
            .marcador-instituicao:hover .icone-instituicao {
                transform: translateY(-4px) scale(1.3);
                filter: drop-shadow(0 8px 6px rgba(10, 37, 64, 0.35))
                        drop-shadow(0 0 8px var(--cor));
            }

            /* Tooltips: sem a setinha e com quebra de linha para nomes longos */
            .leaflet-tooltip-top:before,
            .leaflet-tooltip-bottom:before,
            .leaflet-tooltip-left:before,
            .leaflet-tooltip-right:before { display: none; }
            .leaflet-tooltip {
                width: max-content;
                max-width: 260px;
                white-space: normal;
                padding: 6px 10px;
            }
            </style>
            """
        )
    )

    COR_PADRAO = "#cccccc"

    # Reúne nome e cor de cada continente
    continentes = []
    for feature in geojson_data["features"]:
        props = feature.get("properties", {})
        nome = props.get("CONTINENT", "?")
        cor = PALETA_CONTINENTES.get(nome) or props.get("fill") or COR_PADRAO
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
    icones = mapear_icones()

    for _, linha in df_institutions.iterrows():
        if pd.isna(linha["lat"]) or pd.isna(linha["lon"]):
            continue

        cor_continente = PALETA_CONTINENTES.get(linha.get("Continent")) or "#007A94"
        caminho_icone = icones.get(chave_instituicao(linha["institution_id"]))

        icone_html = (
            icone_circular_html(caminho_icone, cor_continente)
            or icone_padrao_html(cor_continente)
        )

        icone = folium.DivIcon(
            html=icone_html,
            icon_size=(TAMANHO_ICONE, TAMANHO_ICONE),
            icon_anchor=(TAMANHO_ICONE // 2, TAMANHO_ICONE // 2),
            class_name="marcador-instituicao",
        )

        folium.Marker(
            location=[linha["lat"], linha["lon"]],
            tooltip=folium.Tooltip(
                f"<b>{escape(str(linha['University / Institute']))}</b><br>"
                f"<span style='opacity:.7; font-size:.85em;'>{escape(str(linha['Country']))}</span>",
                direction="top",
                offset=(0, -TAMANHO_ICONE // 2),
            ),
            icon=icone,
        ).add_to(mapa)

    mapa.add_child(ElevarAoPassarMouse())
    return mapa

#menu retratil
if "pais_menu" not in st.session_state:
    st.session_state["pais_menu"] = None
 
def abrir_pais(pais):
    st.session_state["pais_menu"] = pais
 
def voltar():
    st.session_state["pais_menu"] = None
 
@st.fragment
def menu_regioes(df_inst, df_pesq):
    df_pi = df_pesq.merge(df_inst, on="institution_id", how="inner")
 
    por_pais = df_pi.groupby("Country")["researcher_id"].nunique()
    paises_menu = sorted(df_inst["Country"].dropna().unique())
 
    if st.session_state["pais_menu"] not in paises_menu:
        st.session_state["pais_menu"] = None
 
    pais_aberto = st.session_state["pais_menu"]
 
    with st.container(key="menu_regioes", horizontal_alignment="right"):
        with st.popover("Mais informações"):
 
            if pais_aberto is None:
                st.subheader("All regions")
                st.caption(
                    f"{df_pi['researcher_id'].nunique()} researchers · "
                    f"{df_inst['institution_id'].nunique()} institutions · "
                    f"{df_inst['Country'].nunique()} countries"
                )
 
                with st.container(height=420, border=False):
                    for pais in paises_menu:
                        st.button(
                            f"{pais} · {int(por_pais.get(pais, 0))}",
                            key=f"pais_{pais}",
                            on_click=abrir_pais,
                            args=(pais,),
                            width="stretch",
                        )
 
            else:
                st.button(
                    "← All regions",
                    key="voltar_menu",
                    on_click=voltar,
                )
 
                inst_pais = df_inst[df_inst["Country"] == pais_aberto]
                pesq_pais = df_pi[df_pi["Country"] == pais_aberto]
                continente = ", ".join(
                    sorted(inst_pais["Continent"].dropna().unique())
                )
 
                st.subheader(pais_aberto)
                st.caption(
                    f"{pesq_pais['researcher_id'].nunique()} researchers · "
                    f"{inst_pais['institution_id'].nunique()} institutions · "
                    f"{continente or '-'}"
                )
 
                with st.container(height=420, border=False):
                    for _, inst in inst_pais.sort_values(
                        "University / Institute"
                    ).iterrows():
                        nomes = (
                            pesq_pais[
                                pesq_pais["institution_id"]
                                == inst["institution_id"]
                            ]["Research Name"]
                            .dropna()
                            .astype(str)
                            .str.strip()
                            .sort_values()
                            .tolist()
                        )
                        st.markdown(f"**{inst['University / Institute']}**")
                        if nomes:
                            st.markdown("\n".join(f"- {nome}" for nome in nomes))
                        else:
                            st.caption("Não foram encontradas informações.")
 
 
menu_regioes(df_filtrado, df_researchers)


def exibir_mapa(df_filtrado):
    # ATENÇÃO: o mapa é reconstruído a CADA execução, de propósito.
    # O st_folium reescreve os `_id` dos elementos do objeto folium ao gerar o
    # script do mapa. Se o mesmo objeto for reaproveitado (ex.: guardado no
    # st.session_state), o script gerado no rerun seguinte vem diferente e a
    # chave do componente muda -> o mapa é recriado quebrado e "some".
    # Com um mapa novo, o script só muda quando os marcadores mudam (filtros),
    # e aí o componente é recriado do jeito certo.
    mapa = construir_mapa(df_filtrado)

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

    selecionada = df_filtrado[
        ((df_filtrado["lat"] - latitude).abs() < 0.000001)
        & ((df_filtrado["lon"] - longitude).abs() < 0.000001)
    ]

    # Clique em um continente (e não em um ícone): nada a abrir
    if selecionada.empty:
        return None

    st.session_state["ultimo_clique_tratado"] = clique
    return selecionada.iloc[0]


instituicao_selecionada = exibir_mapa(df_filtrado)

if instituicao_selecionada is not None:
    mostrar_instituicao(
        instituicao_selecionada
    )
