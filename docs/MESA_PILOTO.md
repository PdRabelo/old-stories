# Projeto Mesa: piloto da Vitrine 1 (Campina do Reino)

> **"Mesa" é o nome do projeto inteiro**, não só da página HTML. O projeto cobre tudo o que é preciso para
> entregar a Vitrine 1: o olho, as estruturas, os blocos, o terreno, o rio, a página de edição e a composição.
> Conceito e decisões: [`VITRINE_1_CAMPINA.md`](VITRINE_1_CAMPINA.md). Blocos pedidos à forja:
> [`VITRINE_1_BLOCOS.md`](VITRINE_1_BLOCOS.md). Rascunho de 2026-11-26.

## 0. Em uma frase

Provar que a IA, dirigida por um humano, consegue construir **uma região de cerca de 2k × 2k com densidade e
qualidade de Wynncraft**, e sair dela com a ferramenta e o método para fazer as próximas vitrines (montanha
com cavernas, ilhas suspensas).

## 1. Princípios

1. **Qualidade antes de quantidade.** Nenhuma etapa avança por volume. Cada uma tem um portão de qualidade
   que o usuário aprova no olho.
2. **O maior risco vem primeiro.** O que pode derrubar o projeto é "a IA não consegue fazer construções no
   nível do Wynncraft". Por isso as estruturas vêm antes do terreno e da página de edição.
3. **A IA constrói, o usuário dirige.** O usuário não põe bloco nem desenha casa. Ele aprova conceitos,
   avalia no olho e decide onde as coisas ficam.
4. **O olho antes do jogo.** Tudo é julgado primeiro por render offline. O jogo é o teste final de cada
   etapa, feito pelo usuário. O agente não roda Gradle nem o servidor.
5. **Fronteira com a forja.** Um bloco só (mesmo com modelo 3D) é da forja (`/forja-item`). Qualquer arranjo
   de blocos (casa, chaminé, árvore, estátua, ponte) é deste projeto.
6. **Nada de escala.** Nenhum algoritmo de "preencher o mapa". Os geradores são pincéis: chamados num lugar,
   com parâmetros, e revisados.
7. **Os dados nascem prontos para crescer.** O formato de lugares, construções, ocupantes e marcações já
   prevê o painel futuro do mod (NPCs, quests, cidades).

## 2. O que se reaproveita do `osw` e o que congela

| Fica e é reaproveitado | Congela (não se usa no piloto) |
|---|---|
| A impressora: o pacote de mundo e o Java que aplica (`MapTerrainDensity`, `PlannedPiecesFeature`, `MapWaterFeature`, `RoadFeature`, `Connecting.refresh`) | continentes por máscara, biomas por faixa de altitude, regras de bioma globais |
| Patches de altura em resolução de bloco com alfa (`patch/<id>.u16/.a8`) | cotas de rios, rios por área de drenagem |
| Escritores de NBT e de template, rotação (`core/nbt.py`, `build/template.py`) | vilas em grade, `KIND_QUOTA`, cotas de casas |
| Ruído e sementes determinísticos (`core/noise.py`, `core/seeds.py`) | A* ligando lugares, ilhas por campo, dungeon de salas em grade |
| Export, diff e regen por região (`export/`, `regen.py`) | o validador de escala |
| O kit de blocos por papel (`build/kit.py`) | |
| O gerador de árvores (`flora/`), que vira pincel de espécies | |
| A parte do roteador de estradas que faz perfil, declive, pontes e degraus, sem a busca de caminho | |

**Onde mora o código novo:** um pacote novo, `worldgen/mesa/`, que importa as peças acima. O `osw` antigo fica
intacto até o fim do piloto. Depois, o que não foi usado sai.

## 3. Mapa das etapas e dependências

```
E0 Fundação ──► E1 Olho de estrutura ──► E2 Piloto de estruturas ──┐
                                                                   ├──► E5 Composição ──► E6 Marcos ──► E7 Fechamento
Trilho B (paralelo): blocos P1 pela forja ─────────────────────────┤
                                                                   │
                E3 Terreno e rio ──► E4 A página (mesa) ──► E4b Lotes ┘
```

- **E1 → E2:** sem o olho texturizado, não dá para julgar uma construção sem abrir o jogo.
- **E2 não espera os blocos:** o kit por papel permite construir com bloco vanilla no lugar e trocar quando a
  forja entregar. O trilho B corre em paralelo e prioriza os blocos que o E2 usar.
