# Relevo: lições, erros e o guia para não repetir

Escrito em 2026-11-29, depois da R2 (pedra no ar) e da gaveta refeita, que o usuário aprovou. É o que custou vai e
volta e tokens, por que custou, e a regra ou ferramenta que impede de novo. **Leia antes de qualquer `/relevo`,
caverna, paredão ou queda.** O plano está em [`MESA_RELEVO.md`](MESA_RELEVO.md); os pincéis em
[`MESA_PINCEIS.md`](MESA_PINCEIS.md); o gosto em [`MESA_RELEVO_ESTILO.md`](MESA_RELEVO_ESTILO.md).

## 1. As cinco regras que mais economizam

1. **O portão é o lugar inteiro, não a peça nova.** Rode `python -m mesa relevo lugar <id>` antes de mostrar e
   antes do `construir`. A R2 passou porque o arco e os lábios ficaram bons sozinhos; a gaveta em volta (três
   bolas, chão reto, rocha pendurada, paredão cinza, quedas em fita) só apareceu no jogo. Uma rodada de jogo custa
   ~10 vezes uma rodada de `lugar`.
2. **Cada juiz no seu lugar.** A oblíqua (`relevo previa`) serve para a forma do chão e a água vista de cima; ela
   **achata** profundidade, então não julga lábio, arco, boca de caverna nem queda. Para isso: `relevo rochas`
   (pedra no ar), `relevo quedas` (cachoeiras), `relevo lugar` (tudo junto, de pé e de dentro).
3. **Diagnosticar com ferramenta antes de consertar.** "Coluna que não chega ao chão" parecia defeito de pincel. A
   checagem (`vaos.pendurados`) mostrou 6 pedaços soltos e a causa exata (o vão cortando pontas do mapa de alturas).
   Sem número, o conserto é chute.
4. **Todo script descartável que resolveu algo vira comando ou fica anotado aqui.** Achar a beira de um paredão foi
   um script jogado fora na R2; na gaveta fez falta de novo (seção 4).
5. **Custo de tempo medido cedo.** Se uma ferramenta passa de ~3 min, pare e ache o laço caro antes de rodar de
   novo (ver 2.3). Comando de mais de 2 min vai em segundo plano com espera por arquivo de log.

## 1b. Irregularidade é melhor do que padrão (do usuário, 2026-11-30)

O arco da porta da gaveta ficou "épico, cheio de irregularidade, coisa de Avatar"; o paredão da gaveta, "chapado,
com padrão visível, parece uma escada, formas retas e geométricas, feito em lote". Regra 0 da carta
([`MESA_RELEVO_ESTILO.md`](MESA_RELEVO_ESTILO.md)), com as duas imagens nas referências 6 e 7. Em código, a prévia
avisa `paredão em ESCADA` e `contorno RETO` (`mesa/terreno/carta.py`). **Se o pedido só sai com padrão, avise o
usuário antes de fazer** e proponha a forma irregular (pedra no ar, salão, degraus desiguais, beira recortada).
O paredão da gaveta continua reprovado nesse ponto: refazê-lo irregular é trabalho a fazer (seção 4).

## 1c. O ensaio do labirinto (2026-11-30): o que custou e o que ficou

- **As vistas do jogador não viam a proposta.** `relevo lugar`, `relevo rochas` e `relevo quedas` usavam o chão
  valendo (`fino_e_agua(v)`): o portão julgava o lugar **sem** o relevo proposto, e as pontes saíram assentadas na
  campina. Agora as três usam `vitrine_com(v)` (o chão com as propostas). Regra: ferramenta de portão nova tem de
  ser testada com uma proposta ainda não aceita.
- **As câmeras do `lugar` saíam da vitrine** perto da borda (viam o vazio). Agora ficam presas dentro.
- **Muro de topo reto, de novo.** O platô de um contorno só (mesmo recortado) visto do chão é um muro comprido de
  topo plano, o erro da gaveta. O que resolveu: cristas sobre a borda **em pedaços** (3 a 5 mesinhas encavaladas,
  cada uma numa altura), trechos desmoronados (`deslocar` negativo na borda), agulhas soltas na frente, face de um
  lance com ombro só em algumas cristas. Uma crista de uma peça só ainda lê como caixa.
