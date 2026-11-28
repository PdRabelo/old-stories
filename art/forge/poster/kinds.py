"""Tipos de cartaz (tabela da ficha). style: dupla = filete duplo; linha = um filete na cor; tarja = faixa cheia."""


def _kind(title, title_en, paper, accent, edge, fixing, icon, style="linha", seal=False, stains=0):
    return dict(title=title, title_en=title_en, paper=paper, accent=accent, edge=edge, fixing=fixing,
                icon=icon, style=style, seal=seal, stains=stains)


KINDS = {
    "procurado": _kind("PROCURADO", "WANTED", (216, 188, 136), (43, 28, 20), "torn", "nails", "caveira",
                       "dupla", stains=2),
    "exterminio": _kind("EXTERMÍNIO", "SLAY", (190, 164, 122), (112, 24, 18), "ragged", "dagger", "garras",
                        "tarja", stains=4),
    "covil": _kind("COVIL", "LAIR", (178, 156, 120), (60, 40, 30), "ragged", "dagger", "covil", "tarja", stains=3),
    "entrega": _kind("ENTREGA", "DELIVERY", (228, 210, 168), (46, 82, 52), "folded", "nail", "pacote", seal=True),
    "colheita": _kind("COLHEITA", "HARVEST", (214, 204, 158), (62, 92, 40), "torn", "nail", "colheita", stains=1),
    "mineracao": _kind("MINERAÇÃO", "MINING", (196, 180, 148), (50, 70, 104), "torn", "nails", "minerio", stains=2),
    "coleta": _kind("COLETA", "GATHER", (214, 204, 158), (62, 92, 40), "torn", "nail", "coleta", stains=1),
    "exploracao": _kind("EXPLORAÇÃO", "SCOUTING", (220, 196, 146), (112, 66, 26), "ragged", "nails", "mapa",
                        stains=1),
    "mensagem": _kind("MENSAGEM", "MESSAGE", (232, 218, 182), (128, 34, 28), "folded", "nail", "carta"),
    "escolta": _kind("ESCOLTA", "ESCORT", (220, 204, 166), (44, 62, 94), "folded", "nails", "escolta", seal=True),
    "rumor": _kind("RUMOR", "RUMOR", (186, 170, 140), (72, 52, 40), "ragged", "nail", "rumor", stains=2),
    "guilda": _kind("GUILDA", "GUILD", (234, 216, 170), (38, 56, 92), "folded", "nails", "guilda", "tarja",
                    seal=True),
}