- **E3 só começa depois do portão do E2** (decisão da seção 6). Tecnicamente, ele só depende do E1, porque o
  olho de região é o olho de estrutura em ladrilhos.
- **E4 precisa do E3:** a página edita por cima dos ladrilhos da região.
- **E5 precisa de E2, E3 e E4:** só se compõe quando há construções aprovadas, terreno e onde marcar.
- **E4b vem antes do E5:** os lugares importantes do E5 (capital, vila, sítios) são feitos como lotes.

---

## E0. Fundação (1 sessão)

**Objetivo:** o esqueleto do projeto, para todas as etapas falarem a mesma língua.

**Entregas:**
- O pacote `worldgen/mesa/` com comandos `python -m mesa <comando>`.
- **O formato de dados da vitrine** em `worldgen/vitrines/campina/`. Cada entidade tem um `id` estável, uma
  posição e uma lista de ligações. É isso que permite o painel futuro.
  - `vitrine.yaml`: limites, origem no mundo, nível do mar, bordas.
  - `terreno/`: formas e pinceladas de relevo.
  - `agua/`: rios, lagos, cachoeiras.
  - `lugares/<id>.yaml`: a **ficha** do assentamento (economia, ocupantes, assinatura).
  - `construcoes/<id>.py|yaml`: uma por construção, com ocupante e função.
  - `ocupantes/`: quem mora, que ofício, que quest (por enquanto só referência; NPC de verdade é outra etapa
    do mod).
  - `marcas.json`: o que o usuário marcou na página (áreas, linhas, alfinetes com texto).
- **O mundo novo da vitrine:** a pasta do save e a origem da vitrine nele. Os saves do `osw` não são usados
  (seção 6).

**Portão:** o usuário lê o formato e concorda. Nada de visual ainda.

**Feito (2026-11-26):** formato em [`MESA_FORMATO.md`](MESA_FORMATO.md); pacote `worldgen/mesa/` (`validar`,
`resumo`, `mundo`); vitrine em `worldgen/vitrines/campina/` com a bancada e as quatro construções do E2 como
ideia; save `run-server/campina`; testes em `worldgen/tests/test_mesa_e0.py`. Aguarda o portão.

---

## E1. O olho de estrutura (1-2 sessões)

**Objetivo:** ver uma construção **com as texturas de verdade**, sem abrir o jogo. É a régua de todo o resto.

**O que muda em relação ao `iso.py` atual:** hoje cada bloco é uma cor chapada. O olho novo:
- lê as **texturas vanilla** do jar do cliente (a forja de blocos já faz isso para as famílias) e as **da
  forja** em `src/main/resources/assets/oldstories/`;
- desenha **modelos de bloco de verdade** (laje, escada, cerca, vidro, peças `shape`, vigas, móveis
  conectados), lendo os mesmos JSON de modelo que o jogo lê;
- aplica a luz de face do Minecraft (topo 1,0; lados 0,8 e 0,6) e uma oclusão ambiente simples;
- tem uma noite, com as luzes acesas (lanterna, braseiro, vitral);
- produz:
  - uma **folha de construção**: vista isométrica nas 4 direções, um corte mostrando o interior andar por
    andar, a fachada de frente a 6 e a 16 blocos, a noite;
  - a mesma vista em ladrilhos, base do olho de região do E3.

**Referência de comparação:** recortes do mapa do Wynncraft na mesma escala, lado a lado (só para o olho do
usuário, nada copiado).

**Portão:** renderizar uma casa vanilla conhecida e uma peça da forja (placa de ferreiro, enxaimel) e o
usuário reconhecer que "é assim que fica no jogo".

**Feito (2026-11-26):** [`MESA_OLHO.md`](MESA_OLHO.md); código em `worldgen/mesa/olho/`; `python -m mesa olho
portao` gera as folhas de duas casas vanilla da vila de planície (casa média e armeiro) e de uma casinha de
conferência com as peças da forja (enxaimel e vidro conectados, placa de ferreiro, lanterna de parede, toras,
viga, parapeito, mesa, banco, barril, mesa de molde). Ladrilhos emendam sem costura. Testes em
`worldgen/tests/test_mesa_e1.py`. Aguarda o portão.

---

## E2. Piloto de estruturas (4-6 sessões) — o portão mais importante

**Objetivo:** responder "a IA consegue construir no nível do Wynncraft?". Também define o método das
construções para o resto do projeto.

