# Ficha: Vigia do Sepulcro (`crypt_watcher`)

> Status: aprovada em 2026-11-28. Forma em revisão (2026-11-28): 447 cubos, 99 ossos na forma (151 com os ossos de fase e de física), textura 512; ~3,35 blocos de
> largura e ~3,3 de altura autorados (as hastes ficaram mais longas que o previsto).

## Conceito
- **Uma frase:** um olho de além do Véu, posto de guarda e preso numa armação de ferro; a carne cresceu em volta dela.
- **Papel:** mini-boss — **nível:** 8
- **Impressão no jogador:** medo e inquietação. O olho acompanha o jogador antes de qualquer ataque.
- **Onde vive:** catacumbas do Reino central, um só, numa sala própria no fundo (6 blocos de altura ou mais, com pilares).
- **Natureza (GDD §9.1):** Abissal.
- **Lore:** vigia que sobrou. Foi acorrentado diante de uma porta selada. Quem o pôs ali e o que há atrás ninguém
  lembra. Os selos estão partindo, mas o ferro ainda o segura no posto.
- **Referências:** nenhuma imagem. Beholder só como ideia (olho central, boca, olhos em hastes); desenho próprio.

## Forma
- **Plano de corpo e tamanho:** flutuante. Corpo (esfera) com ~1,6 bloco; ~2,8 blocos das pontas das correntes ao
  topo das hastes; ~2,1 de largura com o aro. A boca paira a ~1 bloco do chão.
- **Silhueta:** esfera pesada atravessada por um aro de ferro torto, 6 hastes saindo por entre o ferro e correntes
  de comprimentos desiguais penduradas, com selos partidos.
- **Proporções:** o olho central ocupa ~45% da largura da frente. Boca larga logo abaixo, com dentes de agulha
  desiguais. Hastes finas (1,5 a 2,5 px, afinando), as de cima mais compridas. Carne mais pesada embaixo.
- **Ponto focal:** o olho central. Esclera escura e opaca, íris em anéis, pupila que muda de forma, no fundo de uma
  órbita com pálpebras grossas. Os olhos das hastes são pontos pequenos e menos acesos.
- **Onde vai o detalhe:** (1) olho, pálpebras e boca; (2) o ferro onde a carne cresce por cima (rebites, bordas de
  carne engolindo o aro); (3) os 6 olhos das hastes.
- **Elementos marcantes:** aro em arcos separados (arrebenta na fase 2), uma segunda meia cinta vertical atrás,
  correntes de elos finos, 3 selos de pergaminho e cera partidos (cards), cicatrizes de pequenos olhos fechados na carne.
- **Orçamento:** ~280 cubos, ~85 ossos, k=2.

## Cor
- **Rampas da casa:** primária Mácula, secundária Ferro, apoio Pergaminho (dentes e selos).
- **Derivações (modo `free`):** carne = Mácula com croma baixo, acinzentada, mais escura e roxa nas dobras; ventre
  mais pálido. Ferro = Tinta + Ferro, com ferrugem puxada de Brasa. Dentes = Pergaminho sujo. Selos = Pergaminho
  com cera Brasa.
- **Brilho:** a íris central (violeta rosado, derivada da Ferida), os olhos das hastes na cor de cada raio e frestas
  finas na carne que só aparecem na fase 2. Halos pequenos (`m.halo`) no olho central e nas hastes.
- **Evitar:** corpo rosa-chiclete; olho grande todo aceso (fica cartunesco); aro regular como anel de planeta.

### Os raios
| Raio | Hastes | Cor | Efeito no alvo | Dano (× dano do mob) | Som do aviso |
|---|---|---|---|---|---|
| Ferir | 2 (de cima) | rosa Ferida | só dano | 1,0 | carga de âncora de respawn |
| Peso | 2 (do meio) | azul frio | Lentidão III, 4 s | 0,4 | sinalizador desligando, grave |
| Murchar | 1 (baixo, esquerda) | verde bile | Fraqueza II, 6 s | 0,4 | evocador conjurando, grave |
| Repelir | 1 (baixo, direita) | branco osso | empurra ~5 blocos e levanta um pouco | 0,3 | ametista, aguda |

Os ids de som são do vanilla e podem mudar depois do teste.

## Articulações
`root` → `body` (flutua, inclina, recua) → `lid_top`, `lid_bottom` · `eye` → `iris`, `pupil` · `jaw` ·
`stalk_1..6` (4 segmentos cada) → `stalk_eye_1..6` + pálpebra de cada um · `ring_a..d` (4 arcos do aro) ·
`band_back` · `chain_1..5` (3 a 6 elos) · `seal_1..3`.

