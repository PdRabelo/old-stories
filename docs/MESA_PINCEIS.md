# Pincéis do relevo, pele e água: a ficha (o que faz, onde engana)

> R0 do plano do relevo ([`MESA_RELEVO.md`](MESA_RELEVO.md), seção 8). Leia antes de esculpir: cada pegadinha
> daqui custou uma rodada na prova de conceito (seção 7.3 de lá). As imagens são da galeria
> (`python -m mesa relevo pinceis`, ~5 s), que usa os mesmos exemplos do teste de fumaça.

## 0. O ciclo rápido (use nesta ordem)

| Passo | Comando (de `worldgen/`) | Tempo |
|---|---|---|
| Ver a forma | `python -m mesa relevo previa <id \| x0 z0 largura profundidade> [--de sul\|leste\|norte\|oeste\|todos] [--k 0.2]` → `out/relevo/<nome>/` | ~5 a 15 s |
| Ver na página | mesa, tecla **E** (marca selecionada ou centro da tela); botões giram a câmera | idem |
| O fluxo do pedido (`/relevo`) | `python -m mesa relevo ficha <id> [alvo]`, `croquis <id>`, `propor <id>`, `aceitar <id>` (ver `MESA_RELEVO.md`, R1) | ~15 s / ~10 s por variação |
| Pincel novo ou mudado | `python -m pytest tests/test_relevo_fumaca.py -q` | ~15 s |
| Conferir a água | `python -m mesa relevo agua [<id> \| caixa]` | ~7 s (relevo guardado) |
| Linha de lábio ou prateleira | `python -m mesa relevo beira <caixa> --lado <vazio> [--y Y]` (no chão do jogo, com a água) | ~12 s |
| **O portão: o lugar inteiro** | `python -m mesa relevo lugar <id \| caixa>` → `out/relevo/lugar_<id>.png`: de pé, chegando de cada lado, e de dentro do vão (para a boca e para o fundo), com pedra no ar, caverna viva e o escuro da caverna; cada vista traz o `/tp` | ~2 a 3 min |
| Julgar uma queda ou uma pedra no ar | `python -m mesa relevo quedas [rio ...]`, `python -m mesa relevo rochas [id ...]` (vista do jogador, em perspectiva) | ~30 a 50 s |
| Ao jogo | `python -m mesa construir` + `python -m mesa instalar --esperar` | ~3 min |
| Bateria inteira (uma vez, no fim) | `python -m pytest tests/test_mesa_e3.py tests/test_mesa_e3_vegetacao.py -q` | ~5 min |

O relevo fino da vitrine fica guardado (`out/cache/relevo_<vitrine>.npz`): quando um item muda, só a janela dele é
refeita (`mesa/terreno/incremental.py`; `MESA_SEM_CACHE=1` desliga). Por isso o `montar` caiu de ~100 s para ~16 s
quando pouco mudou.

A prévia mostra **a forma do chão, a pele aproximada, a água e a pedra no ar**: sem árvores nem obras. O mapa geral e a vista
isométrica do `construir` não mostram a pele (neve, cinza). O jogo é o teste final.

## 1. Os pincéis

Campos completos no formato de [`MESA_TERRENO.md`](MESA_TERRENO.md), seção 2. Aqui: o que cada um faz de verdade e
a pegadinha. Todos são aplicados **em ordem** (o de baixo vê o chão que os de cima deixaram).

