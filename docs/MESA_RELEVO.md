# Projeto Mesa: a skill `/relevo` e a prévia de terreno (ideia, ainda não feita)

> Anotado em 2026-11-28, ao fim da sessão do lote u0012 (Granja das Ervas). Para quem continuar em outra
> sessão: leia este arquivo, [`MESA_PAGINA.md`](MESA_PAGINA.md) (seções 4.1 e 6, a ferramenta de terreno que já
> existe) e [`MESA_LOTE.md`](MESA_LOTE.md) (a skill `/lote`, que é o modelo do fluxo).

## 1. O que o usuário quer

Poder dizer exatamente o relevo que quer ("um morro aqui, com um patamar para a casa e uma queda suave para o rio")
e **iterar até dar certo**, como já faz com os lotes e as obras: a IA propõe, o usuário olha e corrige, a IA refaz.

## 2. Onde estamos (verificado nos docs; o relevo não foi retestado hoje)

Já existe, desde a sessão 2 do E4 (2026-11-27):
- Na mesa, a área com classe `nivelar`, `elevar`, `baixar` ou `suavizar`, com os números no painel da marca
  (`altura`, `quanto`, `largura` da rampa, `borda` = `talude` ou `arrimo`).
- O efeito só sai em `python -m mesa construir`: o terreno inteiro remonta (~3 min), e o rio, o chão e as
  árvores se refazem por cima. A página mostra a área, nunca o resultado.
- O portão do E4 ("o usuário vê no jogo e na página") ainda está aberto: nenhuma marca de terreno foi exercitada
  de ponta a ponta com o usuário. O `/lote` lê o chão e assenta a obra, mas **nunca remodela o relevo**.

## 3. O que falta (duas peças)

### 3.1 Prévia rápida do relevo
Cada tentativa hoje custa um `construir` completo. A prévia refaz **só a região afetada**, sem água, árvores,
obras nem export, e a página mostra o resultado na hora ou em poucos segundos.
- **Primeiro medir** onde estão os ~3 min (pincéis de relevo? rio? vegetação? olho de região?). O desenho abaixo
  depende disso; se o relevo sozinho for rápido, a prévia é só rodar os pincéis em um recorte.
- Saída: um recorte de `altura` + imagem de cima (curvas de nível a cada 1 e 5 blocos, sombreado) e, se der, um
  isométrico do recorte, gravados em `out/relevo/<id>/` e servidos pela mesa.
- Na página: uma camada **"prévia do relevo"** (liga/desliga, como as camadas de `mesa.js`), mostrando o depois
  sobre o antes, com o delta de altura em cores (sobe/desce) e o número do chão sob o cursor.
- Comando proposto: `python -m mesa relevo <id|area> previa`. A mesa pode disparar pelo servidor (`api/relevo/...`),
  como já faz com a ficha do lote (`api/lote/<id>/ficha`).
- Limite honesto: a prévia mostra a forma do chão, não a água nem a vegetação que ele muda. O `construir` continua
  sendo o resultado final.

### 3.2 A skill `/relevo` (o fluxo por conversa)
Mesma estrutura do `/lote` (ler, entrevistar, propor, o usuário olha e corrige, só então vai ao jogo):
1. **Ler o lugar**: `python -m mesa relevo <area> ficha`: alturas, declividade, patamares naturais, água e de que
   lado, de onde se vê (reaproveitar `mesa/lote/ficha.py`, que já faz isso para o lote).
2. **Entrevista curta**: o que o usuário quer sentir ali (mirante, quintal plano, queda para o rio), qual obra
   vai por cima, o que não pode mexer (água, árvore marco, estrada). Proposta já escrita para ele só corrigir.
3. **Propor como marcas da IA tracejadas** (`autor: ia`, `estado: proposta`, com `por_que`), usando as classes
   existentes: `nivelar` (patamar), `elevar`/`baixar` (morro, baixada), `suavizar`. Escrever num yaml
   (`out/relevo/<id>/proposta.yaml`) e importar como o `lote implantar` faz.
4. **Prévia** (3.1) e mostrar ao usuário com a autocrítica antes: degrau seco, patamar pequeno demais, rampa que
   corta a estrada, desnível que a obra não aguenta. Ele aceita, arrasta, ou pede mudança; a IA reescreve e roda a
   prévia de novo. Só **a pedido ou na aprovação** rodar o `construir`.
5. **Ao jogo**: `construir` + `instalar --esperar`, e só chamar o usuário quando estiver pronto para entrar no
   servidor (regra salva na memória: a IA faz o rebuild).

### 3.3 Integração com o `/lote`
"Primeiro o relevo, depois a casa" já é regra do `/lote`. Hoje a skill só escolhe patamares existentes. Com o
`/relevo`, quando o lugar não tem patamar bom, o `/lote` chama o fluxo do relevo na etapa da implantação (propor
um `nivelar` por obra, ou um patamar grande para o pátio) em vez de torcer a obra para caber. Pontos a decidir:
a ficha do lote passa a listar "relevo proposto" ao lado de caminhos e cercas, e `mesa lote posicoes` ou
`construir` aplica o terreno antes das obras (a ordem já é essa em `terreno/marcas.py`: relevo, depois obras).

## 4. Integração com a mesa (UX)

- Nova ferramenta ou modo **"relevo"** na barra, que só mostra as marcas de terreno, as curvas de nível e o delta
  da prévia (os outros lotes e linhas somem), no espírito do foco (`F`) e das camadas já feitas.
- Painel da marca de terreno com os campos numéricos que já existem **mais um botão "prévia"** e o delta médio e
  máximo ("sobe até 4 blocos, desce até 2").
- Camada **"prévia do relevo"** com atalho próprio; o antes e depois (`B`) continua valendo para o `construir`.
- Propostas da IA de terreno aparecem na lista como as dos lotes ("propostas da IA", com aceitar e descartar).