**O método (como na forja de mobs):**
- **Uma construção importante = um arquivo** em `construcoes/`, escrito sobre um kit de construção:
  - **módulos:** paredes (enxaimel, pedra, reboco), telhados (2 águas, 4 águas, com água-furtada, cônico),
    torre, varanda, alpendre, chaminé, escadaria externa, sacada;
  - **kit de interior por função:** ferraria, taverna, boticário etc., que mobília cada cômodo com os blocos
    do estabelecimento e põe o **objeto assinatura** onde ele aparece da porta;
  - **encaixe no terreno:** fundação que desce em degraus, porão onde o terreno cai, varanda sobre estacas
    na água;
  - **desgaste:** reboco descascado, telha remendada, hera, sujeira de base, sorteados com semente fixa.
- **Construções comuns** (moradias, celeiros) saem de um gerador com variantes. Cada uma recebe dono, função
  e um detalhe próprio na ficha.
- **Ciclo por construção:** ficha (quem mora, o que faz, o que a torna única) → silhueta → módulos →
  interior → desgaste → folha do olho → autocrítica escrita (o que está genérico?) → mais uma passada → só
  então mostrar.

**Sequência:**
1. **Ferraria.** Quase todos os blocos já existem (placa de ferreiro, mesa de molde, lanterna, enxaimel,
   vigas, reboco).
2. **Taverna,** para provar que a segunda casa não sai com a cara da primeira.
3. **Uma casa de sítio** (fazendeiro, com entorno: cerca, horta, espantalho), para provar o "entorno conta
   quem mora ali".
4. **Uma casa sobre a água** (pescador em palafitas), para provar construção conversando com o rio.

**Saída no jogo:** cada construção vira template `.nbt`; uma área de teste plana no mundo recebe as quatro,
pela impressora atual (`PlannedPiecesFeature`).

**Portões:**
- no olho, o usuário dá nota para cada construção comparando com o Wynncraft. **Alvo: 8 ou mais;**
- no jogo, o usuário anda por dentro e por fora.

Se não passar depois de duas rodadas de revisão, o projeto **para e repensa** o método antes de gastar em
terreno e página.

**Retorno da v1 (2026-11-26):** nota 6-7. A casa era uma caixa com um V num platô. O usuário pediu silhueta
singular (telhado como escultura, planta que não é caixa) e encaixe no relevo; casa no plano pode, o erro é toda
casa num platô. A v2 da ferraria usa o telhado por volumes e o encaixe ([`MESA_OBRA.md`](MESA_OBRA.md)), e as obras
passam a ser registradas no caderno ([`MESA_CADERNO.md`](MESA_CADERNO.md)).

**Em andamento (2026-11-26):** kit de construção em [`MESA_OBRA.md`](MESA_OBRA.md) (`worldgen/mesa/obra/`,
`python -m mesa obra <id>`). Ferraria v1 em `construcoes/ferraria.py`, depois de duas passadas de autocrítica.
Ela está no estado `revisao` e aguarda a nota no olho. Os objetos da forja (braseiro, fole, bigorna, têmpera,
ferramentas) ainda usam vanilla no lugar. O template sai em `worldgen/out/obras/ferraria.nbt`, mas ainda não foi
para a bancada no jogo: isso fica para quando houver construções aprovadas.

**Em andamento (2026-11-26, depois):** ferraria v2 com a nota pendente; ela e as próximas vão ao jogo como
maquete (a obra com a encosta de teste) por `python -m mesa obra <id> --jogo` e `/place template`
([`MESA_OBRA.md`](MESA_OBRA.md), "Ver no jogo"). Taverna v1 em `construcoes/taverna.py` (L com torre redonda no
cotovelo, caramanchão de lúpulo, adega para os fundos), depois de três passadas, no estado `revisao`. Próximas:
sítio do fazendeiro e casa sobre a água.