| Pincel | O que faz | Pegadinha |
|---|---|---|
| `base` | a planície (fbm largo + miúdo) | exatamente um, o primeiro; mudá-lo refaz a vitrine inteira |
| `erosao` | **a água esculpe a vitrine inteira**: os itens de antes são o esqueleto (costa, mesas, serra), os de depois são os marcos. Vales, gargantas, ravinas e escarpa de rocha dura (`camadas`) saem sozinhos; `torcer` entorta toda borda desenhada; `areas` muda a rocha (`fator`) e deixa a face em pé (`talude`: 1.35 encosta, 4 paredão, 8 penhasco) por lugar; `forca` aprofunda os vales sem mudar a altura do alto; `miudo` é o acabamento de perto; `queda` inclina para um lado. Todos os campos: `mesa/terreno/erosao.py` | mudar um item **antes** dela refaz tudo (~12 s de conta em 3072 × 3072, guardada em `out/cache`) e muda o chão de todas as obras; **depois**, só a janela. `mesa relevo erosao` mostra o mapa e escreve `rios.yaml` sugerido em `out/erosao/<vitrine>/`: copie para `agua/` e confira com `mesa relevo agua` (na prova de 3k, 1 ponto a ajustar). O raster fora da vitrine não é erodido |
| `colina` | morro (centro + raio, ou contorno); `degraus: N` = terraços; altura negativa = bacia | o raio varia ±22% com ruído: o alcance real é ~1,4× o raio |
| `vale` | sulco largo e raso ao longo da linha | raso por natureza: para garganta, `desfiladeiro` |
| `planalto` | mesa alta; `topo` absoluto ou `altura`; borda `penhasco` ou `suave`; `recorte` (multiplica o ruído do contorno: contrafortes) | **acima de 18 blocos faz sozinho um degrau no meio** da face: `patamar: false` para paredão de um lance; **`topo` só sobe, nunca desce** (onde o chão já é mais alto, emenda) |
| `serra` | cristas por ruído ridged ao longo da linha; `dentro: [contorno]` + `borda_dentro` = só sobe dentro do contorno | **soma em tudo em volta** (até 1,3× a largura): sem `dentro`, levanta também os patamares da frente de um paredão |
| `mar` | abaixo do nível do mar no contorno, praia na beirada | vem antes do que a falésia corta (o cabo) |
| `suavizar` | média local | olha a vizinhança: na prévia, a folga cobre |
| `rugosidade` | relevo miúdo local | — |
| `agulhas` | pilares de parede reta com entulho no pé | o pé é a **mediana do chão em volta**: mudar o chão perto muda a agulha |
| `desfiladeiro` | garganta de paredes íngremes com patamar no meio | `piso` absoluto: fora da crista vira vale raso, nunca abaixo do mar |
| `vulcao` | cone côncavo até a borda da cratera (`topo`), cratera (`cratera`, `profundidade`) de fundo plano (a lagoa de lava), `sulcos` radiais, `degraus` de rocha em manchas na saia, `cones` parasitas `[[x, z, raio, altura]]`; `pe` = o chão em volta | dê `pe` explícito: sem ele o pé é a mediana da janela e muda com o recorte; a saia emenda por máximo suave e some na borda (fora dela o chão não muda) |
| `camara` | **vão**: elipsoide com piso plano escavado no relevo (`centro`, `piso`, `raio: [rx, ry, rz]`, `elevar`); não mexe na altura, vai para o pacote como câmara do osw (o Java já escava) | o `piso` tem de ser **igual ao chão da frente** (patamar), senão vira degrau na boca; `aspero: N` (R2) faz o teto subir e descer até ~0,4 x N blocos (o `rough` do osw; o pacote leva só o ruído do teto, sem cavernas naturais); a água não pode ter contorno debaixo do teto (ver 3) |
| `nivelar` | área num nível só (`altura`, ou a média de dentro); borda `talude` ou `arrimo` | sem `altura`, o nível é a média do chão de dentro: muda quando o chão muda |
| `deslocar` | sobe ou desce a área inteira (`quanto`) | — |
| `estrada` | corta e aterra o leito no perfil alisado | **o perfil é da estrada inteira**: mexer no chão em qualquer ponto dela muda o leito todo |
| `salao` | **vão orgânico** (gaveta refeita): a planta (`pontos`) cheia de bolhas de tamanhos diferentes que se fundem (`altura: [beira, meio]`, `bolhas`, `aspero`), `boca` (linha na face) com `boca_altura` | cada bolha é uma câmara do osw (o Java já escava). Sem `boca`, a beira fica baixa e a face abre em vários buracos. O piso e a vida vêm da caverna viva (abaixo) |
| `arco` | **pedra no ar** (R2): arco de rocha entre dois pés (`pontos: [[A], [B]]`), `vao` (livre debaixo do meio, acima do pé mais alto) ou `topo`, `grossura`, `largura`, `pe` (engrossa no pé), `curva` (0,4 meia-lua, 1 ogiva), `aspero` | não mexe na altura: vira **peça** de pedra (como as árvores). Pés em alturas diferentes = ponte de pedra. O pé assenta na mediana do chão em volta: num degrau, ponha o ponto no patamar de baixo ou de cima, não na beira |
| `beiral` | **pedra no ar**: lábio que sai da beira de um paredão (`pontos` = a beira, onde o chão de cima acaba), `avanco`, `grossura`, `lado` (auto = para o mais baixo), `y` (opcional) | a altura vem do chão **6 blocos para dentro** da linha, alisada: ponha a linha na beira de verdade (a ficha e a grade de alturas mostram). Não ponha lábio em cima de uma cachoeira: a água cairia na pedra. Paredão de 100+ pede `avanco` de 18+, senão some |
| `cipo` | **trepadeira de verdade** (ensaio do labirinto, 2026-11-30): cortinas de `minecraft:vine` presas às faces perto de cada ponto (`pontos`, `raio`, `parede_min` = altura mínima da face, `chega` = fração das colunas que desce até 1-3 blocos do chão e dá para subir) | não é pedra: o lado da parede vai ligado no bloco; vira peça como as rochas. Os pontos têm de estar **ao pé** de uma face; tire do chão de verdade (`labirinto.pontos_de_cipo`), não do contorno |
| `cogumelo` | **pedra no ar**: um cogumelo de pedra em cada ponto (`altura`, `raio_pe`, `cintura`, `chapeu`, `chapeu_altura`, `inclina`; número ou faixa `[min, max]` sorteada por ponto) | o chapéu é largo: pontos a menos de 2 x `chapeu` se fundem |