- **O contorno do rabisco é reto.** O usuário rabisca com 4 a 6 cliques: o contorno vira linhas retas. Recorte o
  contorno (`labirinto.irregular`: ondas para dentro e baías) antes de usar como planalto.
- **Labirinto: gerador, não à mão.** `mesa/relevo/labirinto.py` faz a árvore (uma só solução, becos) numa grade
  torta e solta pincéis que já existem; `conferir` prova que o fundo é andável da boca ao centro. Diagnóstico com
  número antes de mostrar.
- **`mesa validar` não pega tipo de chão inexistente** numa área do `chao.yaml` (pôr o tipo em `margens:` em vez de
  `tipos:` passou); a água (`relevo agua`) pegou. Rode a `relevo agua` antes do construir sempre que mexer no
  `chao.yaml`.

## 2. Os erros, um por um

### 2.1 De forma (o que ficou feio)

| Erro | Causa | Regra / ferramenta |
|---|---|---|
| Gaveta = "três bolas esculpidas" | câmaras grandes soltas são elipsoides lisos; a silhueta de cada uma aparece | caverna = `salao` (bolhas que se fundem) com `boca` + `boca_altura` |
| A boca virou vários buracos baixos | sem `boca`, as bolhas da beira são as mais baixas | sempre dar a linha da boca na face |
| Rocha pendurada sobre o vão | o vão corta a base de pontas do mapa de alturas | automático: a caverna viva emenda ao piso; a checagem roda na prévia e no `lugar` |
| A emenda virou um poste de 50 blocos | preenchia só a coluna solta | a emenda alarga 3 blocos com a beira roída |
| Chão da caverna reto, sem vida | câmara tem piso plano; o chão por área só pinta o topo da coluna | automático: `caverna.py` (receita `caverna:` no `chao.yaml`) |
| Piso de "cubos soltos" | ruído fino (comprimento 7) somado ao monte | montes de ruído largo (34) em degraus de 1 |
| Paredão monocromático | faces sem área de `paredes:` ficam com a pedra do bioma | toda face de destaque com pele; ver na vista, não na oblíqua |
| Paredão "reto" | `planalto` sem patamar faz parede vertical lisa | prateleiras (`beiral` com `y`) em alturas diferentes, longe das quedas |
| Pele avermelhada no paredão cinza | reusei a última pele criada (a do vale) | a pele se escolhe pela vizinhança |
| Lábio que "some" | avanço 14 num paredão de 140 | paredão de 100+ pede `avanco` de 18+ |
| Grama em toda a face áspera do arco | todo bloco sem nada em cima virava "topo" | grama só com 3 dos 4 vizinhos de lado (já no código) |
| Quedas em fita | canal de 5 a 7 blocos | salto de destaque com 12+ de largura; `relevo agua` depois |
| Medida da face no relevo sem água | linha 20 blocos fora perto das quedas | `relevo beira` usa o chão do jogo (com água) |
| Uma prateleira sumiu calada | a linha estava na beira **de cima**; na altura `y` a face fica ~25 blocos mais ao sul (a ponta entre as quedas é inclinada) | aviso "ficou vazio" (já no código); pendente: `relevo beira --y` (seção 4) |

### 2.2 De ferramenta (o que fez a ferramenta mentir)

| Erro | Efeito | Conserto |
|---|---|---|
| A vista não escurecia a caverna | a boca sumia na vista do sul | o que o raio acerta vindo do ar de um vão coberto fica escuro |
| A câmera de dentro nasceu dentro de um monte | imagem toda marrom | câmera a 9 blocos do piso |
| O `rochas.png` mostrava o beiral de baixo | não dava para ver o perfil do lábio | câmera do beiral de lado, do vazio, na altura dele |

**Regra:** quando a imagem parecer estranha, desconfie primeiro da ferramenta, depois do terreno. Uma imagem
uniforme ou sem o que devia aparecer quase sempre é câmera ou render.

### 2.3 De processo (tempo e tokens)

