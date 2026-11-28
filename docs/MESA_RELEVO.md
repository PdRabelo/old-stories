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