![colina](pinceis/colina.png)
![erosao](pinceis/erosao.png)
![planalto](pinceis/planalto.png)
![serra](pinceis/serra.png)
![vulcao](pinceis/vulcao.png)
![camara](pinceis/camara.png)
![agulhas](pinceis/agulhas.png)
![desfiladeiro](pinceis/desfiladeiro.png)
![arco](pinceis/arco.png)
![beiral](pinceis/beiral.png)
![cogumelo](pinceis/cogumelo.png)

(As outras estão em [`pinceis/`](pinceis/).)

**Pincel novo:** função em `mesa/terreno/relevo.py` + `FUNCOES` + `checar`; exemplo em `mesa/terreno/galeria.py`
(sem ele o teste de fumaça falha); alcance em `mesa/terreno/incremental.py` (sem ele, mexer no pincel refaz a vitrine
inteira, que é correto mas lento). Se ele não tem `pontos`, o rótulo do mapa já sabe lidar (`ponto_do_rotulo`).

**Caverna viva** (`mesa/terreno/caverna.py`): todo vão coberto de toda vitrine ganha, sem pedir, piso com montes
baixos, poças nas baixadas, musgo e plantas perto da boca (luz do dia), líquen e trepadeiras com bagas (luz) no
fundo, estalactites, algumas colunas onde o teto é baixo, e **a pedra pendurada emendada ao piso** (vaos.pendurados:
rocha acima do vão que não encosta em nada vira coluna larga). Receita em `chao.yaml`, seção `caverna:`. Peças por
ladrilho de 64.

