"""O kit de construção do E2: a grade de uma obra, os papéis e as misturas com semente fixa.

Coordenadas locais de uma obra: x para leste, y para cima, z para sul. y=0 é o piso do térreo (o chão de fora fica
em y=-1). A porta principal olha para o sul (+z), que é a rotação 0 do formato.

**Papel:** o nome do que o bloco faz na obra ("braseiro", "fole", "bigorna"). Cada papel aponta primeiro para o
bloco da forja e, enquanto ele não existe no mod, para um vanilla no lugar. Quando a forja instala o bloco, a
obra troca sozinha, sem mexer no arquivo da construção.
"""

from __future__ import annotations

import hashlib
import random
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from osw.build.template import State

ROOT = Path(__file__).resolve().parents[3]                      # raiz do repositório
BLOCKSTATES = ROOT / "src" / "main" / "resources" / "assets" / "oldstories" / "blockstates"

AR = "minecraft:air"
DIRS = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
OPOSTO = {"north": "south", "south": "north", "west": "east", "east": "west"}
HORARIO = {"north": "east", "east": "south", "south": "west", "west": "north"}
ANTI = {v: k for k, v in HORARIO.items()}


def S(nome: str, **props) -> State:
    """Estado de bloco. Sem namespace = minecraft (o vanilla é a regra; a forja é a exceção)."""
    if ":" not in nome:
        nome = "minecraft:" + nome
    return State.of(nome, **props)


def F(nome: str, **props) -> State:
    """Estado de um bloco da forja (oldstories:)."""
    return State.of("oldstories:" + nome, **props)


def instalado(nome: str) -> bool:
    """O bloco da forja existe no mod (tem blockstate)?"""
    return (BLOCKSTATES / f"{nome.split(':')[-1]}.json").exists()


