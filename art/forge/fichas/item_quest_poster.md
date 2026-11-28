# Ficha: Cartaz de quest (`quest_poster`, `quest_poster_large`)

> Status: aprovada em 2026-11-28. E1 (arte) aprovada no mesmo dia. E2 (no mundo) escrita e instalada, **sem compilar**; aguarda o teste no jogo.
> E3 em parte feita pelo Q5 (HISTORIA_MODELO.md seção 13): clique direito abre o cartaz ampliado (o 1×1 em cima e o
> texto da quest embaixo, numa folha), Aceitar, `on_accept` na quest, e o cartaz-vaga dos quadros de contratos. Falta
> da E3: os carimbos por jogador no cartaz da parede (hoje o carimbo só aparece na tela do clique).
>
> Já decidido pelo usuário: dois modelos (1×1 para quests tranquilas, 1×2 para as principais, misturados);
> descrição em rabisco cursivo; clique direito abre o texto da quest; o cartaz mostra o que fazer, com retrato do mob
> ou ícone do tipo de tarefa.

## Conceito
- **Uma frase:** um cartaz pregado na parede que diz de longe o que a quest pede.
- **O que é e para que serve:** é onde o jogador descobre quests sem falar com NPC. Clique direito abre o texto e
  permite aceitar.
- **De quem é e de onde vem:** Guilda dos Aventureiros (GDD §5 e §6.4), mas também tavernas, praças, postos de
  guarda e beiras de estrada.
- **Investimento (em palavras):** papel barato, pregado com o que havia à mão. O cuidado está na tinta: título de
  letreiro e retrato. Selo de cera só em documento com responsável (entrega, escolta, Guilda).
- **Referências:** cartaz "Wanted" do Velho Oeste; `notice_board` em `docs/VITRINE_1_BLOCOS.md`; estudo em
  `art/forge/out/cartazes/` (fora do git; imagens 1 a 4 e 8 a 12).

## Como é visto no jogo
- **Onde e de que distância:** na parede ou em poste, de 1 a 8 blocos.
  - a 6–8 blocos: tipo (título e cor) e imagem;
  - a 2–6 blocos: nome, quantidade e recompensa;
  - texto completo: só na tela do clique.
- **Perspectivas que importam:** de frente e de lado, dia, noite com lanterna, parede de tábua, reboco e pedra, item no
  inventário.

## Forma

### Os dois tamanhos
Medidas em **px de cartaz** (1/96 de bloco).

| | `quest_poster` (1×1) | `quest_poster_large` (1×2) |
|---|---|---|
| Para | quest lateral, contrato, rumor | quest principal e de arco |
| Papel | 90 × 93 | 90 × 189 |
| Título (tipo) | sim | sim |
| Imagem | sim, sem moldura | sim, em moldura dupla |
| Quantidade | carimbo no canto de baixo | carimbo no canto da moldura |
| Nome do alvo | não | até 2 linhas de ~11 letras |
| Rabisco cursivo | 1 linha | 5 linhas |
| Recompensa | não (aparece no clique) | sim, em vermelho |

O rabisco é sorteado pelo id da quest: o mesmo cartaz tem sempre a mesma "letra".

### Tipos de cartaz

| Tipo | Título | Papel e marca | Ícone | Escolha automática |
|---|---|---|---|---|
| `procurado` | PROCURADO | rasgado embaixo, 2 pregos, filete duplo | caveira | `matar` com quantidade 1 |
| `exterminio` | EXTERMÍNIO | manchado, tarja vermelha, adaga | garras | `matar` com quantidade > 1 |
| `covil` | COVIL | manchado, tarja marrom, adaga | boca de caverna | só à mão |
| `entrega` | ENTREGA | dobrado, selo | pacote | `entregar` |
| `colheita` | COLHEITA | esverdeado, rasgado | ervas e foice | `coletar` planta |
| `mineracao` | MINERAÇÃO | cinzento, rasgado | picareta e cristal | `coletar` minério |
| `coleta` | COLETA | como a colheita | o do próprio item | `coletar` outro item |
| `exploracao` | EXPLORAÇÃO | irregular | mapa com X | `chegar` |
| `mensagem` | MENSAGEM | liso, dobrado | carta lacrada | `falar` |
| `escolta` | ESCOLTA | liso, selo | viajante e guarda | só à mão (o objetivo não existe no jogo) |
| `rumor` | RUMOR | pardo, irregular | balão com "?" | quest de `tipo: rumor` |
| `guilda` | GUILDA | claro, tarja azul, selo | escudo e espadas | só à mão (emblema provisório) |

