"""QA numérico das texturas de bloco. Devolve (erros, avisos, números).

O que dá para medir numa textura que repete:
  - paleta travada e tamanho certo;
  - **costura**: a diferença entre a última coluna e a primeira tem que ser parecida com a diferença
    entre duas colunas de dentro. Se for muito maior, a parede mostra a grade dos tiles;
  - **chapado / ruidoso**: desvio do brilho e quantidade de pixels órfãos;
  - **volume**: quantas chaves diferentes a face usa;
  - plantas: transparência, raiz embaixo, silhueta de pé e contorno.

Cor livre (FORJA_ITENS_V3 5.2 a 5.4): sem trava de paleta; o número de cores é conferido contra a faixa do
material (`core.MATERIAL_COLORS`), o limite de órfãos sobe para 25% (o vanilla tem de 13% a 26%: tijolo e
tábua têm pixel solto de propósito) e entra a **repetição 16** (`repetition`, ver o docstring): o que só existe uma vez por tile (uma mancha,
um nó, um tijolo mais escuro) e que vira grade numa parede grande.
"""
from __future__ import annotations

import numpy as np

from forge.pixel.core import COLORS, EMPTY, INK

from .core import MATERIAL_COLORS
from .model import CROSS_KINDS, FACES

REPEAT_WARN = 0.08        # calibrado no lote C: vanilla 0,002 a 0,065; veio decorativo (distintivo de propósito) 0,11


def lum(key):
    r, g, b = COLORS[key]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def lum_grid(keys):
    out = np.zeros(keys.shape, float)
    for y in range(keys.shape[0]):
        for x in range(keys.shape[1]):
            k = keys[y, x]
            out[y, x] = lum(k) if k != EMPTY else np.nan
    return out


def lum_rgba(a):
    """Brilho (mesma fórmula de `lum`) de um RGBA (h, w, 4); transparente = nan."""
    a = np.asarray(a)
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    return np.where(a[..., 3] > 0, L.astype(float), np.nan)


def repetition(wall_L, n=16):
    """Repetição 16 (5.4): fração da variância de uma parede k*n x k*n (k = 3, montada com as variantes
    sorteadas como no jogo) no harmônico FUNDAMENTAL do tile (período exato n, nas duas direções e na
    diagonal). É a mancha que só existe uma vez por tile e que, de longe, desenha a grade dos blocos.
    Ruído fino e estrutura de período n/2 ou menor (tijolo de 8, tábua de 4) não contam. Com variantes a
    energia sai das frequências exatas e o número cai.
    Vanilla (um tile só, sem as rotações do blockstate): 0,002 (tijolo) a 0,065 (tijolo de tufo)."""
    L = np.nan_to_num(np.asarray(wall_L, float) - np.nanmean(wall_L))
    P = np.abs(np.fft.fft2(L)) ** 2
    P[0, 0] = 0.0
    total = P.sum()
    if total <= 0:
        return 0.0
    k = L.shape[0] // n
    f = np.fft.fftfreq(L.shape[0]) * L.shape[0]
    low = (np.abs(f) == k) | (f == 0)
    grid = low[:, None] & low[None, :]
    grid[0, 0] = False
    return float(P[grid].sum() / total)


def seam_score(L):
    """Quanto a costura se destaca. Compara o par de colunas da volta (15 com 0) com os outros 15
    pares de colunas da própria textura, e o mesmo nas linhas. Assim um padrão que tem mesmo uma
    quebra forte (a junta do tijolo) não é acusado: ali todos os pares têm quebra.
    1.0 = a volta é tão diferente quanto o par mais diferente de dentro; acima de ~1,6 aparece grade."""
    best = 0.0
    worst = (0.0, 0.0)
    for axis in (0, 1):
        M = L if axis == 1 else L.T          # pares de colunas
        pairs = [float(np.nanmean(np.abs(M[:, x] - M[:, (x + 1) % M.shape[1]]))) for x in range(M.shape[1])]
        wrap = pairs[-1]
        inner = max(pairs[:-1]) if len(pairs) > 1 else 0.0
        score = wrap / max(inner, 2.0)
        if score > best:
            best, worst = score, (wrap, inner)
    return best, worst[0], worst[1]


def local_contrast(L):
    """Diferença média entre pixels vizinhos (com volta): mede ruído, não contraste de desenho."""
    dx = np.abs(L - np.roll(L, 1, axis=1))
    dy = np.abs(L - np.roll(L, 1, axis=0))
    return float(np.nanmean((dx + dy) / 2))