# papel -> (bloco da forja, propriedades que ele aceita, o vanilla no lugar)
# O vanilla no lugar recebe as mesmas propriedades quando faz sentido (facing); o resto é descartado.
PAPEIS = {
    "braseiro": ("forge_hearth", ("facing",), lambda p: S("campfire", lit=True, facing=p.get("facing", "south"),
                                                  signal_fire=False, waterlogged=False)),
    "fole": ("forge_bellows", ("facing",), lambda p: S("spruce_stairs", facing=OPOSTO[p.get("facing", "south")],
                                                        half="bottom", shape="straight", waterlogged=False)),
    "bigorna": ("kingdom_anvil", ("facing",), lambda p: S("anvil", facing=HORARIO[p.get("facing", "south")])),
    "tempera": ("quench_barrel", ("facing",), lambda p: S("water_cauldron", level=3)),
    "ferramentas": ("tool_rack", ("facing",), lambda p: S("spruce_trapdoor", facing=p.get("facing", "south"),
                                                          half="top", open=True, powered=False, waterlogged=False)),
    "armas": ("weapon_rack", ("facing", "part", "layout"), lambda p: S("spruce_fence")),
    "carvao": ("coal_heap", ("facing",), lambda p: S("coal_block")),
    "barras": ("iron_ingot_pile", ("facing",), lambda p: S("heavy_weighted_pressure_plate", power=0)),
    "amolar": ("grindstone_wheel", ("facing",), lambda p: S("grindstone", face="floor",
                                                            facing=p.get("facing", "south"))),
    "placa_ferreiro": ("smith_sign", ("face", "facing"), None),
    "mesa_molde": ("mold_table", (), None),
    "lanterna_parede": ("wall_lantern", ("face", "facing"), None),
    "barril": ("barrel", ("face", "facing"), None),
    "mesa": ("tavern_table", ("facing", "part"), None),
    "banco": ("tavern_bench", ("facing", "part"), None),
    "parapeito": ("wooden_railing", ("facing", "part"), None),
    "enxaimel": ("half_timber", (), None),
    "reboco": ("town_plaster", (), None),
    "vitral": ("stained_glass", (), None),
    "vidro": ("clear_glass", (), None),
    "viga": ("dark_log_beam", ("axis", "part"), None),
    "pilar": ("dark_log_pillar", ("part",), None),
    # tora redonda (2026-11-27): não deixa buraco, mas ainda mostra um pouco do bloco por dentro. Só em lugar
    # aberto (varanda, estaca, cerca): nunca como estrutura de parede de cômodo.
    "tora_redonda_viga": ("rounded_log_beam", ("axis", "part"), None),
    "tora_redonda_pilar": ("rounded_log_pillar", ("part",), None),
    "hera": ("ivy", ("north", "south", "east", "west", "up"), None),
    "erva": ("field_herb", ("face", "facing", "stage"), None),
    # o Vau (CAMPINA_PEDIDO.md): luz de planta, coisas do rio e vegetação. As partes das colunas saem no `acabar`
    "nepente": ("hanging_pitcher", ("face", "facing", "look"), None),              # face="ceiling"; luz 12
    "nepente_chao": ("ground_pitcher", ("face", "facing", "look"), None),          # face="floor"; luz 10
    "achado": ("river_keepsake", ("face", "facing", "look"), None),                # face="ceiling", look 0 a 7
    "corda": ("willow_rope", ("part",), None),
    "corda_esticada": ("willow_rope_line", ("axis", "part"), None),
    "corda_balsa": ("willow_rope_line_red", ("axis", "part"), None),                # a de Sereveth, com o fio vermelho: só a da travessia
    "rolo_corda": ("rope_coil", ("face", "facing", "look"), None),                 # DESENHOS: rolo, dois, meada
    "peixe_vara": ("hanging_fish", ("face", "facing", "look"), None),              # face="ceiling"; DESENHOS: aberto, par, fieira
    "ervas_teto": ("hanging_herbs", ("face", "facing", "look"), None),             # face="ceiling"; DESENHOS: curandeira, folha, tres
    "canoa_emborcada": ("upturned_canoe", ("face", "facing", "look"), None),       # um por bloco: 0 proa, 1 meio, 2 remendo, 3 furo, 4 popa (a popa vira ao contrário)
    "varal": ("river_laundry", ("face", "facing", "look"), None),
    "canoa": ("river_canoe", ("face", "facing", "look"), None),                    # um por bloco: 0 proa, 1 a 4 meios, 5 popa (com a facing ao contrário), 6 a frente mordida
    # as luzes do caminho (2027-01-02): âmbar, menos o caracol, que é verde-água
    "marco": ("river_cairn", ("face", "facing", "look"), None),                    # 0 cinco, 1 alto, 2 portal, 3 caído; luz 10
    "candeia": ("shell_lamp", ("face", "facing", "look"), None),                   # face="floor" (forquilha, pedra baixa, três) ou "wall"; luz 11
    "lanterna_junco": ("reed_lantern", ("face", "facing", "look"), None),          # face="floor" ou "ceiling"; 0 cone, 1 barriguda, 2 par, 3 tombada; luz 12
    "caracol": ("glow_snail", ("face", "facing", "look"), None),                   # face="floor" ou "wall"; 0 um, 1 ninhada, 2 fila, 3 de costas, 4 recolhido; luz 7
    # a água viva (2027-01-02): quem põe é `cascata.vestir`, no ar em volta da água, nunca dentro dela
    "veu": ("waterfall_veil", ("face", "facing", "look"), None),                   # face="wall", facing da água para fora; 0-1 crista, 2-4 corpo, 5 ralo, 6-7 franja
    "espuma": ("river_foam", ("face", "facing", "look"), None),                    # logo acima da água; 0 mancha, 1 meia, 2 quina, 3 riscos, 4 bolhas, 5 rendada, 6 monte
    "bruma": ("fall_mist", ("face", "facing", "look"), None),                      # logo acima da água; 0 baixa, 1 alta, 2 gotas; cada uma toca o som da queda
    # o fundo do rio: aceitam água por dentro (waterlogged=True)
    "mexilhao": ("river_clam", ("face", "facing", "look", "waterlogged"), None),       # look 0 a 4; luz 4
    "esponja": ("river_sponge", ("face", "facing", "look", "waterlogged"), None),      # 0 candelabro, 1 leque, 2 tubos, 3 almofada, 4 ramos, 5 taça
    "afundado": ("sunken_finds", ("face", "facing", "look", "waterlogged"), None),     # 0 baú, 1 balde, 2 roda, 3 cabeça, 4 sino, 5 pratos, 6 remo, 7 berço
    "rede_estendida": ("slung_net", ("face", "facing", "look"), None),             # deitada sobre a água: 0 quina, 1 borda, 2 meio, 3 meio com coisa, 4 borda rasgada, 5 meio com pano
    "chapeu_chamine": ("chimney_pot", ("face", "facing", "look"), None),           # em cima de um bloco cheio; solta fumaça que se vê de longe, sem fogo à vista
    "respiro": ("smoke_vent", ("face", "facing", "look"), None),                   # face="wall" ou "floor": a fresta tisnada por onde a fumaça sai, com a brasa no fundo
    "cortina_salgueiro": ("willow_curtain", ("part",), None),
    "folha_nenufar": ("giant_lily_pad", ("north", "south", "east", "west", "vein"), None),
    "nenufar_flor": ("blooming_lily", ("face", "facing", "look"), None),           # no ar logo acima da água
    "flor_nenufar_gigante": ("giant_lotus", ("face", "facing", "look"), None),
    "junco": ("river_reed", ("part", "waterlogged"), None),
    "raiz": ("hanging_root", ("part", "waterlogged"), None),
    "musgo_pendente": ("hanging_moss", ("part",), None),
    "cogumelo_tronco": ("shelf_fungus", ("face", "facing", "look"), None),         # face="wall"
    "broto": ("giant_fiddlehead", ("face", "facing", "look"), None),
    "erva_curandeira": ("healer_herb", ("face", "facing", "stage"), None),         # ponto de coleta
    # as casas e o ofício do rio (2027-01-01). Os telhados entram pelo nome da família: "oldstories:kingdom_thatch", "wet_shingle", "moss_roof",
    # "sail_cloth" (bloco, laje, escada), com a cumeeira em `<família>_ridge` (axis, part)
    "estaca": ("mooring_post", ("part", "waterlogged"), None),
    "vara": ("thin_pole", ("part", "waterlogged"), None),
    "rede": ("fishing_net", ("facing", "part"), None),                             # parede atrás
    "rede_monte": ("net_heap", ("face", "facing", "look"), None),                  # face="floor", look 0 a 2
    "pano": ("sail_drape", ("face", "facing", "look"), None),                      # face="ceiling", look 0 a 6
    "floreira": ("window_flower_box", ("facing", "part"), None),                   # parede atrás
    "veneziana": ("river_shutter", ("face", "facing", "look"), None),              # face="wall"; 0 e 1 de um bloco; 2+3 esquerda, 4+5 direita de dois; 6 e 7 entreaberta
    "cesto": ("wicker_basket", ("face", "facing", "look"), None),                  # DESENHOS: fundo, ervas, peixe, roupa, tombado, dois
    "roda": ("cart_wheel", ("face", "facing", "look"), None),                      # face="wall" ou "lying"
    "enxerga": ("patched_bedroll", ("face", "facing", "look"), None),              # 0 e 2 ocupam dois blocos; 1 é o rolo
    "seixo": ("river_pebbles", ("face", "facing", "look"), None),                  # look 0 a 4
    "galho": ("driftwood", ("face", "facing", "look"), None),                      # look 0 a 3
    "moita": ("marsh_tussock", ("face", "facing"), None),
    "petala": ("floating_petals", ("face", "facing", "look"), None),               # no ar logo acima da água; look 0 a 5
    "alga": ("glowing_waterweed", ("part", "waterlogged"), None),                  # waterlogged=True
    # taverna (MESA_BLOCOS_LOTES.md): o vanilla no lugar até a forja fazer
    "balcao": ("bar_counter", ("facing", "part"), lambda p: S("spruce_stairs", facing=p.get("facing", "south"),
                                                              half="top", shape="straight", waterlogged=False)),
    "banqueta": ("bar_stool", ("facing",), lambda p: S("spruce_fence", waterlogged=False)),
    # a prateleira comum das casas e oficinas (plain_shelf: a forja ainda não fez) e a de garrafas, que só entra
    # onde há bebida de verdade (balcão, venda, adega)
    "prateleira": ("plain_shelf", ("facing", "part"), lambda p: S("chiseled_bookshelf",
                                                                  facing=p.get("facing", "south"))),
    "prateleira_garrafas": ("bottle_shelf", ("facing", "part"), lambda p: S("chiseled_bookshelf",
                                                                            facing=p.get("facing", "south"))),
    "barril_cerveja": ("ale_keg", ("facing",), lambda p: S("barrel", facing=p.get("facing", "south"), open=False)),
    "quadro": ("notice_board", ("facing",), lambda p: S("spruce_wall_sign", facing=p.get("facing", "south"),
                                                        waterlogged=False)),
}