**Pedra no ar** (`mesa/terreno/rochas.py`): `arco`, `beiral` e `cogumelo` são pincéis que não mexem no mapa de
alturas. Cada item vira uma forma 3D (distância a uma curva ou a uma beira + ruído 3D), assentada no chão (desce
`enterra` blocos, padrão 3) e vestida: **grama no alto** só onde a cara de cima é quase plana (`topo_bloco`, padrão
grama e musgo) e, nas faces, a **pele das paredes** (`pele: <parede do chao.yaml>`, padrão estratos cinza). Vai ao
jogo como uma peça por item (template sem ar, `reserve: false`); o Java não muda. Árvore não nasce debaixo (até 24
acima do chão) nem planta no pé. A prévia (oblíqua e de cima) e a vista do jogador (`relevo rochas`) desenham os
blocos de verdade. Forma nova = função em `FORMAS` de `rochas.py` + exemplo na galeria.

## 2. A pele (o bloco de cima por altura e inclinação)

Áreas de `vegetacao/chao.yaml` com, além de `centro`/`raio` ou `pontos`:
- `acima: y` / `abaixo: y` com `faixa` (a linha ondula ± faixa blocos: a neve não é uma régua);
- `ingreme`: `false` (padrão: na encosta forte o jogo põe a pedra do bioma), `true` (pinta a encosta também), `"so"`
  (só a encosta).

**A face dos paredões** (`mesa/terreno/parede.py`): o chão por área só pinta o bloco de cima de cada coluna; a face de
um paredão é o lado das colunas altas, que o jogo enche de pedra do bioma (cinza liso). A seção `paredes:` do
`chao.yaml` descreve a pele da face (faixas de rocha que repetem, ondulam e mergulham, `manchas` e veios `verde` de
musgo e folhagem), e uma área com `parede: <nome>` (sem `tipo`) a aplica às colunas que ficam 3+ blocos acima do
vizinho. O jogo e a prévia escolhem o mesmo bloco. Exemplo: `rocha_do_vale` / `paredes_do_vale` (o vale encantado).
Com `manso: 5` os blocos de cada faixa vêm em manchas deitadas; sem ele são sorteados um a um, e de perto a face lê como xadrez.
**Paredão sem pele de parede fica feio** (veredito do usuário, 2026-11-28): todo relevo com face alta leva uma.

`hera: {quanto: 0.6, manchas: 4}` na parede põe a hera da casa caindo da crista, e `saia` na quebra troca a terra que aparece debaixo da quina onde o chão cai dois blocos.
`ordem: true` num tipo de chão faz da mistura do `topo` uma escala (capim, musgo, pedra com musgo, pedra): cada mancha só encosta na vizinha de lista.
Para a estrada, `miolo`, `degrau` e `livre`, e para a quina do morro, `quebras`: o que cada um faz está no começo de `mesa/terreno/chao.py`.

Ordem importa: a área de depois pinta por cima, mas não desfaz a encosta que uma anterior pintou com `ingreme`.
Exemplos na Campina: `neve_dos_picos` + `rocha_dos_picos`, `cinza_do_vulcao`, `neve_do_vulcao`, `cratera_do_vulcao`,
`lava_do_vulcao` (lava como bloco de cima, rente ao chão do fundo plano da cratera).

## 3. As regras da água

Conferidas por `mesa/terreno/regras_agua.py` (os testes e o `mesa relevo agua` usam as mesmas funções). A prévia
**desenha a água de verdade** (lagos, rios, pedras e a lâmina das quedas) quando o recorte está dentro da vitrine.

**Como a água é feita** (reescrita em 2026-11-29): cada coluna tem um nível, um dono e um leito, e os polígonos do
jogo são o contorno exato dessas colunas. O que a prévia mostra é o que o jogo enche.

1. **O jogo limita o chão a nível+1 dentro de qualquer contorno de água.** Poço na boca de uma câmara fica **fora**
   do teto dela.
2. **Queda tem a frente aberta** (`bocas`): antes da queda o fundo sobe até 1 bloco de água (a soleira), e à frente
   há ar. É a conta que faz o `MapWaterFeature` mandar a água correr.
3. **Nada de escada** (`escada`): patamar com menos de 24 blocos não existe; os degraus se juntam numa queda só,
   com um poço redondo no pé. Cachoeira épica continua sendo **lagoa na beira + salto**.