## 5. Plano em sessões (estimativa)

1. **Medir e fazer a prévia** (1 sessão): perfilar `mesa terreno`, extrair o relevo isolado, comando `relevo previa`
   e a camada na página. Testes em `worldgen/tests/`.
2. **A skill `/relevo`** (1 sessão): `ficha` do relevo, importação das propostas, o texto da skill, ensaio com um
   relevo real que o usuário pedir.
3. **Integração com o `/lote`** e o portão do E4 (meia sessão): o usuário pede um relevo, itera, e vê no jogo.

**Portão:** o usuário descreve um relevo em palavras, vê a prévia, corrige em até poucas rodadas, e o resultado no
jogo bate com a prévia.

## 6. Perguntas em aberto

- A prévia deve mostrar também o rio recalculado perto do relevo? (o rio depende do relevo; pode ser um segundo nível
  de prévia, mais lento.)
- Vale um pincel novo (`terraço`, `escarpa`, `leito de rio`) ou as quatro classes bastam? Decidir com um relevo real.
- Onde guardar propostas de relevo que ainda não viraram marca (arquivo ou direto no `marcas.json` como proposta)?
- Como a prévia lida com a regra do jogo de limitar o chão dentro de polígonos de água (lição do E3: o jogo limita
  o chão a nível+1 dentro de qualquer polígono de água)?

## 7. Prova de conceito (2026-11-28): o vulcão e o maciço da gaveta

Pedido do usuário: antes de escrever o plano, testar na própria Campina um vulcão e montanhas nevadas com a base
afundada para dentro ("uma gaveta aberta, sem a gaveta"), várias cachoeiras épicas e platôs levando até lá.

### 7.1 O que ficou no mundo

| O quê | Onde (mundo) | Como |
|---|---|---|
| Vulcão do sul | centro x 376, z 446 | pincel novo `vulcao`: borda da cratera em y 250, lagoa de lava no fundo (y 216), sulcos radiais, degraus de rocha em manchas na saia, cone parasita a sudoeste; pele de cinza, neve na borda, rocha escura e lava na cratera |
| Paredão nevado | x -594..+266, z -1024..-774 | `planalto` de um lance só (`patamar: false`, `recorte: 1.8`), ~150 blocos de face; picos nevados por uma `serra` que só sobe dentro do contorno (`dentro:`) |
| A gaveta | boca em x -164, z -774 | três câmaras emendadas (pincel novo `camara`): ~280 blocos de largura, ~60 de altura, ~70 de fundo, piso em y 118 |
| Três saltos | na frente da gaveta | cada um sai de uma lagoa de degelo na beira do paredão: 136, 141 e 67 + 64 blocos (o leste em dois andares) |
| Poço da gaveta e patamares | z -774..-560 | o poço recebe os saltos; o afluente desce três patamares (y 119, 104, 90) com uma queda em cada um |

Saíram a colina do sul (virou o vulcão) e a colina norte (virou os patamares); o bosque da serra desceu dos picos para
os patamares.

### 7.2 O que mudou no código

- `relevo.py`: pincel `vulcao`; pincel `camara` (não mexe na altura, só é lido pelo vão); `planalto` ganhou
  `patamar` e `recorte`; `serra` ganhou `dentro`/`borda_dentro`.
- `vaos.py` (novo): lê os pincéis `camara` e manda as câmaras para o pacote. O Java já escavava câmaras
  (`CaveModel.java`): **não precisou recompilar nada**. É o "osw como motor": só a conta de escavar.
- `chao.py`: área de chão com `acima`, `abaixo`, `faixa` (linha da neve ondulando) e `ingreme` (`true` pinta também a
  encosta forte, `"so"` só ela). É o que põe neve no alto, cinza no vulcão e lava na cratera.
- `agua.py`: um patamar de até 3 blocos no meio de um despenhadeiro de 30+ vira parte da queda (antes ficava uma poça
  pendurada na parede).
- `previa.py` (novo): **a prévia rápida**. `python -m mesa.terreno.previa campina x0 z0 largura profundidade
  [--de sul] [--k 0.18]` roda só os pincéis no recorte e desenha a vista de cima e uma vista oblíqua em voxels com as
  câmaras escavadas, em `out/relevo/<nome>/`.
- `mapa.py` e `regiao.py`: o rótulo aceita item sem `pontos` (a câmara tem `centro`).
- Testes: `test_vulcao_e_camara` novo; dois testes de água ajustados (abaixo, em 7.3).

### 7.3 Por que levou ~1 hora (as dificuldades, em ordem)

1. **Não havia prévia.** O único jeito de ver o relevo era o `construir` inteiro (~4 min 30 s). Antes de esculpir,
   medi: o relevo da vitrine toda leva 80 s (a `serra` calcula ruído na grade inteira, ~54 s), mas **um recorte de
   512 x 512 leva ~1 s**. Com isso escrevi a prévia (~15 min, incluindo o desenho em voxels, porque um mapa de
   alturas comum não mostra a gaveta: ela é um vazio debaixo do chão). A própria medição estourou o limite de 2 min do
   comando e teve de ir para o fundo.
2. **Quatro rodadas de ajuste visual pela prévia** (cada uma ~15 s de cálculo, mais olhar e corrigir):
   - o vulcão saiu um cone de trânsito com anéis regulares: vieram os sulcos mais fortes, os calombos, os degraus só
     em manchas e as nervuras no topo;
   - o paredão saiu em dois degraus, com uma prateleira de grama no meio e cara de caixa: veio o `patamar: false`,
     o `recorte`, os picos colados na borda (`dentro`) e o contorno largo, curvando para dentro da serra;
   - a prévia escurecia o paredão inteiro como se fosse caverna e escondia a boca (erro meu no sombreamento);
   - a lava "sumiu": estava lá, só que a câmera baixa não enxergava o fundo da cratera (conferido na vista de cima).