# o desenho pelo nome: `papel("cesto", look="roupa")`. Por número, o cesto de peixe foi parar na biblioteca
DESENHOS = {
    "cesto": ("fundo", "ervas", "peixe", "roupa", "tombado", "dois"),
    "enxerga": ("estendida", "enrolada", "desfeita"),
    "rolo_corda": ("rolo", "dois", "meada"),
    "peixe_vara": ("aberto", "par", "fieira"),
    "ervas_teto": ("curandeira", "folha", "tres"),
    "canoa_emborcada": ("proa", "meio", "remendo", "furo", "popa"),
    "canoa": ("proa", "cavernas", "banco", "manta", "remos", "popa", "mordida"),
    "chapeu_chamine": ("torto", "dois", "telhas", "laje", "ferro"),
    "respiro": ("ripas", "barro", "calco", "varas"),
}


def papel(nome: str, **props) -> State:
    forja, aceitas, vanilla = PAPEIS[nome]
    if isinstance(props.get("look"), str) and not props["look"].isdigit():
        props["look"] = DESENHOS[nome].index(props["look"])
    if instalado(forja) or vanilla is None:
        return F(forja, **{k: v for k, v in props.items() if k in aceitas})
    return vanilla(props)


def papeis_no_lugar() -> list[str]:
    """Os papéis que hoje usam o vanilla no lugar (a forja ainda não fez o bloco)."""
    return [k for k, (forja, _, v) in PAPEIS.items() if v is not None and not instalado(forja)]