`coleta` ainda não foi desenhado nem testado. Como separar planta, minério e outro item: lista no próprio módulo.

### Qual imagem vai no cartaz
1. O que o autor escreveu em `cartaz.imagem` vence tudo.
2. Um único mob no objetivo: **retrato** do mob; com quantidade > 1, carimbo `×N`.
3. **Mais de uma espécie** de mob na quest: **ícone** do tipo, porque um rosto só enganaria.
4. Mob sem retrato aprovado: ícone do tipo.
5. Sem mob: ícone do tipo. Ideia a testar depois: rosto do NPC na entrega e na escolta.

Com vários objetivos, manda o primeiro da lista. Quest com várias espécies mostra a soma no carimbo.

**A confirmar:** em "matar vários mobs iguais" a ficha usa o retrato com `×N`. Se você preferir ícone nesse caso,
muda a regra 2.

### Retratos
- Gerados do modelo do mob, a tinta sépia em 4 tons, sem desenho à mão.
- Padrão: osso `head` e filhos, de frente; sem `head`, o corpo inteiro.
- Ajuste por mob numa linha (ângulo, corpo inteiro, aproximação).
- Estado no estudo: bons no automático wendigo, gárgula de torre, gárgula de beiral e sino-do-céu; escorpião bom de
  cima; **lobo e espírito de cristal fracos** (limite do modelo); **saqueadores genéricos** (pele vanilla).
- Retrato fraco não bloqueia: o mob fica marcado para usar o ícone até o modelo ou a pele melhorar.
- As duas gárgulas saem quase iguais: enquadrar a de beiral de corpo inteiro.

### Demais campos
- **Tipo da forja:** novo. Os cartazes não cabem no `shape`: as camadas finas são de até 96 px por bloco e o conteúdo
  muda por quest. Módulo novo `art/forge/poster/` gera as imagens; o jogo monta.
- **Silhueta:** folha de papel com borda própria por tipo, nunca um quadrado perfeito.
- **Ponto focal:** a imagem. O título é o segundo; a recompensa é o único vermelho no pé.
- **Tamanho e orçamento:** papel em arte de 32 px por bloco; ícone em arte 32×29, desenhado 2×; retrato 64×58.
- **Peça:** só parede (e as variantes de poste fino, como no `ShapeBlock`). Sem colisão; contorno fino do tamanho do
  papel. O 1×2 ocupa **dois blocos** (metade de baixo e de cima, como porta): clique e contorno valem nas duas, e nada
  se põe por cima do papel. Sem luz própria.

## Cor e material
- **Tinta:** sépia da casa do estudo `(43,28,20)`, `(84,55,34)`, `(130,95,60)`, `(178,145,100)`.
- **Papel:** um tom por tipo, com aglomerados, borda queimada, manchas ou dobras.
- **Imagens:** retratos **e ícones** na mesma tinta sépia, sem cor própria (pedido do usuário, 2026-11-28).
- **Cor de tipo:** só no título ou na tarja. Selo, carimbo de quantidade e recompensa seguem em vermelho.
- **Fonte:** letreiro serifado bitmap próprio (6×9, haste de 2 px). O estudo só tem parte das letras; falta o alfabeto
  completo, os algarismos, a pontuação e os acentos do português.
- **Brilho e animação:** nenhum.
- **Evitar:** papel branco, texto miúdo no mundo, ícone que lê como outra coisa (o 1º pacote parecia um baú).

## Regras de jogo

### Dados
O bloco guarda **só o id da quest** (primeiro BlockEntity do mod). O servidor monta o resumo (tipo, imagem, nome,
quantidade, recompensa) e manda ao cliente, que não conhece os JSONs de quest. Cartaz sem quest: papel em branco.
Quest aposentada ou inexistente: papel em branco e aviso no log.