**Em andamento (2026-11-27):** sítio do fazendeiro v1 em `construcoes/sitio_fazendeiro.py`, inspetor limpo (7 avisos
aceitos, todos por escrito): casa e celeiro ligados por uma passagem coberta de tora redonda com a carroça de feno,
tendal aberto, horta com espantalho no terraço de baixo, curral, poço. Primeiro uso da **tora redonda** da forja
(`tora_redonda_viga` e `tora_redonda_pilar` no kit), só em lugar aberto (passagem, alpendre, tendal, poço): ela
ainda deixa um pouco do bloco aparecer por dentro. Maquete em `bancada/sitio_fazendeiro.nbt`, aguarda o olhar no
jogo, de longe e de perto. O usuário gostou do telhado, das passagens de tora redonda e do poço; pediu o tendal
com os esteios no chão (feito) e uma horta irregular como as do Wynncraft (feita; como prova de conceito, ele
aprovou). Casa sobre a água (palafita) v1 em `construcoes/casa_palafita.py`: remanso com leito e margem de areia
no terreno de teste, convés recortado sobre esteios de tora redonda, torre-farol, barco, secagem de peixe,
telhados de cobre oxidado; inspetor limpo (12 avisos aceitos, quase todos vitórias-régias). As quatro construções do
E2 existem; falta a nota de cada uma no jogo, de longe e de perto.

**Portão do E2 aprovado (2026-11-27).** O usuário viu as quatro no jogo, de longe e de perto, e aprovou como
prova de conceito: o método funciona. Não são as construções finais; elas voltam a ser melhoradas depois (no E5,
quando ganharem lugar e nome). As quatro estão no estado `aprovada`. O E3 começa.

---

## Trilho B. Blocos com forma pela forja (paralelo, o usuário faz um por vez)

- **Desde 2026-11-26, a forja não faz bloco cúbico de material.** Pedra, tábua, telha, chão, tronco e folha
  ficam com o vanilla (como o Wynncraft, que usa vanilla com pacote de textura). A forja faz só os objetos que
  dão vida: móveis, utensílios, letreiros, iluminação, plantas de lore, pontos de coleta.
- A lista, a ordem (pelas construções do E2) e a paleta vanilla do Reino estão em
  [`MESA_BLOCOS_LOTES.md`](MESA_BLOCOS_LOTES.md). As fichas, em [`VITRINE_1_BLOCOS.md`](VITRINE_1_BLOCOS.md).
- O usuário faz cada bloco com `/forja-item`, um por vez.
- **Os tipos novos da forja** (porta, peça de 2 de altura, peça 2x2 de parede) são decididos aqui, quando um
  bloco da lista pedir.
- Cada bloco novo entra no kit por papel. As construções do E2 trocam o vanilla pelo bloco novo sem mudar o
  arquivo da construção.

## Trilho C. Retextura (depois do portão do E2)

- Um pacote de recursos que redesenha blocos vanilla escolhidos (os IDs não mudam), para dar à Campina a
  paleta da seção 0 de `VITRINE_1_BLOCOS.md`: calcário quente, reboco caiado, telhado de terracota.
- Não muda nenhuma construção, então é decidido com o mundo pronto, olhando no olho e no jogo. Se não ficar
  bom, sai sem custo.
- Licença não preocupa no começo: o servidor é entre amigos.
- Shaders ajudam, mas são opcionais e instalados pelo jogador; a vitrine tem que ficar bonita sem eles.

---

## E3. Terreno e rio da vitrine (3-4 sessões)

**Objetivo:** o chão da vitrine, feito à mão, com o rio tão importante quanto o relevo.

**Relevo:**
- **Altura em resolução de bloco para a vitrine inteira** (2048² × u16 ≈ 8 MB), exportada como patch com
  alfa. Isso usa o mecanismo que já existe e evita o "fbm igual em todo lugar". **Verificar no início:** se
  um patch desse tamanho funciona bem no Java, ou se vale uma camada própria de altura por bloco.
- **Pinceladas em vez de regras:**
  - colina, vale, planalto com borda de penhasco;
  - mesa, arco, menir, pedregulho (estes como peças de blocos, não altura);
  - suavizar, rugosidade local;
  - erosão só numa área, quando ajudar.
- **Bordas:** a parede de montanha de um lado (prenúncio da vitrine 2) e a costa do outro, se o usuário
  confirmar.

**Rio e lagos (primeira classe):**
- O rio é uma linha desenhada com largura e profundidade por trecho.
- Meandros, trechos rasos (vau), trechos fundos, corredeira, a cachoeira do planalto.
- O leito é cavado na altura. As margens são vestidas por tipo: pedra de margem, lama, junco, salgueiro.
- Lagos com contorno desenhado, ilhota e prainha.
- A água vai para o jogo pelo `MapWaterFeature` que já existe.