3. **Dois `construir` perdidos** (~9 min): o mapa e depois o olho de região quebraram ao pôr o rótulo da câmara, que
   não tem `pontos`. O primeiro erro apareceu no mapa; o mesmo erro no olho só apareceu na rodada seguinte.
4. **Os testes da água levam ~6 min por rodada, e foram quatro rodadas** (~25 min, a maior parte do tempo):
   - o teste do vulcão pegou um erro real: a saia levantava o chão em até 2,5 blocos fora do vulcão (corrigido);
   - "leito seco" no afluente: a amostra do teste caiu bem na beira de uma queda de 4 blocos da campina, onde o chão é
     o do patamar de cima. É assim em toda queda; o teste passou a ignorar a amostra a até 3 blocos de uma mudança
     de nível;
   - "degraus demais": os córregos desciam a encosta nevada em 15 degraus, uma escada de quedas. Isso também não era
     o pedido (cachoeira épica é um salto só). Redesenhei: lagoas de degelo na beira do paredão e um salto direto;
   - sobraram poças de 1 bloco penduradas na face (saliências do paredão): veio a regra nova do `agua.py`;
   - o salto leste ficou em dois andares (67 + 64) com um poço no meio, que é desenho e não escada: a regra do teste
     ("menos níveis que comprimento/15", feita para rios longos de planície) passou a aceitar até 3 níveis em rio
     curto.
5. **O servidor estava ligado**: o pacote ficou pendente até ele parar.

Conta aproximada: testes ~25 min, `construir` ~15 min (3 rodadas), prévia e ajustes ~15 min, leitura do código e
medição ~10 min.

### 7.4 O que fica mais rápido da próxima vez

- A prévia já existe: o ciclo "pedir, ver, corrigir" agora é de ~15 s por rodada, não de 4 min.
- Rodar só os testes que tocam o que mudou enquanto itera, e a bateria toda uma vez no fim.
- A `serra` em janela (como os outros pincéis) deve tirar a maior parte dos 80 s do relevo inteiro.
- Os rótulos do mapa e do olho já aceitam pincel sem `pontos`.

### 7.5 Limites que já se veem

- O teto da gaveta é liso (três bolhas redondas): o relevo áspero do teto (`rough`) depende da configuração de
  caverna, que a vitrine não tem.
- As pontas do paredão ainda têm algo de caixa.
- A prévia não mostra água nem árvores; o mapa geral e a vista isométrica não mostram a neve. O jogo é o teste.
- Arco, beiral e cogumelo de pedra (pôr pedra onde é ar) continuam fora: é a próxima peça (seção 3 do plano, a reescrever
  depois do veredito no jogo).

## 8. Plano revisto depois da prova (2026-11-28)

A prova mostrou que o relevo épico cabe no que temos (mapa de alturas + câmaras do osw como motor + pele por altura
e inclinação), mas que o tempo foi para **descobrir regras tarde** (seção 7.3). O plano abaixo substitui a ordem da
seção 5: primeiro a fundação que tira o retrabalho, depois a skill com a entrevista, depois a pedra no ar.

### R0 — Fundação (1 sessão): ver rápido e saber as regras antes de esculpir

1. **Prévia como ferramenta da mesa.** `python -m mesa relevo previa <x0 z0 largura profundidade | área>` (o
   `mesa.terreno.previa` de hoje, promovido), servida em `api/relevo/previa` e mostrada numa camada da página
   ("prévia do relevo", liga/desliga), com a vista de cima, a oblíqua em voxels (gira em 4 lados) e o delta de
   altura sobre o antes. Meta: **até 15 s por rodada**. Junto, a `serra` passa a calcular só na janela dela (hoje
   ~54 dos 80 s do relevo inteiro).
2. **Ficha dos pincéis.** Uma página (`docs/MESA_PINCEIS.md`) com cada pincel: campos, o que faz, as pegadinhas
   (o `planalto` faz degrau sozinho acima de 18 blocos sem `patamar: false`; `topo` só sobe; a `serra` soma em
   tudo em volta sem `dentro`; a câmara precisa de piso igual ao chão da frente) e **uma imagem da prévia** de cada
   um, gerada por comando (a ficha se refaz sozinha quando um pincel muda).
3. **As regras da água numa página só** (`docs/MESA_PINCEIS.md`, seção água): o chão limitado a nível+1 dentro de
   qualquer polígono de água; a água segue o chão em patamares (córrego em encosta vira escada: cachoeira épica = lagoa
   na beira + salto); saliência curta no meio de um despenhadeiro vira parte da queda; poço fora do teto de câmara;
   rio que sai de lago começa no nível do lago.
4. **Teste de fumaça rápido** (`tests/test_relevo_fumaca.py`, segundos): cada pincel, num recorte pequeno, passa por
   todos os consumidores (relevo, prévia, mapa, olho de região, pacote, `checar`). Pincel novo sem esse teste não
   entra. Pega em 1 s o que custou dois `construir` na prova.
5. **Testes de água num recorte.** As mesmas regras de hoje (não vaza, não derrama, sem escada em rio longo), rodando
   só na janela que mudou: a bateria da vitrine inteira (~6 min) fica para o fim, uma vez.
6. **Carta de estilo do relevo** (`docs/MESA_RELEVO_ESTILO.md`) com as referências do usuário guardadas no repositório
   (`docs/referencias/relevo/`) e **medidas**: proporção cratera/base, altura de paredão contra a planície, quanto
   do mapa é "morno" (desnível < 10 em 200 blocos), largura de patamar, frequência de reentrâncias. Regras que a IA
   confere na prévia antes de mostrar (protagonista vertical por área; transição é escarpa ou degrau, não rampa
   morna; nada regular sem ruído; paredão alto com reentrância ou boca). A carta é **piso, não molde**, e só o
   usuário troca as referências.

