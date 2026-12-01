import base64
import io
import streamlit as st

from pathlib import Path
from PIL import Image

from html import escape

from globe_genai.config import ICONS_DIR, ICON_EXTENSIONS, ICON_SIZE, CONTINENTS_COLORS

# Modal (janela de diálogo dialog)
def get_initials(name):
    """'Ada Lovelace' -> 'AL'; nomes de uma palavra só viram a inicial."""
    partes = name.split()
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][0].upper()
    return (partes[0][0] + partes[-1][0]).upper()

def institution_key(value):
    """Normaliza o ID (0, 0.0, '0') para a mesma chave de texto usada no nome do arquivo."""
    try:
        return str(int(float(value)))
    except (TypeError, ValueError):
        return str(value).strip()

def map_icons():
    """Varre ./data/icons e devolve {id_da_instituicao: caminho_do_arquivo}."""
    if not ICONS_DIR.is_dir():
        return {}

    icones = {}
    for arquivo in sorted(ICONS_DIR.iterdir()):
        if arquivo.is_file() and arquivo.suffix.lower() in ICON_EXTENSIONS:
            icones.setdefault(arquivo.stem, arquivo)
    return icones

@st.cache_data(show_spinner=False)
def load_icon_base64(path):
    """Lê a imagem e devolve um data URI (ou None se o arquivo estiver corrompido).

    Imagens raster são reduzidas para no máximo 96 px para o mapa não ficar pesado
    com centenas de logos grandes embutidas no HTML.
    """
    try:
        path = Path(path)

        if path.suffix.lower() == ".svg":
            dados = base64.b64encode(path.read_bytes()).decode("ascii")
            return f"data:image/svg+xml;base64,{dados}"

        with Image.open(path) as imagem:
            imagem = imagem.convert("RGBA")
            imagem.thumbnail((96, 96), Image.LANCZOS) # type: ignore
            buffer = io.BytesIO()
            imagem.save(buffer, format="PNG")

        dados = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/png;base64,{dados}"
    except Exception:
        return None

def circular_icon_html(caminho, cor="#007A94", tamanho=ICON_SIZE):
    """Logo da instituição dentro de um círculo branco com anel na cor do continente."""
    if caminho is None:
        return None

    uri = load_icon_base64(str(caminho))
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


def default_icon_html(cor="#007A94", tamanho=ICON_SIZE):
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


@st.dialog("Informations about the institution", dismissible=True)
def show_institution(institution, df_researchers):
    continente = institution.get("Continent") or ""
    cor = CONTINENTS_COLORS.get(continente) or "#007A94"

    caminho = map_icons().get(institution_key(institution["institution_id"]))
    logo = circular_icon_html(caminho, cor, 64) or default_icon_html(cor, 64)

    # IMPORTANTE: sem linhas em branco dentro do HTML, senão o markdown o quebra
    chip_continente = (
        f'<span class="chip-continente">{escape(continente)}</span>' if continente else ""
    )
    st.markdown(
        f'<div class="modal-cabecalho" style="--cor:{cor};">'
        f'{logo}'
        f'<div>'
        f'<div class="modal-nome">{escape(str(institution["University / Institute"]))}</div>'
        f'<div class="modal-meta">'
        f'<span class="chip-pais">📍 {escape(str(institution["Country"]))}</span>'
        f'{chip_continente}'
        f'</div></div></div>',
        unsafe_allow_html=True,
    )

    pesquisadores = df_researchers[
        df_researchers["institution_id"].astype(str)
        == str(institution["institution_id"])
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
            f'<li><span class="avatar" style="background:{cor};">{escape(get_initials(n))}</span>'
            f'<span>{escape(n)}</span></li>'
            for n in nomes
        )
        st.markdown(
            f'<ul class="lista-pesquisadores">{itens}</ul>',
            unsafe_allow_html=True,
        )