def orphan_ratio(keys):
    """Fração de pixels diferentes dos 4 vizinhos (com volta): mede ruído sal e pimenta."""
    n = keys.shape[0]
    bad = 0
    total = 0
    for y in range(n):
        for x in range(n):
            if keys[y, x] == EMPTY:
                continue
            total += 1
            nb = [keys[(y + dy) % n, (x + dx) % n] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if all(k != keys[y, x] for k in nb):
                bad += 1
    return bad / max(total, 1)


def _components(mask):
    """Número de componentes 8-conexos (sem volta): plantas soltas no ar."""
    n = mask.shape[0]
    seen = np.zeros_like(mask)
    count = 0
    for y in range(n):
        for x in range(n):
            if not mask[y, x] or seen[y, x]:
                continue
            count += 1
            stack = [(y, x)]
            seen[y, x] = True
            while stack:
                cy, cx = stack.pop()
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < n and 0 <= nx < n and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
    return count


def check(name, faces, meta):
    kind = meta["kind"]
    err, warn = [], []
    want = set(FACES[kind])
    got = set(faces)
    if want != got:
        err.append(f"faces {sorted(got)} != {sorted(want)} (tipo {kind})")
    stats = {}
    for face, surface in faces.items():
        keys = surface.keys if surface.keys is not None else surface.bake()
        free = getattr(surface, "free", False)
        tag = f"{face}: " if len(faces) > 1 else ""
        n = keys.shape[0]
        if n != 16 or keys.shape[1] != 16:
            err.append(f"{tag}tamanho {keys.shape} != (16, 16)")
            continue
        used = set(keys.flatten()) - {EMPTY}
        if not free:
            bad = used - set(COLORS)
            if bad:
                err.append(f"{tag}fora da paleta: {sorted(bad)}")
        clear = int((keys == EMPTY).sum())
        L = lum_rgba(surface.array()) if free else lum_grid(keys)
        if kind in CROSS_KINDS:
            if clear == 0:
                err.append(f"{tag}planta sem transparência (a cruz tem que ter fundo vazio)")
            body = keys != EMPTY
            if not body[-2:, :].any():
                warn.append(f"{tag}nada nas duas linhas de baixo: a planta flutua acima do chão")
            ys = np.nonzero(body.any(axis=1))[0]
            height = (ys.max() - ys.min() + 1) if len(ys) else 0
            if height < 8:
                warn.append(f"{tag}silhueta de {height} px: some no mundo")
            comps = _components(body)
            if comps > 2:
                warn.append(f"{tag}{comps} pedaços soltos (a planta deve ser uma massa, no máximo duas)")
            if not free and INK not in used:
                warn.append(f"{tag}sem contorno de Tinta: a planta encosta no fundo do mundo")
            stats[face] = dict(cores=len(used), vazio=round(clear / (n * n), 2), altura=int(height))
            continue
        if clear:
            err.append(f"{tag}{clear} px transparentes numa face opaca de bloco")
        score, wrap, inner = seam_score(L)
        if score > 2.2:
            err.append(f"{tag}costura visível (volta {wrap:.0f} contra {inner:.0f} do pior par de "
                       f"dentro, {score:.1f}x): use só formas periódicas (TileCanvas)")
        elif score > 1.6:
            warn.append(f"{tag}costura marcada ({score:.1f}x do pior par de dentro)")
        sd = float(np.nanstd(L))
        if sd < 4:
            warn.append(f"{tag}superfície chapada (desvio de brilho {sd:.1f}); sem leitura de longe")
        lc = local_contrast(L)
        if lc > 30:
            warn.append(f"{tag}superfície ruidosa (vizinhos diferem {lc:.0f}); vira chuvisco de longe")
        orph = orphan_ratio(keys)
        orph_max = 0.25 if free else 0.10
        if orph > orph_max:
            warn.append(f"{tag}{orph * 100:.0f}% de pixels órfãos: grão virou chuvisco")
        if len(used) < 3:
            warn.append(f"{tag}só {len(used)} cores: a face não tem volume")
        mat = getattr(surface, "material", None)
        if free and mat:
            lo, hi = MATERIAL_COLORS[mat]
            if not lo <= len(used) <= hi:
                warn.append(f"{tag}{len(used)} cores, fora da faixa de {mat} ({lo} a {hi})")
        elif len(used) > meta.get("max_colors", 8):
            warn.append(f"{tag}{len(used)} cores; acima de {meta.get('max_colors', 8)} fica sujo")
        stats[face] = dict(cores=len(used), costura=round(score, 2), brilho=round(sd, 1),
                           vizinho=round(lc, 1), orfaos=round(orph, 2))
    return err, warn, stats


def wall_check(name, walls):
    """Avisos da parede: walls = {face: brilho (48, 48) da parede 3x3 com variantes}. -> (avisos, números)."""
    warn, stats = [], {}
    for face, L in walls.items():
        r = repetition(L)
        stats[face] = round(r, 3)
        if r > REPEAT_WARN:
            tag = f"{face}: " if len(walls) > 1 else ""
            warn.append(f"{tag}repetição 16 = {r:.3f} (> {REPEAT_WARN}): uma mancha por tile desenha a grade "
                        f"na parede; espalhe o destaque ou use variantes")
    return warn, stats
