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
| Ao jogo | `python -m mesa construir` + `python -m mesa instalar --esperar` | ~3 min |
| Bateria inteira (uma vez, no fim) | `python -m pytest tests/test_mesa_e3.py tests/test_mesa_e3_vegetacao.py -q` | ~5 min |

O relevo fino da vitrine fica guardado (`out/cache/relevo_<vitrine>.npz`): quando um item muda, só a janela dele é
refeita (`mesa/terreno/incremental.py`; `MESA_SEM_CACHE=1` desliga). Por isso o `montar` caiu de ~100 s para ~16 s
quando pouco mudou.

A prévia mostra **a forma do chão e a pele aproximada**: sem água, árvores nem obras. O mapa geral e a vista
isométrica do `construir` não mostram a pele (neve, cinza). O jogo é o teste final.

## 1. Os pincéis

Campos completos no formato de [`MESA_TERRENO.md`](MESA_TERRENO.md), seção 2. Aqui: o que cada um faz de verdade e
a pegadinha. Todos são aplicados **em ordem** (o de baixo vê o chão que os de cima deixaram).

| Pincel | O que faz | Pegadinha |
|---|---|---|
| `base` | a planície (fbm largo + miúdo) | exatamente um, o primeiro; mudá-lo refaz a vitrine inteira |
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
| `camara` | **vão**: elipsoide com piso plano escavado no relevo (`centro`, `piso`, `raio: [rx, ry, rz]`, `elevar`); não mexe na altura, vai para o pacote como câmara do osw (o Java já escava) | o `piso` tem de ser **igual ao chão da frente** (patamar), senão vira degrau na boca; o teto é liso (sem `rough`: a vitrine não tem configuração de caverna); a água não pode ter contorno debaixo do teto (ver 3) |
| `nivelar` | área num nível só (`altura`, ou a média de dentro); borda `talude` ou `arrimo` | sem `altura`, o nível é a média do chão de dentro: muda quando o chão muda |
| `deslocar` | sobe ou desce a área inteira (`quanto`) | — |
| `estrada` | corta e aterra o leito no perfil alisado | **o perfil é da estrada inteira**: mexer no chão em qualquer ponto dela muda o leito todo |

![colina](pinceis/colina.png)
![planalto](pinceis/planalto.png)
![serra](pinceis/serra.png)
![vulcao](pinceis/vulcao.png)
![camara](pinceis/camara.png)
![agulhas](pinceis/agulhas.png)
![desfiladeiro](pinceis/desfiladeiro.png)

(As outras estão em [`pinceis/`](pinceis/).)

**Pincel novo:** função em `mesa/terreno/relevo.py` + `FUNCOES` + `checar`; exemplo em `mesa/terreno/galeria.py`
(sem ele o teste de fumaça falha); alcance em `mesa/terreno/incremental.py` (sem ele, mexer no pincel refaz a vitrine
inteira, que é correto mas lento). Se ele não tem `pontos`, o rótulo do mapa já sabe lidar (`ponto_do_rotulo`).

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
**Paredão sem pele de parede fica feio** (veredito do usuário, 2026-11-28): todo relevo com face alta leva uma.

Ordem importa: a área de depois pinta por cima, mas não desfaz a encosta que uma anterior pintou com `ingreme`.
Exemplos na Campina: `neve_dos_picos` + `rocha_dos_picos`, `cinza_do_vulcao`, `neve_do_vulcao`, `cratera_do_vulcao`,
`lava_do_vulcao` (lava como bloco de cima, rente ao chão do fundo plano da cratera).

## 3. As regras da água

Conferidas por `mesa/terreno/regras_agua.py` (os testes e o `mesa relevo agua` usam as mesmas funções).

1. **O jogo limita o chão a nível+1 dentro de qualquer contorno de água.** Lago ou rio que passa por cima de um
   morro corta o morro. Poço na boca de uma câmara fica **fora** do teto dela.
2. **A água segue o chão em patamares** (estirões de nível constante, degraus de até 3 blocos de corte, e quedas onde
   o chão despenca). Córrego descendo uma encosta de 100+ blocos vira **escada** de quedinhas. Cachoeira épica =
   **lagoa na beira do paredão + salto**: a lagoa encosta na borda, transborda, e o rio de 2 a 3 pontos vai da lagoa
   ao poço de baixo. O teste "degraus demais" pega a escada (rio curto pode ter até 3 níveis: nascente, poço no meio
   da queda, pé).
3. **Saliência de até 3 blocos no meio de um despenhadeiro de 30+ blocos vira parte da queda** (senão ficaria uma
   poça pendurada na parede).
4. **Rio que sai de lago começa no nível do lago**; rio que chega num lago mais alto sobe até ele (até 80 blocos
   antes, senão aviso). **Afluente chega no nível do principal.** A ordem em `rios.yaml` importa: o principal primeiro.
5. **Leito abaixo da água, margem acima** dentro de cada patamar (a beira de uma queda não conta).
6. **Cada lago tem um nível só** (o do contorno, ou um abaixo na beira).
7. **Água quase nunca encosta em chão seco mais baixo** (até 60 colunas na vitrine inteira: as emendas de corredeira).

## 4. O que a prova ensinou (para não repetir)

- Crie o pincel com **todos os consumidores** em mente: relevo fino e grosso, prévia, mapa, olho de região, pacote,
  checagem. O teste de fumaça faz isso em segundos.
- **Itere pela prévia, não pelo `construir`.** Só vá ao jogo com a forma aprovada e a água limpa.
- **Desenhe a água junto com o relevo**, não depois: decida onde ficam as lagoas e os saltos antes de esculpir a face.
- Compare com a carta de estilo ([`MESA_RELEVO_ESTILO.md`](MESA_RELEVO_ESTILO.md)) antes de mostrar.