| Erro | Custo | Regra |
|---|---|---|
| Busca de pedra pendurada revisitando pedaços (quadrática) | travou ~8 min e foi morta | marcar "visto" à parte do rótulo; testar a ferramenta num recorte de 20 x 20 primeiro (o teste do R2 faz isso) |
| A vista testava 33 bolhas a cada passo de raio | >10 min por folha | tabela do vão por coluna (`vao_colunas`), calculada uma vez: 2 min |
| `construir` em primeiro plano passou do limite de 2 min | comando cortado, retrabalho | `construir` em segundo plano com log em `out/`, espera por "relatório em" |
| Heredoc do bash com aspas e f-strings quebrou o patch | uma rodada perdida | patch grande em arquivo `.py` no scratchpad, depois rodar |
| Achei que o servidor na 25565 era o nosso | quase pedi para derrubar | é outro Java; o `construir` sabe se o save está livre: confie nele |
| Ver imagens grandes várias vezes | tokens | uma folha `lugar` por rodada; recortes menores só onde há dúvida |

## 3. O fluxo certo (com o custo de cada passo)

De `worldgen/`, nesta ordem; só volte um passo se o passo falhar:

| # | Passo | Comando | Tempo |
|---|---|---|---|
| 1 | Ler o lugar | `python -m mesa relevo ficha <id>` | ~15 s |
| 2 | Forma e água de cima | `python -m mesa relevo previa <id> --de todos` | 5 a 40 s |
| 2b | Linha de lábio/prateleira | `python -m mesa relevo beira <caixa> --lado <vazio> [--y Y]` | ~12 s |
| 3 | Pedra no ar / quedas | `python -m mesa relevo rochas <ids>`, `python -m mesa relevo quedas <rios>` | 30 a 50 s |
| 4 | Água | `python -m mesa relevo agua <caixa>` | ~15 s |
| 5 | **Portão: o lugar inteiro** | `python -m mesa relevo lugar <id>` (4 chegadas + 2 de dentro, com `/tp`) | ~2,5 min |
| 6 | Testes rápidos | `python -m pytest -q tests/test_relevo_fumaca.py tests/test_relevo_r2.py` | ~1 min |
| 7 | Ao jogo | `python -m mesa construir > out/construir.log 2>&1` em segundo plano; esperar "relatório em" | ~6 min |
| 8 | Bateria (uma vez, no fim) | `python -m pytest -q tests/test_mesa_e3.py tests/test_mesa_e3_vegetacao.py tests/test_mesa_e4_construir.py tests/test_w7.py` | ~7 min |

Mande ao usuário a folha do passo 5 junto com os `/tp`: é a mesma vista que ele vai ter no jogo.

## 4. Ferramentas que ainda faltam (anotadas para não refazer à mão)

- ~~`mesa relevo beira`~~ **feito** (2026-11-29): `python -m mesa relevo beira <caixa> --lado sul [--y Y]` imprime a
  linha da face (beira de cima, ou na altura `y`) pronta para `beiral`/prateleira, a partir do **chão do jogo com a
  água**. Na primeira versão usei o relevo sem a água e a linha saiu 20 blocos fora: o circo das quedas remodela a
  face. Regra: medida de face sempre no chão com água (`fino_e_agua`). As prateleiras da gaveta foram refeitas com ele.
- **O paredão da gaveta irregular** (regra 0): os patamares 119/104/90 em escada e a beira reta; a carta já acusa.
- Queda com véu (várias lâminas, espuma, respingo no poço): hoje é uma lâmina reta mais larga.
- Parede da caverna entre as bolhas: o teto é áspero, a parede é lisa (ruído na parede pede conta nova no Java).
- A vista não desenha luz (as bagas iluminam no jogo, não na vista) nem árvores.

## 5. Cola rápida das formas

- **Caverna**: `salao` com `pontos` (planta), `piso` = chão da frente, `altura: [beira, meio]`, `boca` na face,
  `boca_altura` ~3/4 do meio, `aspero` 10 a 14. A vida e a emenda vêm sozinhas.
- **Arco**: pés no patamar (não na beira de um degrau), `vao` 25 a 35, `grossura` ~10, `pe` ~2,3. Ponha onde ele
  emoldura algo (a chegada, uma queda, uma boca): a `porta_da_gaveta` é o modelo aprovado.
- **Lábio** (`beiral`): na beira de cima, `avanco` 18+ em paredão alto, nunca em cima de queda.
- **Prateleira** (`beiral` com `y`): a linha tem de estar **na face naquela altura**, não na beira de cima: tire
  de `relevo beira --y`.
- **Pele**: toda face de destaque tem área de `paredes:`; escolha pela vizinhança.
- **Queda de destaque**: 12+ de largura, lagoa larga em cima, poço embaixo.