### R1 — A skill `/relevo` (1 sessão), com entrevista de ideias

Mesma estrutura do `/lote` (ler, entrevistar, propor, o usuário olha e corrige, só então o jogo), com uma entrevista
no espírito da forja (`.claude/skills/forge/entrevista.md`): **poucas rodadas de múltipla escolha, e a IA traz ideias,
não só perguntas**.

1. **Ler o lugar** (sem parar): `mesa relevo <área> ficha` — alturas, inclinação, água e de que lado, o que tem em
   volta (lotes, estradas, rios, obras), de onde se vê. Reaproveita a ficha do lote.
2. **Entrevista — PARADA 1.** Pule o que o pedido já respondeu; recomendação sempre como primeira opção.
   - *Rodada 1, a ideia:* o que o jogador deve sentir (assombro, ameaça, refúgio, mistério), o papel do lugar
     (marco visto de longe, obstáculo, passagem, destino), a escala (colina, montanha, cordilheira), referência
     (imagem, só texto, ou a IA propõe).
   - *Rodada 2, o lugar e a vizinhança:* o que não pode mexer (rio, estrada, lote, árvore-marco), como emenda com o
     lado (escarpa, rampa larga, vale de transição), de onde o jogador chega e o que vê primeiro.
   - *Rodada 3, dentro e em cima:* tem vão (caverna, salão, gaveta, túnel), tem água (lagoa, salto, rio que nasce
     ali), o que vai morar ali depois (vila, ruína, dungeon, mirante).
3. **As ideias da IA (a parte que agrega).** Antes da ficha, a IA devolve **2 ou 3 variações diferentes de verdade**
   (silhueta ou papel no mundo, não a mesma forma com outra pele), cada uma com uma frase, a silhueta em uma linha, o
   ponto focal e **um croqui da prévia** (rodar a prévia é barato). E propõe **ganchos** que o usuário não pediu mas
   que fazem o lugar viver, cada um em meia frase e com o porquê:
   - "uma estrada subindo os patamares em zigue-zague até a boca da gaveta dá a chegada de cena";
   - "uma ponte de corda cruzando na frente do salto central";
   - "um mirante no ombro do vulcão, de onde se vê a campina inteira";
   - "o rio de lava esfriado virando a trilha escura que desce para a vila";
   - "uma ruína dentro da gaveta, meio afogada pelo poço" (gancho para o `/quest` e o `/lote`).

   O usuário escolhe, mistura, recusa ou pede outra rodada. Gancho aceito vira marca da IA tracejada (estrada,
   lote-rascunho, alfinete) com `por_que`.
4. **Ficha do relevo — PARADA 2:** a variação escolhida, os pincéis e câmaras previstos, a água, os ganchos aceitos, o
   que muda em volta (o que sai, o que se move) e a autocrítica pela carta de estilo.
5. **Propor e iterar:** pincéis como proposta (`autor: ia`, `estado: proposta`, `por_que`), prévia a cada rodada
   (até 15 s), autocrítica antes de mostrar (degrau seco, cara de caixa, forma regular, água em escada, transição
   morna). O usuário corrige em palavras; a IA reescreve e roda a prévia de novo.
6. **Ao jogo — PARADA 3 é a aprovação:** os testes de fumaça e de água do recorte, depois `construir` + `instalar
   --esperar` + religar o servidor; a bateria inteira uma vez. Só então chamar o usuário (regra da memória: a IA faz
   o rebuild).

### R2 — Pedra no ar (1 a 2 sessões): arcos, beirais, cogumelos, pontes de pedra

As câmaras tiram pedra; falta pôr pedra onde é ar. Forma 3D gerada num recorte (campo de densidade) e assentada como
peça (o caminho das árvores e das obras), com a pele por cima (grama no topo do arco). Se ficar pesado ou feio, o passo
seguinte é um "volume 3D" lido pelo Java como o patch de altura. Junto, o teto áspero das câmaras (o `rough` precisa de
uma configuração de caverna na vitrine). Começar pelo que a prova pediu: lábio de beiral sobre a gaveta e um arco.

### R3 — Integração (meia sessão)

- O `/lote` chama o fluxo do relevo quando o lugar não tem patamar bom (seção 3.3), e os ganchos do `/relevo` viram
  lotes-rascunho para ele.
- Modo "relevo" na barra da mesa (só marcas de terreno, curvas e a prévia) e propostas de terreno na lista com aceitar
  e descartar (seção 4).

**Portão:** o usuário descreve um relevo em palavras, recebe variações e ganchos que melhoram a ideia, vê a prévia,
corrige em poucas rodadas, e o resultado no jogo bate com a prévia.

### R0 — como ficou (2026-11-28)

Feito numa sessão, na ordem do plano:

| Peça | Onde | Resultado |
|---|---|---|
| Prévia na mesa | `python -m mesa relevo previa <id \| caixa> [--de ...\|todos]`; `POST /api/relevo/previa`; tecla **E** e camada "prévia do relevo" na página (vista de cima no mapa, painel com a oblíqua que gira nos 4 lados, delta das propostas, avisos da carta) | ~5 a 15 s por rodada; o recorte é calculado com 96 blocos de folga (`relevo_recorte`), então bate com o `construir` |
| Serra em janela | `relevo.py` | relevo da vitrine inteira 80 → 48 s, resultado idêntico (conferido pincel por pincel) |
| Relevo incremental | `mesa/terreno/incremental.py` (usado pelo `montar`) | só a janela que mudou é refeita; `montar` 106 → ~16 s quando pouco mudou; igual ao recálculo inteiro em 6 casos de teste |
| Ficha dos pincéis + galeria | [`MESA_PINCEIS.md`](MESA_PINCEIS.md), `docs/pinceis/`, `python -m mesa relevo pinceis` (~5 s) | cada pincel com a pegadinha e a imagem; o ciclo rápido em uma tabela |
| Regras da água | `mesa/terreno/regras_agua.py`, `python -m mesa relevo agua [id \| caixa]` | as mesmas regras nos testes e no comando; ~7 s (antes, 6 min de bateria) |
| Teste de fumaça | `tests/test_relevo_fumaca.py` (23 testes, ~15 s) | cada pincel por todos os consumidores; já pegou 3 pincéis que mudavam com o recorte (agulhas, estrada, suavizar), corrigido pela folga |
| Carta de estilo | [`MESA_RELEVO_ESTILO.md`](MESA_RELEVO_ESTILO.md), `docs/referencias/relevo/`, `mesa/terreno/carta.py` | as 5 prints do usuário com o que cada uma ensina; 10 regras; 4 medidas automáticas na prévia, calibradas na Campina (o vulcão leva aviso de "falta paredão") |