**Chão e vegetação:**
- **Cobertura do chão por área:** campo, campo florido, pasto, terra batida, lama. Sem regra de bioma global.
- **Árvores:** o gerador de árvores vira pincel de espécies da campina:
  - carvalho, bétula, macieira de pomar, salgueiro-chorão;
  - **a árvore solitária gigante** que serve de marco.
- Espalhadas por área com densidade escolhida, e em pontos marcados.
- **Fim da vegetação vanilla:** tudo é decidido aqui, para o olho saber onde cada árvore está.

**O olho de região:** a vitrine inteira em **ladrilhos isométricos com textura**, com zoom e arrastar, como o
mapa do Wynncraft.

**Em andamento (2026-11-27):** plano e estado em [`MESA_TERRENO.md`](MESA_TERRENO.md). O Java não muda: a
vitrine vai em patches de bloco cortados por região (o risco do tamanho do patch sumiu), e o rio é cavado no
Python e vai ao jogo como lagos por patamar. A sessão 1 entregou as pinceladas, o rio, o lago, o export, os
biomas `campina*` (pede recompilar) e o primeiro rascunho da Campina (`python -m mesa terreno`).

**Sessão 2 (mesmo dia):**
- o chão por área, com as margens e a praia em resolução de bloco;
- as árvores por espécie (~2 000: o carvalho-marco, o pomar, as matas, os salgueiros);
- o chão e as árvores vão ao jogo como peças, sem Java;
- o **olho de região**: a vitrine em ladrilhos isométricos texturizados com zoom e arrastar
  (`out/terreno/regiao/index.html`).

O usuário viu no jogo ("10000x mais interessante que o osw") e pediu rios menos retos, alturas de água sem
defeito, árvores no nível do carvalho gigante, relevo debaixo d'água e o planalto mais extremo. A **sessão 3**
(mesmo dia) fez tudo isso ([`MESA_TERRENO.md`](MESA_TERRENO.md), seção 7) e aguarda o próximo olhar no jogo.

**Portões:**
- no olho, a região "lê" como planície interessante: bordas, rio, planalto, manchas de cor;
- no jogo, o usuário voa pela vitrine vazia (sem construções) e aprova o chão.

---

## E4. A página (a mesa propriamente dita) (2-3 sessões)

**Objetivo:** o usuário vê a vitrine e diz onde as coisas vão, e a IA lê isso.

**Peças:**
- Página HTML local com os ladrilhos isométricos do E3 e uma vista de cima de apoio.
- Servidor pequeno em Python (`python -m mesa serve`), que serve os ladrilhos e grava as marcações em
  `marcas.json`.
- **Ferramentas:**
  - **pintar áreas** (plantação, pasto, bosque, praça, "não construir");
  - **traçar linhas** (estrada, rio, muro, cerca);
  - **soltar alfinetes com texto** ("ferraria aqui, de frente para a praça");
  - **arrastar construções** já aprovadas e girá-las;
  - apagar e desfazer.
- O clique no isométrico vira coordenada certa do mundo, porque a altura de cada ponto é conhecida.
- **Propostas da IA:** as marcações têm autor. A IA desenha uma proposta numa camada própria, e o usuário
  aceita, arrasta ou apaga.
- **Ver o resultado:** depois que a IA constrói, os ladrilhos são refeitos e a página mostra o antes e o
  depois.
- **Pronta para crescer:** clicar numa construção mostra a ficha dela (ocupante, função, quest). No futuro,
  os mesmos painéis mostram NPCs, quests e cidades do mod inteiro.

**Portão:** o usuário marca uma coisa simples (uma estrada e três alfinetes), a IA constrói a partir disso, e
a página mostra o resultado no lugar certo.

**Em andamento (2026-11-27):** começou com o E3 esperando o olhar no jogo, porque só depende dos ladrilhos do
olho de região. Plano e estado em [`MESA_PAGINA.md`](MESA_PAGINA.md). A sessão 1 entregou o servidor
(`python -m mesa serve`, porta 8766), a página com o isométrico e a vista de cima, o clique em coordenada certa,
as ferramentas de área, linha, alfinete e construção (com a planta e a rotação), o painel com a ficha, o desfazer
e a camada da IA com recarga ao vivo (o `marcas.json` é o canal). Falta a sessão 2
([`MESA_PAGINA.md`](MESA_PAGINA.md), seção 4.1): a ferramenta de terreno na mesa (nivelar, elevar, baixar,
suavizar), a obra rodando sobre o chão real com o encaixe e o aviso de declive, e a IA construir a partir das
marcas, com o antes e o depois na página.

