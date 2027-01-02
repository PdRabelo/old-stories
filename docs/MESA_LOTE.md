# Projeto Mesa E4b: lotes (construir sob medida para o lugar)

> Fase de [`MESA_PILOTO.md`](MESA_PILOTO.md), entre o E4 (a página) e o E5 (composição). Combinada com o usuário em
> 2026-11-27. Este é o plano técnico; a ideia e o porquê estão no piloto.

## 0. A ideia em uma frase

O usuário rabisca na mesa uma área e escreve o que quer nela ("a casa do fazendeiro, com celeiro e uma plantação
bem irregular"). A IA lê o lugar, conduz a entrevista, propõe a implantação e desenha cada construção para aquele
chão. O usuário aprova o desenho no olho e só então a obra vai para o jogo.

**Primeiro vem o relevo, depois a casa**, como um morador faria. É o contrário de pôr uma casa pronta e moldar o
terreno para ela, que é o que o `mesa construir` faz hoje com as obras do E2.

## 1. Dois jeitos de pôr uma construção, sem se confundir

| | **Construção pronta** (o que já existe) | **Lote** (novo) |
|---|---|---|
| para quê | casa comum de NPC; uma variação pequena de uma obra aprovada | lugares importantes: capital, vila, sítios com história |
| na mesa | ferramenta `C`: escolhe a obra, a planta segue o cursor, `R` gira | ferramenta `O` (lote): rabisca a área e escreve o programa |
| quem decide a forma | o arquivo da obra; o lugar só ajusta o pé (assento, fundação, estacas) | a IA, a partir do lugar e da entrevista |
| terreno | moldado em volta da obra (acerto de até 10 blocos) | o do lugar; só pequenos ajustes que a própria obra pede (patamar, arrimo) |
| custo | segundos | uma conversa por lote |

Na página, os dois têm cara diferente: a construção pronta é a planta amarela que já existe; o lote é uma área
com borda dupla e o nome do programa, e o que estiver dentro dele aparece como parte dele.

O gerador de variantes para as casas comuns (a ideia de "adaptar o preset") fica para o E5, quando houver muitas
casas para pôr. Este plano não depende dele.

## 2. O lote é uma coisa só

O medo: o usuário faz quatro rabiscos (plantação, cerca, casa, galpão) e o agente trata como quatro coisas
soltas. A regra:

- **O lote é uma marca de área** (`classe: lote`), com o **programa** na nota, em texto livre.
- **Tudo o que cai dentro dele é dele.** Alfinete, área, linha ou construção pronta cujo ponto (ou centro) está
  dentro do lote vira uma **parte** do lote: uma dica de onde vai o quê ("celeiro aqui", a mancha da plantação, a
  cerca). A página mostra as partes ligadas ao lote, e o painel do lote lista o programa e as partes.
- **Nada é exato.** Contorno, alfinetes e manchas são rabiscos. A IA tem liberdade para mover, girar e redesenhar
  para a obra ficar bonita e assentar no chão; a revisão acerta o resto.
- **No formato:** o lote aprovado vira um **lugar** (`lugares/<id>.yaml`, tipo `sitio`, `vila`...), com a ficha
  (quem mora, economia, assinatura). As construções dele (`construcoes/<id>.py`) apontam para o lugar. É o que o
  formato do E0 já prevê para o painel futuro do mod.

Estados do lote (na marca e no lugar): `rabisco` → `entrevista` → `implantacao` → `desenho` → `aprovado` → `no_jogo`.

## 3. O fluxo

1. **Rabisco** (página). Área `lote` + programa na nota + partes dentro, se o usuário quiser.
2. **"Constrói o lote u0003"** (conversa com o agente, pela skill `/lote`).
3. **Ficha do lugar** (determinística, `python -m mesa lote <id> ficha`): tudo o que o agente precisa para
   "enxergar" o lugar, sem adivinhar:
   - a altura de cada coluna do lote e de uma margem de 24 blocos em volta, a declividade, as curvas de nível;
   - a água (nível, profundidade, margem), o chão por área, as árvores que já estão lá;
   - por onde chegam as estradas e trilhas, o que há em volta (outras obras, lotes), de onde se vê o lote;
   - imagens: o recorte do olho de região (isométrico e de cima) com curvas de nível e a grade de coordenadas;
   - em texto: os patamares naturais (onde dá para assentar sem corte grande), as encostas, a margem.
4. **Entrevista** (agente + usuário). Confere o programa contra o lugar ("área pequena para ferraria e celeiro:
   cabe um ferreiro de aldeia, ou aumenta?"), pergunta quem mora, o ofício, a assinatura, a relação com o rio e a
   estrada. Sai a ficha do lugar (`lugares/<id>.yaml`) e uma ficha por construção (`construcoes/<id>.yaml`).
5. **Implantação** (proposta da IA na página). Plantas tracejadas de cada construção, caminhos, cercas e
   plantações, nas coordenadas **da IA** (não nas do rabisco), com uma nota de por que cada coisa ficou ali. O
   usuário aceita, arrasta, gira ou pede outra.
6. **Desenho** (agente). Cada construção importante é um arquivo `construcoes/<id>.py` escrito **para aquele chão**:
   em vez de inventar um terreno de teste, ela lê o chão real do lugar desde o começo (`o.lugar`), usa o kit, as
   referências do E2 e o inspetor, e passa pelas autocríticas do método do E2.
7. **Revisão no olho** (antes de existir no jogo). A **folha do lote**: o lugar inteiro no relevo de verdade, com as
   construções assentadas, nas 4 vistas isométricas, de cima, os cortes de cada obra e o passeio de perto, com o
   antes ao lado. O usuário dá a nota e pede ajustes; o agente refaz só o que foi pedido.
8. **Materializar.** Aprovado o lote, `python -m mesa construir` leva para o jogo **só os lotes aprovados**.
9. **Revisão no jogo.** O usuário anda pelo lugar, de longe e de perto. Aprovado, o lote passa a `no_jogo`.

Se o terreno mudar depois (nivelar em volta, rio novo), o `construir` acusa, pelo inspetor e pelo aviso de
declive, quais obras do lote deixaram de casar com o chão, e o agente as refaz.

## 4. O que muda no código

| Peça | Onde | O quê |
|---|---|---|
| classe `lote` | `dados.py`, página | área com programa e estado; as partes calculadas por estar dentro |
| ferramenta lote | `pagina/mesa.js` | tecla `O`; borda dupla; painel com programa, partes, estado e o botão "abrir a ficha" |
| ficha do lugar | `mesa/lote/ficha.py`, `mesa lote <id> ficha` | dados e imagens do lugar (seção 3, passo 3) em `out/lotes/<id>/` |
| obra no lugar desde o começo | `obra/encaixe.py`, `obra/lugar.py` | `o.lugar`: o chão, a água e a vizinhança reais, no lugar do `terreno_de_teste`; sem assento nem acerto em volta |
| implantação | `mesa/lote/implantacao.py` | as propostas tracejadas (plantas, caminhos, cercas, plantação) no `marcas.json`, `sobre` = o lote |
| folha do lote | `mesa/lote/folha.py` | o olho do lote inteiro com as obras (reaproveita o olho de região e a folha de construção) |
| construir só o aprovado | `terreno/marcas.py` | obras de lote entram no pacote só com o lote `aprovado` ou `no_jogo` |
| a skill | `.claude/skills/lote/` | `/lote`: a entrevista, a ordem dos passos, as paradas para o usuário, as referências |

## 5. Sessões

| Sessão | Entrega | Portão |
|---|---|---|
| L1 | classe e ferramenta lote na mesa (partes, painel, estados); a ficha do lugar com as imagens | o usuário rabisca um lote e reconhece o lugar na ficha |
| L2 | `o.lugar` (obra escrita para o chão real); a implantação tracejada; a folha do lote; `construir` só do aprovado | uma obra simples desenhada num lugar de verdade, vista na folha |
| L3 | a skill `/lote` e o **primeiro lote de verdade**: a área u0003, com um programa do usuário | o usuário aprova no olho e depois no jogo |

O portão da fase é o da L3: **um lote rabiscado vira, pela conversa, um lugar que o usuário aprova no olho e
depois no jogo, com as obras nascidas do relevo, e não o relevo moldado para elas.**

## 6. Riscos

| Risco | O que faz |
|---|---|
| o agente lê as partes como coisas soltas | o lote é a unidade: a ficha, a entrevista e a implantação são do lote inteiro |
| o agente segue o rabisco ao pé da letra e a obra fica feia | a regra da seção 2: o rabisco é dica, a implantação é da IA e o usuário revisa |
| as obras sob medida saem parecidas entre si | as referências do E2 são piso, não molde; a autocrítica pergunta "isso já existe em outra obra?" |
| o custo por lote | só lugares importantes viram lote; casa comum é construção pronta (e, no E5, variante) |
| o olho não mostra a feiura que o jogo mostra | a folha do lote tem o passeio de perto; a revisão no jogo continua sendo o último passo |

## 7. Como ficou (L1, L2 e a skill da L3, 2026-11-27)

Feito numa sessão só (usuário: "implemente o MESA_LOTE"). Falta só o portão da L3: o primeiro lote de verdade,
que depende do programa do usuário.

**Comandos** (de `worldgen/`):

```
python -m mesa lote                       # os lotes da mesa
python -m mesa lote <id>                  # programa, etapa, partes, lugar, construções
python -m mesa lote <id> ficha            # out/lotes/<id>/ficha.md, ficha.json, iso.png, cima.png, ficha.html (~1 s)
python -m mesa lote <id> implantar [yaml] # propostas tracejadas da IA (padrão out/lotes/<id>/implantacao.yaml)
python -m mesa lote <id> posicoes         # posições aceitas na mesa -> construcoes/<id>.yaml
python -m mesa lote <id> folha            # out/lotes/<id>/folha.png, antes.png, depois.png (~2 min)
python -m mesa lote <id> fotos [obra]      # as VISTAS de cada obra no chão real, com as árvores e as vizinhas (~25 s por obra)
python -m mesa lote <id> etapa <etapa>
```

`fotos` é o passo de toda hora: a obra com o inspetor e as câmeras dela, sem montar a folha. Ele parte do último lugar guardado, então o choque entre a obra e uma cena nova só
aparece nas leis do `construir`. Por isso o que uma obra limpa em volta (`o.ar`) fica no que é dela: a sapateira tirava o capim da frente e apagou a raiz do pinheiro vizinho.
`--rascunho` desenha com menos pixels, para acertar a forma; `--vistas rua` faz só aquela câmera. Nas VISTAS, a altura entre aspas com sinal (`"+1.7"`) conta do chão daquela
célula: é a altura dos olhos de quem passa, qualquer que seja a encosta.

**Formato** (`dados.py`): a marca de lote é área `classe: lote`, programa no `texto`, etapa em `etapa` (o `estado`
continua o da marca: aceita, descartada...). Uma verdade só: a etapa mora na marca; o lugar aponta para ela com
`lote: marca:<id>` e não repete a etapa. **Partes** (`dados.partes_do_lote`, e igual em `mesa.js`): marca do usuário
`aceita` cujo ponto (ou o centro, em área e linha) cai dentro do contorno, mais toda marca com `sobre: <lote>`.
Marca já `feita` não vira parte (já está no mundo). A posição de construção ganhou `caixa` opcional
(`[x0, z0, x1, z1]`), que a página desenha enquanto a obra não tem `.py`.

**Página**: tecla `O`, borda dupla roxa com o id e o programa, um fio tracejado do centro do lote até cada parte,
partes listadas debaixo do lote. Painel do lote: programa, etapa, partes (clique seleciona), "abrir a ficha do
lugar" (o servidor faz a ficha na hora: `POST /api/lote/<id>/ficha`, servida em `/lotes/<id>/`), "folha do lote"
e "aceitar a implantação". A parte mostra "parte do lote X".

**O lugar guardado** (`terreno/guardado.py`): `mesa terreno` e `mesa construir` gravam o chão final, as árvores e
as peças em `out/terreno/lugar/<vitrine>/` (~15 MB). Ficha, folha e `o.lugar` leem dali em segundos; sem ele, a ficha monta o
terreno na hora (~3 min). A ficha diz a data do lugar guardado: terreno mudou, rode o `terreno` de novo.

**A ficha** (`lote/ficha.py`): o lote mais 24 blocos. Alturas (estatística e a grade inteira no json), queda geral,
declividade, patamares naturais (células planas que crescem a partir das alturas mais comuns sem passar de 1 bloco
da semente), barrancos, água (níveis, profundidade, a mais perto e para que lado, a margem), chão por área, bloco de
cima, árvores (espécie, altura, dentro ou fora), estradas e trilhas até 64 blocos (lado, ponto mais perto, onde
cruzam o contorno), o que há até 128 blocos, de onde se vê o lote (pontos das estradas e altos com visada livre), as
partes. Imagens: de cima (curvas a cada 1 e a cada 5, a grade de 8/16 com as alturas, lote, partes, patamares,
árvores) e o recorte do olho de região (curvas e grade deitadas no relevo).

**A obra no chão real** (`obra/lugar.py`): `L = no_lugar(o)`; `L.assentar(caixa, como=mediana|min|max|p25|p75)`
escolhe o piso pelo chão de verdade; `L.vestir(o, caixa)` põe o chão real em `o.chao`/`o.terreno` (com a água);
`L.chao/molhado/agua/topo/arvores/vizinhos`. A posição e a rotação vêm do `construcoes/<id>.yaml`. Não há assento
nem acerto em volta: só o que a obra põe muda o chão. `mesa obra <id>` funciona igual (a folha da obra já sai no
lugar). No `construir`, `obra.lugar.CONTEXTO` troca o lugar guardado pelo chão da montagem.

**Construir só o aprovado** (`terreno/marcas.py`, `montar.vestir`): lote em `aprovado`/`no_jogo` com lugar põe as
obras do lugar (com `.py` e posição) como peças `lote_<lote>_<id>` (a pegada reserva árvore e planta, como as
outras obras); as propostas da IA aceitas sobre ele vão pelo caminho de sempre (cerca, trilha, plantação...). Os
rabiscos do usuário dentro do lote nunca vão sozinhos (são dica) e nada do lote vai antes de aprovado; o relatório
diz quantas marcas ficaram de fora.

**A folha** (`lote/folha.py`): recorte do lote + 10 (alargado pelas obras), chão do lugar guardado com as plantas,
árvores (sai a que tem tronco a 3 de uma obra), peças existentes, propostas da IA do lote (aceitas ou não) e as
obras. Antes e depois na mesma câmera, as outras 3 isométricas, de cima, por obra os cortes de cada andar e o
passeio a 6 e 16 blocos da porta. `folha` roda `posicoes` antes (`--sem-posicoes` não).

**A skill**: `.claude/skills/lote/SKILL.md` (as etapas, as três paradas, o modelo de obra com `no_lugar`, as
armadilhas).

**Portão da L2, no ensaio** (cópia da vitrine, apagada depois): lote sobre a área do u0003 com "a casa do
fazendeiro, com celeiro e uma plantação bem irregular"; implantação de 5 propostas aceita na página; uma casinha
simples escrita com `no_lugar` assentou no piso y 79 na beira do patamar de cima (a fundação aparece onde o chão
desce, a escada de barranco desce ao terreirinho); na folha, a casa, a trilha até a estrada, a lavoura e a cerca no
relevo de verdade. No plano do `construir`: lote em implantação, nada vai; aprovado, vão a casinha (o mesmo piso
79), a cerca, a lavoura e a trilha, e nenhuma árvore a 3 blocos dela. Testes: `worldgen/tests/test_mesa_lote.py`
(suíte inteira: 217 passam).

**Limites conhecidos**: a folha leva ~2 min (o olho desenha tudo de novo); a vista de cima da folha não tem grade;
o alfinete da IA (poço, por exemplo) é só nota, não vira peça; o passeio a 16 blocos de `mesa obra <id>` cai fora
do chão quando a caixa do `vestir` é pequena (na folha do lote não).

**Relevo antes do lote (R3 do relevo, 2026-11-30).** A ficha do lote ganhou "Assentar e relevo proposto": o veredito
de patamar (o maior patamar dentro do lote tem de ter 25% da área, entre 80 e 400 colunas, e 9 blocos de lado) e os
pincéis e marcas de terreno que mexem no lote, inclusive os ainda propostos. Sem patamar bom, o `/lote` roda
`python -m mesa relevo patamar <lote>` (2 variações de `nivelar` feitas da ficha) e segue pelo fluxo do relevo
(croquis, propor, aceitar, `mesa terreno --sem-regiao`) antes da implantação. O lote que nasce de um gancho do
`/relevo` tem `relevo: <id>` e `por_que` na marca. Detalhes em [`MESA_RELEVO.md`](MESA_RELEVO.md), "R3 — como ficou".