A bateria da mesa (fumaça, E3, vegetação, E4, construir, lote: 68 testes) passa em ~2 min.

Limites que continuam: a água não dá para recortar (o nível de um rio depende do caminho desde a nascente): o comando
roda a água inteira (~5 s) e confere só a caixa. A prévia não mostra água nem árvores. A grade grossa e os biomas
(~10 s do `montar`) ainda são refeitos sempre.

Próximo: **R1**, a skill `/relevo` com a entrevista de ideias.

### R1 — como ficou (2026-11-28)

| Peça | Onde | O que faz |
|---|---|---|
| Pedido na mesa | área `classe: relevo` (tecla A, classe "relevo"; cor laranja), o pedido na nota | não vira nada sozinho: é o alvo do `/relevo` |
| Propostas de pincel | `terreno/relevo_<id>.yaml`, itens com `estado: proposta` | o carregamento separa (`Vitrine.terreno_propostas`): **só a prévia** (comando e tecla E) os vê, com o delta; o `construir` não. `substitui: [ids]` tira pincéis valendo enquanto a proposta vale |
| Ficha do relevo | `python -m mesa relevo ficha <id> [alvo]` (~15 s), `mesa/relevo/ficha.py` | do lugar guardado: alturas, queda, grade de medianas, patamares, paredões, água, **os pincéis que já moldam a área**, marcas com "não mexer", árvores, chegadas, a carta de hoje; `mapa.png` com grade de coordenadas e a prévia de hoje dos 4 lados |
| Variações e croquis | `out/relevo/<id>/proposta.yaml` (formato em `mesa/relevo/proposta.py`); `python -m mesa relevo croquis <id>` (~10 s por variação) | uma prévia por variação numa folha (`croquis.png`: oblíqua, de cima, delta, título e as medidas da carta) |
| Propor, aceitar, descartar | `python -m mesa relevo propor <id> [--variacao a]`, `aceitar <id>`, `descartar <id>`, `lista` | propor escreve o `relevo_<id>.yaml` e põe os ganchos como marcas tracejadas da IA (`relevo: <id>`), troca as não aceitas a cada vez, e roda a prévia dos 4 lados; aceitar passa a valer, tira os substituídos do arquivo de origem (comentados no fim do `relevo_<id>.yaml`) e aceita os ganchos; descartar tira o que ainda é proposta |
| A skill | `.claude/skills/relevo/SKILL.md` + `entrevista.md` | ler, entrevistar (3 rodadas no máximo), variações com croqui e ganchos, ficha, propor e iterar com autocrítica, aceitar e levar ao jogo |
| Testes | `tests/test_relevo_r1.py` (8, ~10 s) | proposta fora do construir, `substitui`, croquis, propor/aceitar/descartar numa cópia da Campina, ficha |

Respondidas da seção 6: as propostas ficam no próprio terreno da vitrine com `estado: proposta` (não no
`marcas.json`); as classes de pincel de hoje bastam para começar (pincel novo segue a receita do `MESA_PINCEIS.md`).
Água e pele entram na aprovação (o `relevo agua` confere depois do `aceitar`).

Falta do R1: o **ensaio com um relevo real que o usuário pedir** (o portão é dele). Próximo: R2, pedra no ar.

### R1 — o ensaio (2026-11-28): o vale encantado (`u0014`)

Pedido do usuário: um vale com paredes fantásticas dos dois lados, rio com quedas d'água e vegetação bonita, estrada num
dos lados. Entrevista em uma rodada (extensão até o afluente, torres de rocha de 50 a 70, salto do morro do marco,
estrada na margem sul); três variações com croqui; escolhida a C, **a garganta que se abre**: fenda de ~45 blocos com
paredes de 154 e 162 guardando o salto de 46 blocos do morro, abrindo num vale largo de paredes de 122 e 128 até o
afluente_norte. 14 pincéis em `terreno/relevo_vale_encantado.yaml`, gruta atrás do salto (câmara), lagoa do marco,
poço do salto e rio do vale (`agua/`), 7 ganchos (estrada da margem sul, caminho do mirante, trilha até a u0007,
bosque, campo florido, dois alfinetes).

O que o usuário corrigiu na prévia, e virou regra na skill:
- **mais junção entre os níveis** (queda abrupta, mas emendada): patamar no meio das paredes, ombros de altura média
  entre a fenda e o vale aberto, borda um pouco menos vertical;
- **aberturas entre as paredes**: o `recorte` puxava as bordas de pincéis vizinhos e deixava rachaduras de ~20 blocos
  (vistas na grade de alturas); os contornos agora se sobrepõem;
- **parede só de pedra é feia**: não havia como pintar a face. Nasceu a pele das paredes (`mesa/terreno/parede.py`,
  `paredes:` no `chao.yaml`), com a mesma escolha de bloco no jogo e na prévia.

Ele gostou das encostas caminháveis (os patamares e taludes): ficam. Aprovado na prévia; `construir` feito.