A pupila muda por animação (escala): redonda no repouso, grande antes do raio das hastes, fenda no feixe.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| idle | 4 s, loop | paira pesado, o corpo respira, as hastes se movem fora de sincronia e piscam uma de cada vez, correntes balançam, a pupila treme e se ajusta |
| walk (deriva) | 2 s, loop | inclina para o movimento, correntes e hastes arrastam com atraso; o olho fica de frente |
| run (recuo rápido) | 1,1 s, loop | corpo mais inclinado, hastes coladas para trás |
| perch (dormindo) | loop | pálpebra fechada, hastes caídas, correntes esticadas; quase só respira |
| wake (intro) | 3 s | os olhos das hastes abrem um a um com um estalo cada; as correntes sacodem; o olho central abre por último, acha o jogador e a boca ruge |
| recover | 2 s | volta ao posto e fecha os olhos |
| ray_wound, ray_weight, ray_wither, ray_repel | 1,4 s | a haste escolhida se estica para o alvo, o olho dela abre e acende; recuo no disparo |
| volley | 2,0 s | duas hastes em sequência, com o corpo girando para armar a segunda |
| bite | 1,2 s | recua e escancara a boca, projeta o corpo, fecha os dentes, volta mastigando |
| chain_lash | 1,6 s | torce para um lado (correntes se enrolam), gira de volta com as correntes abertas na horizontal, assenta balançando |
| break (troca de fase) | 3 s | treme, a pálpebra fecha com força, os arcos do aro estouram para fora um a um, os selos se rasgam, o olho abre inteiro com o rugido |
| ray_fan (fase 2) | 3,0 s | as 6 hastes se abrem em leque e disparam em sequência |
| gaze_beam (fase 2) | 5,7 s | ver abaixo |
| hurt | 0,6 s | o olho aperta, o corpo recua, hastes se encolhem, correntes chicoteiam |

Na fase 2, o aro quebrado fica por cima das outras animações com uma pose persistente: os ossos `ring_*` e `seal_*`
não são animados por mais nada.

## Ataques e habilidades
Os tempos de impacto são constantes únicas no script, usadas na animação e no `tick` do JSON.

Linha de mira (todos os raios): um fio fraco sai do olho e segue o alvo durante a armação; **0,3 s antes do disparo
ele trava e clareia**. O raio vai para onde o fio travou, então quem se mexe nesse instante escapa. Pilar bloqueia.

| Ataque | Fase | Preparação (s) | Impacto (s) | Recuperação (s) | Alcance | Dano | Telegrafia |
|---|---|---|---|---|---|---|---|
| `ray_*` (4) | 1 e 2 | 0–0,90 (trava em 0,60) | 0,90 | até 1,40 | 3 a 16 | tabela dos raios | som do raio, haste acesa, linha, pupila grande |
| `volley` | 1 e 2 | 0–0,90 | 1,00 e 1,45 | até 2,00 | 4 a 16 | os de cada raio | dois sons, duas linhas |
| `bite` | 1 e 2 | 0–0,60 | 0,70 | até 1,20 | até 2,2; arco 100° | 1,3 | boca escancara, rosnado |
| `chain_lash` | 1 e 2 | 0–0,70 | 0,80 | até 1,60 | até 2,5; 360° | 0,8 + empurrão forte | correntes se enrolam, ferro rangendo |
| `ray_fan` | 2 | 0–1,00 | 1,10 a 2,35 (um a cada 0,25) | até 3,00 | 3 a 16 | os de cada raio | leque de hastes, 6 notas subindo |
| `gaze_beam` | 2 | 0–1,50 | feixe de 1,50 a 4,50 | até 5,70 | até 24 | 0,25 a cada 0,25 s (3× o dano se ficar o tempo todo) + Lentidão II | som que cresce (carga do Warden), pálpebras abertas ao máximo, pupila em fenda, linha |

**Feixe (a ult):** sai do olho central, gira atrás do alvo a **30°/s** (de perto dá para correr de lado; a 10 blocos
só correndo bem ou usando um pilar), para em parede e pilar. Durante o feixe ele não se move, e a recuperação de
1,2 s com o olho semicerrado é a janela para revidar. Recarga de 18 s; é o primeiro golpe depois da troca de fase.