@dataclass(frozen=True)
class Vida:
    """Para que um cômodo serve e o que nele conta de quem o usa. `uso`: uma chave de `perto.USOS`; `prova`: a célula onde o vestígio está."""
    nome: str
    onde: tuple[int, int, int]
    uso: str
    quem: str
    vestigio: str
    prova: tuple[int, int, int] | None
    area: tuple[int, int, int, int] | None = None


class Obra:
    """Uma construção em montagem: {(x, y, z): State}, mais a semente e os registros do que foi feito."""

    def __init__(self, id: str, semente: int | None = None):
        self.id = id
        self.semente = semente if semente is not None else int(hashlib.sha1(id.encode()).hexdigest()[:8], 16)
        self.b: dict[tuple[int, int, int], State] = {}
        self._cantos: dict = {}
        self.notas: list[str] = []
        # o chão: y do bloco de cima por coluna (sem entrada = -1, o chão plano da bancada). As peças de encaixe
        # (fundação, patamar) atualizam isso; o desgaste e o mato assentam nele.
        self.chao: dict[tuple[int, int], int] = {}
        # o terreno de teste: só para o olho, não vai no template (no jogo o terreno é o do lugar)
        self.terreno: dict[tuple[int, int, int], State] = {}
        # o lado da frente para a folha (sul, norte, leste, oeste); sem isso, a folha acha pela porta
        self.frente: str | None = None
        # cômodos declarados (o volume de ar de cada um) e o dono de cada bloco posto com comodo=nome. O inspetor
        # acusa bloco sem dono dentro de um cômodo (telhado, forro, alvenaria que invadiu).
        self.comodos: dict[str, tuple[int, int, int, int, int, int]] = {}
        self.dono: dict[tuple[int, int, int], str] = {}
        # avisos do inspetor aceitos pela obra: chave -> motivo (o motivo vai também para o caderno)
        self.aceitos: dict[str, str] = {}
        # cômodos reservados: o que tentou entrar num cômodo sem ser dele (telhado, forro, alvenaria, chaminé,
        # desgaste) é barrado por `por` e fica aqui; o inspetor lista cada um (MESA_INSPETOR.md 3.1)
        self.invasoes: list[tuple[str, tuple[int, int, int], str]] = []
        # por onde se entra quando não é pelo chão em volta: a folha que encosta no bordo, o bote. (x, y dos pés, z)
        self.chegadas: list[tuple[int, int, int]] = []
        # no campo de teste do jogo: o y do chão em volta (a torre nasce da rocha, mais alta que ele) e se o terreno de teste vai junto
        # (sem o vale, a ponte não é ponte)
        self.campo = -1
        self.leva_terreno = False
        # obra grande: o que se anda a céu aberto longe do chão (o tabuleiro da ponte) e a beirada que só se vê de longe
        self.passeio: set[tuple[int, int, int]] = set()
        self.rochedo: set[tuple[int, int, int]] = set()  # a pedra natural que a obra trouxe (porte.rocha): chão, não piso de dentro
        self.de_ver: list[tuple[tuple[int, int, int, int, int, int], str, object]] = []
        self._atual: str | None = None                  # o cômodo do `with o.em(nome)` em curso
        # postos: onde um NPC fica de pé na obra (atrás do balcão, na porta da oficina). nome -> (x, y, z, olhar);
        # y = o bloco dos pés. A história põe o NPC do ocupante no posto (mesa/postos.py, HISTORIA_MODELO.md 9)
        self.postos: dict[str, tuple[int, int, int, str]] = {}
        # a história de cada cômodo, e os blocos que o mod ainda não tem e a obra pediu: (o que é, onde, para quê)
        self.vidas: list[Vida] = []
        self.faltas: list[tuple[str, tuple[int, int, int], str]] = []

    def g(self, x, z) -> int:
        """O y do bloco de cima do chão na coluna."""
        return self.chao.get((x, z), -1)

    # ---------------------------------------------------------------- acaso fixo
    def acaso(self, *chave) -> float:
        """Número em [0, 1) fixo para a chave (posição, nome da passada...). Mesma obra, mesmo resultado."""
        h = hashlib.blake2b(repr((self.semente,) + chave).encode(), digest_size=8).digest()
        return int.from_bytes(h, "big") / 2 ** 64

    def ruido(self, nome: str, x: float, z: float, escala: float = 4.0) -> float:
        """Ruído suave em [0, 1): manchas contínuas (chão gasto, musgo) em vez de confete bloco a bloco."""
        gx, gz = x / escala, z / escala
        x0, z0 = int(gx // 1), int(gz // 1)
        fx, fz = gx - x0, gz - z0
        fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
        v = [[self._canto(nome, x0 + i, z0 + j) for j in (0, 1)] for i in (0, 1)]
        a = v[0][0] * (1 - fx) + v[1][0] * fx
        b = v[0][1] * (1 - fx) + v[1][1] * fx
        return a * (1 - fz) + b * fz

    def _canto(self, nome, x, z) -> float:
        """O sorteio de um nó do ruído, guardado: a mesma mancha é consultada bloco a bloco."""
        k = (nome, x, z)
        v = self._cantos.get(k)
        if v is None:
            v = self._cantos[k] = self.acaso("ruido", nome, x, z)
        return v

    def rng(self, *chave) -> random.Random:
        return random.Random(int(self.acaso(*chave) * 2 ** 53))

    def escolhe(self, pesos, *chave):
        """pesos: [(State|callable, peso)] ou {State: peso}; sorteio fixo pela chave."""
        itens = list(pesos.items()) if isinstance(pesos, dict) else list(pesos)
        total = sum(p for _, p in itens)
        r = self.acaso(*chave) * total
        for s, p in itens:
            r -= p
            if r < 0:
                return s
        return itens[-1][0]

    # ---------------------------------------------------------------- pôr e tirar
    def por(self, x, y, z, s: State | str | None, so_vazio=False, comodo: str | None = None):
        if s is None:
            return
        if isinstance(s, str):
            s = S(s)
        if so_vazio and (x, y, z) in self.b:
            return
        if comodo is None:
            comodo = self._atual
        if s.name != AR:                                  # abrir vão (ar) é sempre permitido
            de = self.comodo_em(x, y, z)
            if de is not None and de != comodo:
                self.invasoes.append((de, (x, y, z), s.name.split(":")[-1]))
                return
        self.b[(x, y, z)] = s
        self.rochedo.discard((x, y, z))                   # o que se constrói no lugar da pedra é obra, não chão do lugar
        if comodo is not None:
            self.dono[(x, y, z)] = comodo
        else:
            self.dono.pop((x, y, z), None)

    def tirar(self, x, y, z):
        self.b.pop((x, y, z), None)
        self.dono.pop((x, y, z), None)

    def ar(self, x, y, z):
        """Ar explícito: abre um vão (a estrutura no jogo apaga o que houver ali)."""
        self.rochedo.discard((x, y, z))
        self.b[(x, y, z)] = S("air")

    def get(self, x, y, z) -> State | None:
        return self.b.get((x, y, z))

    def cheio(self, x, y, z) -> bool:
        s = self.b.get((x, y, z))
        return s is not None and s.name != AR

    def encher(self, x0, y0, z0, x1, y1, z1, s, so_vazio=False, comodo: str | None = None):
        """Enche a caixa (inclusiva). s pode ser um State ou uma função (x, y, z) -> State."""
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.por(x, y, z, s(x, y, z) if callable(s) else s, so_vazio, comodo)

    def esvaziar(self, x0, y0, z0, x1, y1, z1):
        self.encher(x0, y0, z0, x1, y1, z1, S("air"))

    def blocos(self, com_ar=False) -> dict:
        if com_ar:
            return dict(self.b)
        return {p: s for p, s in self.b.items() if s.name != AR}

    def nota(self, texto: str):
        self.notas.append(texto)

    # ---------------------------------------------------------------- cômodos e inspetor
    def comodo(self, nome: str, x0, y0, z0, x1, y1, z1):
        """Declara o volume de ar de um cômodo (caixa inclusiva, do piso andável ao teto). Só o que for posto com
        comodo=nome pode ficar dentro; o resto o inspetor acusa como invasão."""
        self.comodos[nome] = (min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1))

    def comodo_em(self, x, y, z) -> str | None:
        """O cômodo declarado cujo volume de ar contém a célula (None se nenhum)."""
        for nome, (x0, y0, z0, x1, y1, z1) in self.comodos.items():
            if x0 <= x <= x1 and y0 <= y <= y1 and z0 <= z <= z1:
                return nome
        return None

    @contextmanager
    def em(self, nome: str):
        """Tudo que for posto dentro do `with` é dono do cômodo `nome` (mobiliário, escada, luz do cômodo)."""
        antes, self._atual = self._atual, nome
        try:
            yield self
        finally:
            self._atual = antes

    def vida(self, nome: str, x: int, y: int, z: int, uso: str, quem: str, vestigio: str, prova: tuple[int, int, int] | None = None,
             area: tuple[int, int, int, int] | None = None):
        """O cômodo que contém o chão (x, y, z) serve para `uso` (perto.USOS), é de `quem`, e mostra um `vestigio` dele na célula `prova`: a rede remendada
        pela metade, a cadeira virada para a janela. Toda construção conta uma história; cômodo sem isto não passa (docs/MESA_PERTO.md).
        area (x0, z0, x1, z1) ou f(x, z) -> bool: num salão aberto com mais de um uso, o pedaço de chão que é deste; cada um é medido sozinho, e o que sobra continua sem
        dono."""
        if area is not None and not callable(area):
            area = (min(area[0], area[2]), min(area[1], area[3]), max(area[0], area[2]), max(area[1], area[3]))
        self.vidas.append(Vida(nome, (int(x), int(y), int(z)), uso, quem, vestigio, prova, area))

    def falta(self, bloco: str, x: int, y: int, z: int, para: str, **props):
        """Aqui iria um bloco que o mod não tem ("cadeira de espaldar", "altar de pedra"). O lugar fica vazio e o pedido aparece em `mesa faltas`: nunca
        uma escada fazendo de cadeira. Com o id que ele vai ter e as propriedades (facing="south"), o bloco entra sozinho no dia em que a forja o
        instalar."""
        if props and instalado(bloco):
            return self.por(x, y, z, F(bloco, **props))
        self.faltas.append((bloco, (int(x), int(y), int(z)), para))

    def posto(self, nome: str, x: int, y: int, z: int, olhar: str = "south"):
        """Onde um NPC fica: (x, y, z) é o bloco dos pés, `olhar` para onde ele vira (south/sul, north/norte,
        east/leste, west/oeste). O primeiro posto declarado é o padrão do ocupante que trabalha aqui."""
        lado = {"sul": "south", "norte": "north", "leste": "east", "oeste": "west"}.get(olhar, olhar)
        if lado not in DIRS:
            raise ValueError(f"posto {nome}: olhar '{olhar}' (use south, north, east ou west)")
        self.postos[nome] = (int(x), int(y), int(z), lado)

    def chegada(self, x: int, y: int, z: int):
        """Aqui se chega por fora, sem pisar no chão da obra (de uma folha, de um bote, a nado). O inspetor anda a partir dali; quem
        prova que se chega de verdade é a conta do lugar (`mesa avaliar`, `mesa pontos`)."""
        self.chegadas.append((int(x), int(y), int(z)))

    def so_de_ver(self, x0, y0, z0, x1, y1, z1, motivo: str, onde=None):
        """Beirada de obra grande (o pé do pilar, o beiral da cornija): dá para ficar de pé, mas ninguém anda ali. O inspetor não cobra
        caminho nem luz dentro da caixa, e escreve o motivo. Nunca sobre cômodo ou pista. onde(x, z) -> bool: só estas colunas da caixa
        (numa torre redonda a caixa pegaria também a rampa)."""
        self.de_ver.append(((min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)), motivo, onde))

    def aceitar(self, chave: str, motivo: str):
        """Aceita um aviso do inspetor (a chave que ele imprime), com o motivo escrito."""
        self.aceitos[chave] = motivo


def mistura(obra: Obra, pesos, passada: str):
    """Um material que varia por bloco com semente fixa: mistura(obra, {S('cobblestone'): 6, ...}, 'base')."""
    return lambda x, y, z: obra.escolhe(pesos, passada, x, y, z)