### A água refeita (2026-11-29), depois do primeiro jogo

O usuário viu no jogo: rios iguais a canaletas, cachoeiras que não caíam (viravam uma escada de poças) e encontros
em alturas diferentes. As causas, todas do motor da água:

| Sintoma | Causa | Conserto |
|---|---|---|
| a cachoeira não cai | o `dique` levantava chão seco na fresta entre os polígonos de dois patamares: um muro na boca | água decidida por coluna; soleira de 1 bloco; poço no pé |
| escada de poças | um patamar a cada 5 a 14 blocos numa encosta | patamar mínimo de 24: os degraus viram uma queda |
| paredão comido (não aparecia na prévia) | a várzea rebaixava até 154 blocos em volta de um salto | teto na várzea (`vale`) e na beira dos lagos |
| placa de água na face | o contorno das lagoas passava da beira | `recorte` por lago; as lagoas da gaveta recuaram 12 blocos |
| encontros desnivelados | o afluente não chegava plano; o `sangradouro` nem alcançava o principal | trecho de chegada no nível; regra `fozes` |
| canaletas | seção, largura e leito quase constantes | ritmo de poço, raso e garganta; margens independentes; ilhas, pedras, mosaico |

No mesmo dia, segundo retorno: **o relevo que leva a queda tem que ser natural**. A queda funcionava, mas era uma
fita num muro liso, ou saía de um ressalto. Entraram o circo de rocha em cada queda (`moldar_queda`,
[`MESA_PINCEIS.md`](MESA_PINCEIS.md)) e a **vista do jogador** em perspectiva (`mesa/terreno/vista.py`,
`mesa relevo quedas`), que é onde se julga uma queda.

Os testes antigos só perguntavam se a água **vazava**. Os novos perguntam se ela **cai**, se os encontros batem e se
os polígonos são a água coluna por coluna. E a prévia passou a desenhar a água: sem isso o paredão comido só
aparecia no jogo. O Java não mudou.

### R2 — como ficou (2026-11-29): pedra no ar

| Peça | Onde | O que faz |
|---|---|---|
| Três pincéis novos | `arco`, `beiral`, `cogumelo` em `terreno/*.yaml`; `mesa/terreno/rochas.py`; ficha em [`MESA_PINCEIS.md`](MESA_PINCEIS.md) | não mexem no mapa de alturas: cada item vira uma forma 3D (distância a uma curva/beira + ruído 3D), assentada no chão (`enterra` 3) e vestida com a pele das paredes nas faces e grama no alto (só onde a cara de cima é quase plana) |
| Ao jogo | `pacote.py`: uma peça por item (template sem ar, `reserve: false`) | o caminho das árvores; **o Java não mudou** |
| Chão em volta | `chao.calcular`: árvore não nasce debaixo (até 24 acima do chão, e 2 em volta), planta não nasce no pé | |
| Prévia | a oblíqua e a vista de cima desenham os blocos de verdade; `previa.json` lista as rochas | a forma que passa da beira do recorte ganha o chão de um relevo maior (o pé não assenta na borda repetida) |
| Vista do jogador | `python -m mesa relevo rochas [id ...]` → `out/relevo/rochas.png` (~50 s); a `vista.render` agora vê pedra no ar e o vão das câmaras | o arco de frente para o vão; o beiral de lado, do vazio, na altura do lábio |
| Teto áspero | `aspero: N` na câmara (`vaos.py`); o pacote leva um `caves` só com o `chamber_rough` (raster de caverna zerado: nenhuma caverna natural) | a mesma conta no Java (`CaveModel`), na prévia e na vista |
| Testes | `tests/test_relevo_r2.py` (9, ~10 s); as três formas entram no teste de fumaça pela galeria | |

**O piloto na Campina** (`terreno/pedra_no_ar.yaml`, o que a prova pediu): o lábio do paredão sobre a gaveta em dois
trechos (`beiral_da_gaveta_oeste` e `_leste`, avanço ~20, deixando livres as três cachoeiras), a **porta da gaveta**
(arco de ~100 blocos sobre o afluente, na beira do último patamar, vão de 30: quem sobe pelo rio vê a gaveta
emoldurada) e o teto áspero nas três câmaras da gaveta (`aspero` 14/10/10).

Limites: a forma é escolhida entre as três (nada de escultura livre); o lábio segue a beira que a linha diz (linha
fora da beira = lábio torto); a vista do jogador não desenha árvores nem obras. Próximo: R3, integração com o `/lote`
e o modo relevo da mesa.

### R2 — o retorno do jogo (2026-11-29)

O usuário viu no jogo. **O arco ficou muito bom.** A gaveta, olhada como um todo, não:

| O que se vê | A causa provável (no motor, não no gosto) | O que falta na ferramenta |
|---|---|---|
| "três bolas esculpidas": duas menores dos lados e uma no meio | a gaveta são três `camara`, e a câmara é um elipsoide liso; de longe a silhueta de cada uma aparece | uma forma de vão que não seja elipsoide: boca irregular, câmaras que se fundem, abside, colunas |
| chão de dentro reto e sem vida, sem bioma | a câmara tem piso plano por definição e nada pinta o chão dela (o chão por área só olha o topo da coluna, que está acima do teto) | relevo do piso (degraus, blocos caídos, poças), chão e plantas de caverna, luz |
| colunas de pedra que não chegam ao chão | o vão corta a parte de baixo de colunas do mapa de alturas (as pontas da serra entre os saltos) e a de cima fica pendurada | uma regra no `checar`/teste: coluna com rocha acima do vão e ar embaixo, mais fina que N, é erro |
| paredões retos e monocromáticos | o paredão da gaveta não tem área de `paredes:` (só o vale tem): o jogo enche de pedra do bioma; e o `planalto` sem `patamar` faz parede vertical lisa | pele nas faces de toda a vitrine (não só onde alguém pediu); quebra da face (contrafortes, reentrâncias) como regra da carta |
| cachoeiras em fita | o salto sai de uma lagoa por um canal de largura fixa (`vale: 1`) e cai como uma lâmina de 1 a 3 blocos | queda com largura e véu (várias lâminas, espuma), lagoa que transborda numa beira larga |