4. **Encontro na mesma altura** (`encontros`): o rio chega noutra água num trecho plano, já no nível dela. Água
   encostada em água de outro nível só vale numa queda. Se acusar, mude o ponto de encontro para um trecho plano
   de quem recebe.
5. **Todo rio acaba em água** (`fozes`): lago, rio ou mar. O traço que para a até 30 blocos de outra água é
   emendado sozinho. Rio de marca do usuário pode acabar no seco.
6. **A água assenta no relevo, não o esculpe.** Fora do canal, a várzea de um rio rebaixa no máximo `vale` blocos
   (padrão 12; **salto: `vale: 1`**) e a beira de um lago, 7. Sem esse teto, a várzea de um salto comia 150 blocos
   de paredão.
7. **Nada de água pendurada** (`placas`): lago pequeno na beira de um paredão usa `recorte: 0.15` (o contorno
   quase não é recortado) e fica **inteiro em cima da rocha firme** (confira as alturas antes de desenhar). A
   borda de verdade pode ir até 18 blocos além do contorno quando `recorte` é 1.
8. **Leito e margem** (`leito_e_margem`) e **cada lago com um nível só** (`lagos_um_nivel`). A ordem em
   `rios.yaml` importa: o principal primeiro.

**O que dá caráter a um rio** (automático com `variacao` > 0, o padrão): a cada 3 a 5 larguras vem um poço fundo e
largo, um raso largo (com ilha comprida) ou uma garganta (com pedras). As duas margens têm recortes diferentes, o
barranco sobe do lado de fora da curva e vira prainha por dentro, e o leito é um mosaico (areia, cascalho, argila,
pedra, lama). `variacao: 0` é o canal liso, usado nos saltos.

### O cenário de cada queda

"Não basta só um bloco: o relevo que leva a queda tem que ser natural" (usuário, 2026-11-29). Todo degrau de 6+
blocos ganha sozinho um **circo de rocha** (`agua.py`, `moldar_queda`):

- **ombros** acima da água dos dois lados, um mais alto que o outro: a queda sai de um entalhe, não da linha do céu;
- **ferradura**: a linha do paredão passa na boca e avança nos lados;
- **bancadas** de rocha, de beira torta e alturas desiguais (a grama de antes fica nos patamares); o vão abre em
  funil para a frente, sem bancada no caminho da água;
- **o pé**: poço que cresce com a altura, pedra caída e matacões;
- **a boca** alarga com a altura, e **dentes** de pedra dividem a lâmina larga em fios;
- agulhas e fendas finas são filtradas; a face ganha a pele `rocha_da_queda` do `chao.yaml` (onde nenhuma outra
  pele já foi pintada).

No item do rio: `cenario` (força; 0 não molda) e `bancadas` (o máximo que elas avançam; padrão 34. Os saltos da
gaveta usam 14 para não fechar a boca da câmara).

**Julgue no olho do jogador:** `python -m mesa relevo quedas [rio ...] [--min 12]` faz uma vista em perspectiva de
cada queda (`out/relevo/quedas.png`, ~5 s por queda). A oblíqua da prévia achata a profundidade e **não serve**
para dizer se uma queda ficou natural. Reprovam: fita colada em muro liso, água saindo do alto de um pilar, bico à
frente dos lados, agulhas, pé seco sem pedra.

## 4. O que a prova ensinou (para não repetir)

- Crie o pincel com **todos os consumidores** em mente: relevo fino e grosso, prévia, mapa, olho de região, pacote,
  checagem. O teste de fumaça faz isso em segundos.
- **Itere pela prévia, não pelo `construir`.** Só vá ao jogo com a forma aprovada e a água limpa.
- **Desenhe a água junto com o relevo**, não depois: decida onde ficam as lagoas e os saltos antes de esculpir a face.
- Compare com a carta de estilo ([`MESA_RELEVO_ESTILO.md`](MESA_RELEVO_ESTILO.md)) antes de mostrar.