**Ideia anotada (2026-11-28):** a skill `/relevo` e a prévia rápida de terreno na mesa, para iterar o relevo por conversa
(hoje cada tentativa custa um `construir` de ~3 min): [`MESA_RELEVO.md`](MESA_RELEVO.md). Recomendada antes do E5.

**Sessão 2 (mesmo dia):** feita ([`MESA_PAGINA.md`](MESA_PAGINA.md), seção 6). `python -m mesa construir`: marcas de
terreno (nivelar, elevar, baixar, suavizar), a obra aprovada no E2 rodando no chão real (assento, acerto em volta,
aviso e proposta de lugar melhor pela IA), estradas com perfil e ponte, pasto com cerca, praça, plantação,
bosque, rio; marcas `feita`, propostas da IA na página, antes e depois (`B`). Falta o portão: o usuário vê no jogo
e na página.

---

## E4b. Lotes: construir sob medida para o lugar (3-4 sessões)

**De onde veio (2026-11-27).** Depois da sessão 2 do E4, o usuário notou que pôr uma obra pronta e moldar o
terreno para ela é o contrário do que um morador faria: **primeiro vem o relevo, depois a casa**. E não quer ficar
preso aos presets. As obras prontas continuam valendo para casas comuns e para variações pequenas de uma obra
aprovada; os lugares importantes passam a ser feitos sob medida.

**A ideia:** o usuário rabisca na mesa uma área (o **lote**) e escreve o que quer nela, por exemplo "a casa do
fazendeiro, com celeiro e uma plantação bem irregular". Tudo o que ele rabiscar dentro do lote é parte dele. Pedindo
"constrói o lote X", a IA:
1. gera a ficha do lugar (altura de cada coluna, declive, água, acessos, vizinhos, imagens), sem adivinhar nada;
2. faz a entrevista (o programa cabe no lugar? quem mora? qual a assinatura?);
3. propõe a implantação tracejada na mesa, nas coordenadas dela (o rabisco é só dica);
4. desenha cada construção para aquele chão, com o kit, as referências do E2 e o inspetor;
5. mostra a folha do lote no olho (o lugar com as obras no relevo de verdade), para o usuário aprovar antes de
   existir no jogo;
6. só com a aprovação, materializa no jogo pelo `mesa construir`, para a revisão física.

**Mistura das duas ideias:**
- **lote**: o sob medida, para a capital, a vila e os sítios com história;
- **construção pronta**: o que já existe (ferramenta `C`), para casa comum de NPC;
- **gerador de variantes**: as casas comuns em quantidade, no E5.

Na mesa, lote e construção pronta são ferramentas e desenhos diferentes.

**Plano técnico:** [`MESA_LOTE.md`](MESA_LOTE.md). Sessões L1 (lote na mesa, ficha do lugar), L2 (obra escrita para
o chão real, implantação, folha do lote) e L3 (a skill `/lote` e o primeiro lote de verdade, na área u0003).

**Portão:** um lote rabiscado vira, pela conversa, um lugar que o usuário aprova no olho e depois no jogo, com as
obras nascidas do relevo.

---

## E5. Composição (5-8 sessões)

**Objetivo:** a vitrine com vida. Cada lugar nasce de uma ficha, não de uma contagem de casas.

**Ordem:**
1. **Fichas dos lugares,** aprovadas antes de construir:
   - a capital (hub: castelo, catedral, Guilda, taverna, mercado, muralha);
   - a vila pequena (função forte; proposta: pastoril, com curtume);
   - 10 a 15 sítios.
   - Cada ficha tem: economia, ocupantes com nome e ofício, o objeto assinatura de cada casa, a quest que nasce
     ali e a ligação com outros sítios.
2. **Rede de quests encadeadas,** em rascunho: quem manda o jogador para onde. Isso define as estradas e
   trilhas, porque o caminho existe porque alguém anda nele.
3. **Estradas e trilhas** traçadas na página, pavimentadas pelo pincel de estrada (perfil, declive, pontes,
   degraus).
4. **A vila pequena primeiro** (menor, mais rápida para ajustar), **depois os sítios, depois a capital**.
5. **Entornos:** cada sítio com cerca, plantação, pomar, espantalho, carroça, poço, o que contar quem mora ali.
6. **Densidade:** conferir no olho que nenhum ponto da vitrine fica a mais de 150-250 blocos de algo
   interessante.