**A lição de processo:** cada peça foi julgada sozinha (o arco pela vista dele, os lábios pela deles) e a gaveta, que
era o lugar, nunca foi olhada inteira contra a carta de estilo depois da R2. A prévia e as vistas existem; faltou o
passo "olhar o lugar inteiro de longe, como o jogador chega" antes de construir. Passa a ser regra do `/relevo`
(autocrítica) e de toda fase: **o portão de uma fase é o lugar inteiro, não a peça nova**.

Dificuldades desta sessão (para a próxima ir mais rápido):
- achar a beira de um paredão foi um script descartável (a maior queda em 4 blocos por coluna): vira comando
  (`mesa relevo beira <área>`, que devolve a linha pronta para um `beiral`);
- a oblíqua não mostra lábio nem vão: a vista do jogador é o juiz da pedra no ar e de câmara;
- a pele do vale (estratos avermelhados) destoou do paredão cinza: pele é escolhida pelo lugar em volta, não pelo
  último usado;
- um paredão de 140 pede avanço de 18+ no lábio, senão some.

Próximo, antes da R3: **refazer a gaveta** com o que falta acima (forma de vão, piso vivo, pele nas faces, sem
colunas penduradas, quedas largas), cada item como ferramenta reutilizável e com teste, e o portão sendo a vista
do lugar inteiro.

### A gaveta refeita (2026-11-29), com ferramenta

Cada problema do retorno virou peça reutilizável, com teste, e o portão foi a vista do lugar inteiro:

| Problema | Ferramenta | Onde |
|---|---|---|
| "três bolas" | pincel `salao`: a planta cheia de bolhas que se fundem; `boca` + `boca_altura` abrem uma boca só | `vaos.py` (`_salao`); a gaveta virou um salão de 33 bolhas |
| colunas que não chegam ao chão | `vaos.pendurados` (acha a rocha acima do vão que não encosta em nada) e a caverna viva emenda cada uma ao piso como coluna larga | confirmado antes de mexer: 6 pedaços soltos na gaveta antiga, um de 142 colunas (y 174..209) |
| chão reto e sem vida | `caverna.py`: piso, poças, plantas, líquen, trepadeiras com bagas, estalactites, colunas, para todo vão | `chao.yaml`, seção `caverna:` (padrão no código) |
| paredões monocromáticos | pele `rocha_da_gaveta` em todas as faces do maciço; prateleiras (`beiral` com `y`) em alturas diferentes | `chao.yaml`, `pedra_no_ar.yaml` |
| quedas em fita | saltos de 12/18/12 (eram 5/7/5) | `agua/rios.yaml`; `relevo agua` sem problemas |
| julgar só a peça | `mesa relevo lugar <id>`: 4 vistas de chegada e 2 de dentro, com o escuro da caverna | `vista.py` (`folha_do_lugar`) |

O que a própria ferramenta pegou no caminho (e foi consertado antes do jogo): a vista não escurecia a caverna (a
boca sumia); a câmera de dentro nascia dentro de um monte; a emenda de uma coluna só virava um poste de 50 blocos
(agora alarga 3 blocos com a beira roída); o piso com ruído fino parecia cubos soltos (agora montes largos em
degraus de 1); a vista testava 33 bolhas por passo de raio (agora usa a tabela do vão por coluna: 10 min → 2 min).

Limites: a queda continua sendo uma lâmina reta (largura maior, sem véu nem respingo); a vista não desenha a luz das
bagas nem árvores; o salão é feito de elipsoides (de perto a parede ainda é lisa entre as bolhas, só o teto é áspero).

**Aprovado pelo usuário (2026-11-29).** As lições, os erros e o guia do fluxo ficaram em
[`MESA_RELEVO_LICOES.md`](MESA_RELEVO_LICOES.md).

### Estado (2026-11-30)

| Fase | Estado |
|---|---|
| R0 fundação | feita (2026-11-28, 69a1090) |
| R1 skill `/relevo` + ensaio do vale encantado | feita (2026-11-28, 263b525 e 480c564) |
| Água refeita e circo de rocha nas quedas | feitas (2026-11-29, 8281899 e 50bdb9d) |
| R2 pedra no ar | feita (2026-11-29, 73f2950); gaveta refeita e aprovada (f5f0acd, 2026-11-29) |
| `relevo beira` e prateleiras refeitas | feitas (2026-11-30, 03a55cd) |
| R3 integração | feita (2026-11-30): veredito de patamar na ficha do lote, `mesa relevo patamar`, lotes-rascunho dos ganchos, modo relevo e propostas de terreno na mesa (seção "R3 — como ficou") |

| Ensaio-portão: o labirinto (`u0015`) | feito até o jogo (2026-11-30); aguarda o usuário ver no jogo (seção "O ensaio do labirinto") |

O portão do plano inteiro: relevo descrito em palavras, variações e ganchos, prévia, correção em poucas rodadas, e o
jogo bate com a prévia. Falta só o último passo (o usuário no jogo).

### R3 — como ficou (2026-11-30)

