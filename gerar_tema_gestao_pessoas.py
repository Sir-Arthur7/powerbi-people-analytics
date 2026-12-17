"""
Gera o tema do Power BI "Gestão de Pessoas - Escuro" (arquivo .json).

O Power BI só importa temas no formato .json (Exibir > Temas > Procurar temas).
Este script monta o tema em Python e grava o .json pronto para importar.

Uso:
    python gerar_tema_gestao_pessoas.py
    -> cria "Tema Gestao de Pessoas.json" na mesma pasta do script.

Para mudar uma cor, edite a paleta logo abaixo e rode de novo.
"""

import json
from pathlib import Path

# ---------------------------------------------------------------------------
# Paleta (a mesma dos visuais HTML)
# ---------------------------------------------------------------------------
FUNDO_PAGINA = "#0A0A0A"   # fundo da página
CARTAO = "#181818"         # fundo dos cartões e dos filtros
CARTAO_HOVER = "#222222"   # botão com o mouse em cima
BORDA = "#262626"          # bordas sutis
TEXTO = "#FAFAFA"          # números e textos principais
TEXTO_SUAVE = "#A1A1AA"    # nomes, títulos pequenos, legendas
TEXTO_APAGADO = "#52525B"  # textos desativados
VERDE_PASTEL = "#B2E2C4"
AMBAR_PASTEL = "#FCD399"
ROSA_PASTEL = "#F8A5A5"
FONTE = "Segoe UI"
FONTE_FORTE = "Segoe UI Semibold"
RAIO = 10                  # arredondamento dos cantos, em pixels


def cor(hex_):
    """Formato de cor que o tema do Power BI espera."""
    return {"solid": {"color": hex_}}


tema = {
    "name": "Gestão de Pessoas - Escuro",
    "dataColors": [TEXTO, VERDE_PASTEL, AMBAR_PASTEL, ROSA_PASTEL, "#9CA3AF", "#6B7280", "#D4D4D8", "#C4B5FD"],
    "foreground": TEXTO,
    "foregroundNeutralSecondary": TEXTO_SUAVE,
    "foregroundNeutralTertiary": TEXTO_APAGADO,
    "background": CARTAO,
    "backgroundLight": CARTAO_HOVER,
    "backgroundNeutral": BORDA,
    "tableAccent": TEXTO,
    "good": VERDE_PASTEL,
    "neutral": AMBAR_PASTEL,
    "bad": ROSA_PASTEL,
    "textClasses": {
        "title": {"fontFace": FONTE_FORTE, "fontSize": 11, "color": TEXTO},
        "header": {"fontFace": FONTE_FORTE, "fontSize": 11, "color": TEXTO},
        "label": {"fontFace": FONTE, "fontSize": 10, "color": TEXTO_SUAVE},
        "callout": {"fontFace": FONTE_FORTE, "fontSize": 28, "color": TEXTO},
    },
    "visualStyles": {
        # Página: fundo sólido escuro, sem imagem
        "page": {
            "*": {
                "background": [{"color": cor(FUNDO_PAGINA), "transparency": 0}],
                "outspace": [{"color": cor(FUNDO_PAGINA), "transparency": 0}],
            }
        },
        # Todos os visuais: sem fundo, sem borda e sem sombra por padrão
        # (os visuais HTML desenham o próprio cartão)
        "*": {
            "*": {
                "background": [{"show": False}],
                "border": [{"show": False}],
                "dropShadow": [{"show": False}],
            }
        },
        # Segmentação de botões (os botões de ano)
        "advancedSlicerVisual": {
            "*": {
                "background": [{"show": False}],
                "title": [{"show": False}],
                "shapeCustomRectangle": [{"tileShape": "rectangleRoundedByPixel", "rectangleRoundedCurve": RAIO}],
                "fillCustom": [
                    {"show": True, "fillColor": cor(CARTAO), "transparency": 0},
                    {"$id": "interaction:hover", "fillColor": cor(CARTAO_HOVER), "transparency": 0},
                    {"$id": "selection:selected", "fillColor": cor(TEXTO), "transparency": 0},
                ],
                "outline": [
                    {"$id": "default", "show": True, "lineColor": cor(BORDA), "weight": 1, "transparency": 0},
                    {"$id": "selection:selected", "lineColor": cor(TEXTO)},
                ],
                "value": [
                    {"$id": "default", "fontColor": cor(TEXTO_SUAVE), "fontFamily": FONTE, "fontSize": 11,
                     "bold": False, "horizontalAlignment": "center", "verticalAlignment": "middle"},
                    {"$id": "interaction:hover", "fontColor": cor(TEXTO)},
                    {"$id": "selection:selected", "fontColor": cor(FUNDO_PAGINA), "fontFamily": FONTE_FORTE},
                ],
            }
        },
        # Segmentação clássica (o filtro de cidade em lista suspensa)
        "slicer": {
            "*": {
                "background": [{"show": True, "color": cor(CARTAO), "transparency": 0}],
                "border": [{"show": True, "color": cor(BORDA), "radius": RAIO, "width": 1}],
                "header": [{"show": True, "fontColor": cor(TEXTO_SUAVE), "fontFamily": FONTE, "textSize": 9, "bold": False}],
                "items": [{"fontColor": cor(TEXTO), "background": cor(CARTAO), "fontFamily": FONTE, "textSize": 10}],
                "dropdown": [{"borderColor": cor(BORDA), "borderRadius": RAIO, "iconColor": cor(TEXTO_SUAVE)}],
            }
        },
    },
}

if __name__ == "__main__":
    destino = Path(__file__).with_name("Tema Gestao de Pessoas.json")
    destino.write_text(json.dumps(tema, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Tema gerado: {destino}")