Campo opcional na quest (`historia/`), tudo com padrão automático:

```yaml
cartaz:
  tipo: covil               # tabela acima
  imagem: icone             # icone | retrato:<mob>
  nome: [TOCA DOS, LOBOS]   # até 2 linhas
```

O verificador acusa: tipo desconhecido, retrato que não existe, nome que não cabe. Sem `cartaz.nome`, usa o nome do mob
ou do item; se não couber, o título da quest; se ainda não couber, é erro e pede `cartaz.nome`.

Recompensa no 1×2: `N MOEDAS`; sem moedas, `A COMBINAR`.

### Clique direito
Abre uma tela com **a cara do próprio cartaz**, ampliado: mesmo papel, título e imagem, e no lugar do rabisco o
texto real da quest (descrição, objetivos, recompensas e requisitos), com rolagem. Os botões ficam fora da área que
rola. Sem refino além disso nesta fase (pedido do usuário).

| Estado do jogador | A tela mostra | No cartaz (só para ele) |
|---|---|---|
| disponível | botão **Aceitar** | nada |
| sem requisito | o que falta, sem botão | nada |
| ativa ou pronta | progresso | carimbo ACEITO |
| concluída | texto, sem botão | carimbo CONCLUÍDO |

O servidor revalida o requisito e a distância antes de aceitar.

**Armadilha:** hoje o `ao_aceitar` (ex.: o NPC entrega pão) vai para o **diálogo** gerado, não para a quest. Aceitar
pelo cartaz pularia isso. Solução proposta: o compilador escreve essas ações também na quest, e o aceite do cartaz as
roda.

O carimbo de concluída pede mudança no pacote do diário, que hoje manda só os nomes das concluídas, com limite.

### Colocação
Comando de GM `/oldstories poster set <quest>` olhando para o cartaz. Colocar pela mesa fica para a etapa 4; não foi
verificado se o construtor da mesa leva dados de BlockEntity para o mundo.

## Lang
- pt-br: Cartaz de quest · Cartaz de quest grande · en: Quest poster · Large quest poster
- Os títulos dos tipos entram no lang. O rabisco e as imagens não se traduzem.

## Etapas

| Etapa | Entrega | Parada |
|---|---|---|
| **E1** Arte | `art/forge/poster/`: papéis, fonte completa, ícones (com `coleta`), retratos dos mobs, prévias e QA (nome que não cabe, retrato vazio) | você aprova pelas prévias |
| **E2** No mundo | blocos 1×1 e 1×2, BlockEntity, renderizador, resumo do servidor, comando de GM | você compila e testa leitura e luz |
| **E3** Interação | tela do clique, Aceitar, `ao_aceitar`, carimbos | você testa no jogo |
| **E4** Produção | `cartaz:` no compilador e verificador, retrato na `/forge`, `/quest`, mesa | quest nova ganha cartaz sem trabalho manual |

**Fora desta ficha:** quadro grande da Guilda, contratos repetíveis, texto escrito à mão pelo jogador, objetivo de
escolta.

## Riscos
- O estudo é simulação 2D de frente, sem luz, perspectiva nem filtragem do jogo. A leitura se confirma na E2; se a
  camada fina serrilhar de longe, a saída é letra maior ou menos texto.
- A mistura de pixels (papel a 32, tinta fina a até 96 por bloco) pode destoar das peças da forja.
- Muitos cartazes juntos: o renderizador precisa de distância máxima (proposta: 32 blocos para as camadas finas).

## Teste no jogo
1. Pôr os dois tamanhos em tábua, reboco, pedra e poste; quebrar no criativo (o 1×2 sai inteiro).
2. `/oldstories poster set` com uma quest de cada objetivo; papel em branco sem quest.
3. Ler a 2, 4, 6 e 8 blocos, de lado, de dia e à noite; conferir acentos.
4. Clique direito nos quatro estados; aceitar abaixo do nível não pode funcionar.
5. Dois jogadores: cada um vê o próprio carimbo.
6. Sair e voltar ao mundo: o cartaz mantém a quest; `/reload` com a quest alterada atualiza o cartaz.