**Luta:** mantém de 7 a 10 blocos, circulando devagar e recuando se o jogador se aproxima. Alterna os raios sem
repetir o mesmo duas vezes. Se o jogador cola nele, usa `bite` ou `chain_lash` e volta a se afastar.

**Fases:** a 50% da vida toca `break` (3 s, sem levar dano, com empurrão em volta quando o aro estoura). Na fase 2
os intervalos caem ~30% e entram `ray_fan` e `gaze_beam`.

**Posto:** nasce dormindo (`model.dormant`, já existe): acorda a 12 blocos ou ao levar dano. Se perde o alvo, volta,
regenera e fecha os olhos; a fase volta a ser a 1 (aro inteiro) quando está com a vida cheia.

### Java novo (o usuário compila e testa)
1. **Raio por JSON:** campo novo `rays` nos ataques (`tick`, `lock_tick`, osso de origem, cor, alcance, dano, efeitos,
   empurrão). Tiro reto, bloqueado por bloco; `hits` deixa de ser obrigatório quando há `rays` ou `beam`.
2. **Desenho do raio, da linha de mira e do feixe:** camada nova no renderizador do mob. A forja de efeitos não tem
   um feixe que gira com a mira (o `bolt` só faz queda, arco e anel); ela fica com clarões, faíscas no ponto de
   impacto e tremor.
3. **Feixe contínuo:** campo `beam` no ataque (início, fim, giro em graus/s, intervalo de dano, alcance, efeito).
4. **Luta de voadora à distância:** estilo novo no `flight.combat` (distância preferida, recuo).
5. **Fases:** lista no JSON do modelo (limiar de vida, animação de troca, ataques liberados por fase,
   multiplicador de recarga, pose persistente).

Habilidades de `MobAbilities`: nenhuma.

## Atributos e drops
- Vida 480, dano 16, defesa 10, `follow_range` 28, XP 400, moedas 30–60.
- Voo: `cruise_speed` ~3,5 blocos/s (mais lento que o jogador correndo), `hover_height` 1,0, `max_height` 3.
- Hitbox 1,7 × 2,0. `render_scale` 0,5 (k=2).
- Drops: nenhum por enquanto (não há item adequado; candidato futuro: lente do vigia).

## Spawn
Zona nas catacumbas: máximo 1, recarga longa, sala com pé-direito de 6+ blocos e 3 ou 4 pilares. Não há catacumba
escolhida no mundo ainda; só gravar em save com autorização.

## Bestiário
Um olho que não é deste lado, acorrentado diante de uma porta selada sob um castelo do Reino central. A carne cresceu
por cima do ferro. Quem o acorrentou não está mais lá, e ele continua olhando.

## O que mudou ao construir (2026-11-29)
- Pedidos do usuário durante a fase 4: correntes e hastes acompanhando o movimento real (física no cliente,
  `model.dangle`, que também inclina o corpo); olho **meio fechado** na fase 1; entrada na fase 2 com grito, clarão,
  tremor, onda e rachaduras acesas (textura `crypt_watcher_p2`).
- Aro: não foi aumentado para ler mais de frente; o que muda de frente na fase 2 são as pontas caídas, o olho e as
  rachaduras.
- Leque: um raio a cada 0,5 s (era 0,25), 4,2 s no total. Salva: impactos em 1,00 e 1,55 s.
- Feixe: dano a cada 0,5 s (10 ticks), 0,5× cada; 3× no total, como previsto.
- Hitbox 1,7 × 2,7 (o corpo paira acima dos pés). Voo a 3,6 blocos/s. Distância preferida 6 a 10.
- Atraso de 2 ticks somado a todos os ticks do JSON (transição do controlador).

## Fase 2 mais difícil (2026-11-29, pedido do usuário depois do teste)
- O intervalo entre golpes passou de 0,7× para **0,45×** (vale para mordida e correntes também).
- Os quatro raios simples e a salva saem de cena (`phases.retired_attacks`) e entram `twin_a`, `twin_b`, `twin_c`: duas
  hastes de lados opostos, disparos em 0,70 e 1,05 s, cada um travando 0,3 s antes. A segunda mira trava logo depois
  do primeiro disparo: são dois desvios seguidos. Pares: Ferir + Peso, Ferir + Murchar, Peso + Repelir.
- Conta no papel: fase 1 ≈ 1 raio a cada 2,6 s; fase 2 ≈ 2 raios a cada 2 s, fora leque e feixe.

## Spawn
Nada gravado em save. Para testar: `/oldstories spawn oldstories:crypt_watcher`.