| Peça | Onde | O que faz |
|---|---|---|
| Veredito de patamar | `mesa/relevo/integracao.py` (`assentar`), seção "Assentar e relevo proposto" da ficha do lote | patamar bom = o maior patamar dentro do lote com 25% da área (entre 80 e 400 colunas) e 9+ de lado; sem ele, a ficha manda chamar o relevo em vez de torcer a obra |
| O que mexe no lote | `relevo_no_lote` (na ficha do lote) | os pincéis que alcançam o lote (valendo e **propostos**, que ainda não estão no lugar guardado), as marcas de terreno dentro dele e, se o lote veio de um gancho, de qual relevo |
| Rascunho de patamar | `python -m mesa relevo patamar <lote> [--relevo r]` (precisa da ficha do lote) | `out/relevo/<lote>/proposta.yaml` com (a) um `nivelar` no miolo do lote (o contorno a 60%, na mediana de dentro, talude 8) e (b) dois `nivelar` em degrau cortados na perpendicular da queda (só quando o chão cai 0,5+ a cada 10 e o degrau dá 2+); `destaque: false` tira os avisos da carta dos croquis. Daí é o fluxo do relevo: croquis, propor, aceitar |
| Ganchos que viram lote | `_ganchos` em `proposta.py` | o gancho `classe: lote` já entrava como lote `rabisco`; agora leva o `por_que` na marca, o `aceitar` lista os lotes-rascunho (`-> /lote <id>`) e lembra de rodar `mesa terreno`, e `mesa lote`, `mesa relevo lista` e o painel do lote dizem de que relevo ele nasceu |
| Modo relevo | tecla `M` / botão na barra (`mesa.js`) | só as marcas de terreno, os pedidos e os ganchos de relevo; os contornos dos pincéis dos `relevo_<id>.yaml` (proposta tracejada laranja, aceito fino); na vista de cima, curvas de nível a cada 5 blocos (a cada 25 mais fortes), calculadas uma vez do `altura.bin`; a lista também filtra |
| Propostas de terreno | topo da lista e painel do pedido; `GET /api/relevo`, `POST /api/relevo/<id>/aceitar\|descartar` | cada relevo (proposta, rascunho, ou todos no modo relevo) com a variação, os pincéis com o porquê, os lotes-rascunho e os botões aceitar, descartar (pede confirmação), prévia e croquis |
| Prévia de uma marca | botão "prévia desta marca" no painel da marca de terreno; `POST /api/relevo/previa` com `marca` | o antes sem a marca e o depois com ela (mesmo se ainda for proposta da IA); o painel da prévia diz quanto sobe e desce, quantas colunas mexe e quanto em média |
| Testes | `tests/test_relevo_r3.py` (7, ~25 s) | veredito, corte do polígono, gancho → lote-rascunho → aceitar, `relevos()`, aceitar/descartar pela mesa, prévia de uma marca proposta, rascunho de patamar numa ficha sintética |

Conferido na página (servidor de teste, vitrine de verdade, só leitura): o modo relevo esconde a história e as
outras marcas, as curvas aparecem nas paredes do vale encantado, e o painel do `u0014` mostra o relevo valendo com
os 14 pincéis. Os botões aceitar e descartar foram exercitados nos testes, numa cópia da Campina.

Limites: as curvas só na vista de cima (no isométrico o relevo já mostra a forma); o rascunho de patamar parte do
contorno do lote, não da planta das obras (a obra ainda não existe nessa hora); a prévia de uma marca dentro de um
lote não aprovado não mostra nada (a marca é dica até o lote ser aprovado, regra do `plano`).

### O ensaio do labirinto (2026-11-30): o portão do plano

**Pedido do usuário** (área `u0015` rabiscada na mesa): "um labirinto de canyons. O jogador passa por cima ou por baixo.
Por cima tem a visão completa, mas não atravessa os vãos, salvo em lugares específicos. Por baixo, só a desorientação.
Praticamente um platô rachado, as rachaduras viram o labirinto. No centro, uma clareira com uma pequena ruína
esquecida." Entrevista (1 rodada): ~40 acima da campina; fendas variadas (largas de 12 a 25 com vegetação, outras
estreitas); só escalando; 1 entrada.

**Variações** (croquis): (a) o platô rachado, uma mesa só; (b) as mesas partidas, o miolo mais alto. Escolhida a (a)
com os ganchos ruína (lote-rascunho `ia0032`), becos com segredo (3 alfinetes) e cipós para escalar.

**O que foi feito** (`terreno/relevo_labirinto.yaml`, 56 pincéis, gerados por `mesa/relevo/labirinto.py`, agora
`python -m mesa relevo labirinto <id> <marca>`):
- platô de topo 114 com o contorno do rabisco recortado (ondas e baías); 5 cristas na borda, cada uma em 3 a 5
  pedaços de alturas diferentes; 3 trechos desmoronados; 4 manchas altas no topo; 7 grupos de agulhas na frente;
- labirinto perfeito (árvore numa grade torta de 47 células): 10 fendas (`desfiladeiro` com `piso` 73), 2 ravinas
  largas com cogumelos de pedra; uma boca no norte; ~400 blocos de fundo andável da boca à clareira (`conferir`);
  9 becos;
- clareira de ~60 blocos (`nivelar` arrimo), 5 pontes de pedra (`arco`) como as únicas travessias por cima;
- **pincel novo `cipo`**: cortinas de `minecraft:vine` presas às faces (16 pontos achados no chão de verdade, metade
  por fora, metade dentro das fendas como rota de fuga), parte delas até perto do chão;
- pele `rocha_do_labirinto` (arenito e terracota em estratos que ondulam), chão de sombra no fundo das fendas e
  campo na clareira (`vegetacao/chao.yaml`).

**As rodadas** (o que o portão pegou antes do usuário): contorno reto do rabisco → recortado; face em dois degraus
paralelos → de um lance; **vista do norte, muro de topo reto (o erro da gaveta)** → cristas, desmoronados e
agulhas; cristas lendo como caixas (pedido do usuário) → cristas em pedaços; pontes assentadas na campina → as
ferramentas de vista passaram a enxergar a proposta. Lições em
[`MESA_RELEVO_LICOES.md`](MESA_RELEVO_LICOES.md), seção 1c.