**Regras (de [`VITRINE_1_CAMPINA.md`](VITRINE_1_CAMPINA.md)):**
- nenhuma casa sem função;
- casa bonita sem função só sozinha;
- o rio conversa com as construções;
- nem todo lugar tem tudo.

**Portão:** o usuário percorre a vitrine no jogo seguindo uma cadeia de quests de ponta a ponta (com
NPCs-placeholder) e sente que "é uma região viva".

---

## E6. Marcos (3-5 sessões)

**Objetivo:** as peças únicas que fazem a vitrine ser lembrada.

- **A ruína colossal do Império** (âncora visual). Ela tem que ser um lugar e não um enfeite:
  - os construtos em ruínas e um acampamento de bandidos ocupam a ruína;
  - os painéis em relevo contam a história e uma quest manda decifrá-los;
  - um caminho leva ao topo, que é o mirante da vitrine;
  - a escala é de verdade, com a cantaria de 3x3 e entulho do tamanho de casas.
  - **Formato a decidir** (estátua caída do Imperador, torre partida, aqueduto).
- **A dungeon:** catacumbas sob o castelo, ou dentro da ruína.
  - Autoral, em vários níveis, sem as salas retangulares da dungeon do `osw`.
  - **É o primeiro ensaio de volume** para a vitrine 2.
- **As formações do planalto** (mesa, arcos, menires) e a cachoeira, no capricho final.

**Portão:** de qualquer ponto da vitrine se vê a ruína, e chegar lá vale a viagem.

---

## E7. Fechamento (1 sessão)

- Roteiro de teste completo no jogo, com teleportes para cada lugar.
- **Lições:** o que funcionou, o que foi difícil, o que vira ferramenta para a vitrine 2.
- **Limpeza do `osw`:** apagar o que não foi usado.
- Atualizar `VITRINE_1_CAMPINA.md` e a documentação do método.

## 4. Riscos

| Risco | O que faz |
|---|---|
| As construções não chegam no nível do Wynncraft | portão do E2 antes de qualquer gasto em terreno ou página; parar e repensar o método |
| O olho não bate com o jogo | portão do E1 com casa vanilla e peça da forja conhecidas |
| O patch de altura do tamanho da vitrine pesa no Java | verificar no início do E3; alternativa é uma camada de altura por bloco |
| Os blocos da forja atrasam | o kit por papel deixa construir com vanilla e trocar depois |
| A página vira um projeto grande demais | o E4 começa só com pintar, traçar e alfinete; o painel do mod fica para depois |
| Densidade sem qualidade de novo | sítios com ficha aprovada; nenhum entra sem função e entorno |

## 5. Contas

- **Sessões, por etapa:** E0 1; E1 1-2; E2 4-6; E3 3-4; E4 2-3; E4b 3-4; E5 5-8; E6 3-5; E7 1.
- **Total:** cerca de **20 a 30 sessões**, mais o trilho de blocos em paralelo.
- **O primeiro marco de decisão é o portão do E2,** depois de umas 6 a 9 sessões.

## 6. Decisões tomadas (2026-11-26)

1. **A vitrine é um mundo novo, só dela.** Os mundos de teste do `osw` (`run-server/w4` e os anteriores, do
   W0 ao W7) ficam esquecidos e não são base para nada.
2. **O E3 (terreno e rio) só começa depois do portão do E2.** Isso vem do princípio 2: o maior risco primeiro.
3. **Nomes são irrelevantes no piloto.** A ferraria e a taverna do E2 são genéricas do Reino, sem lugar ou nome
   definidos. Nomes e pertencimento entram nas fichas do E5.
4. ~~Os blocos P1 vêm antes do E2, em lotes com subagentes.~~ Substituída pela decisão 5.
5. **Cubos ficam com o vanilla; a forja faz só blocos com forma (decisão do usuário, 2026-11-26).** A lista de
   blocos caiu de 39 P1 para os objetos que dão vida, feitos um por vez pelo usuário
   ([`MESA_BLOCOS_LOTES.md`](MESA_BLOCOS_LOTES.md)). A retextura vira o trilho C, depois do portão do E2. O
   E2 pode começar antes dos blocos novos, porque o kit por papel põe vanilla ou um bloco que já existe no
   lugar e troca depois. A nota de qualidade de cada construção continua esperando os objetos dela.
