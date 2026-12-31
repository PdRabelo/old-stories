# Refino, sorte nos itens e armaduras (proposta, 2026-12-31)

> **Nada daqui está no jogo.** É a proposta para aprovar antes do código. Os números do refino saem de `python -m forge.lab.balanco.refino`
> (da pasta `art/`): mude a tabela `PASSOS` do arquivo e rode de novo. As perguntas estão na seção 7.

## 1. Refino, do +1 ao +10

| Para chegar a | Chance | Se falhar | Minério | Moedas | O item cresce |
|---|---|---|---|---|---|
| +1, +2, +3, +4 | 100, 95, 90, 85% | nada | 1 | 5, 8, 12, 16 | 3% cada |
| +5, +6, +7 | 75, 65, 55% | desce um nível | 2 | 30, 40, 55 | 4% cada |
| +8, +9, +10 | 45, 35, 25% | **quebra** | 4 | 90, 130, 180 | 5, 5, 6% |

- **O que cresce:** só o número principal da peça (ataque, Poder Mágico, bloqueio, defesa e resistência), **+40% no +10**. Velocidade, alcance e
  bônus sorteados não crescem, para não multiplicar uma coisa pela outra.
- **As moedas** são as de um item do primeiro grupo (seção 2). No segundo grupo, custam 4 vezes mais.

**Quanto custa em média**, somando as falhas:

| Até | Sem proteção | Com o item raro do +8 em diante |
|---|---|---|
| +4 | 4 minérios, 46 moedas | |
| +7 | 20 minérios, 349 moedas | |
| +8 | 52 minérios, 976 moedas, **1,2 arma perdida** | 29 minérios, 549 moedas, 2 raros |
| +9 | 161 minérios, 3.159 moedas, 5 armas | 40 minérios, 920 moedas, 5 raros |
| +10 | 662 minérios, 13.356 moedas, **24 armas** | 56 minérios, 1.640 moedas, 9 raros |

O +7 é a meta de quem joga normalmente. O +10 só existe, na prática, com o item raro. Hoje uma quest de nível 3 a 9 paga de 18 a 90 moedas.

**Quanto vale no golpe** (o dano do personagem inteiro, com dois terços dos pontos no atributo principal):

| | +4 | +7 | +10 |
|---|---|---|---|
| Aço, nível 12 | 4% | 8% | 13% |
| Cajado Chamuscado, nível 12 | 5% | 11% | 18% |
| Em níveis de personagem | cerca de 1 | cerca de 2 | 3 a 4 |

O Mago ganha mais porque o cajado pesa mais no dano dele. É conta, não luta: ao implementar, o laboratório mede com os mobs e o Campeão, e o
contrato de vitória (BALANCO_COMBATE, seção 5) decide o ajuste.

## 2. Os minérios

| Itens | Minério | Onde |
|---|---|---|
| Tier 1, 2 e 3 (e as armas do vau) | **Corisco** (novo) | drusas em topo de morro, árvore partida e pedra exposta: onde cai raio |
| Tier 4 e 5 | **Drusa do Véu** (já existe) | os veios que já estão no mundo |

- **Por que não usar o Véu no básico:** em 2026-12-05 decidimos guardar o Véu para um tier alto, quando o jogador já sabe o que ele significa.
- **Corisco** é crendice de verdade: a pedra que o povo diz que desce com o raio e guarda em casa contra tempestade. É simples, é da roça e parece
  mágico sem explicar nada. Drusa pequena e escura, com um risco claro por dentro que acende quando chove.
- Coleta de mineração nível 1, para o começo do jogo já ter refino. Também cai pouco de mob de pedra (gárgulas).

## 3. O item raro que poupa a arma
**Recomendo a Flor que Não Murcha.** No GDD (3.5), a "flor que nunca murcha" é um vestígio dos Imutáveis, que o jogador lê como "magia antiga", e os
milagres deles devolvem as coisas a como eram. Posta no fogo com a arma, a flor vira cinza e a arma fica como estava. A regra do jogo conta a história
antes de o jogador saber que ela existe.

- Vale do +8 em diante. Na falha, a arma **não quebra e não desce**. É consumida acertando ou errando.
- Vem de chefe, de baú escondido e de um ponto raro no mundo. Nunca da loja.
- Outras ideias: *Lágrima de Vela* (cera de santuário da Igreja da Chama) ou *Prego de Caixão* (superstição de ferreiro, mais sombria).

## 4. Onde se refina

**Na cidade, com o ferreiro NPC.** Nova opção na conversa, com a tela na folha do caderno, como a loja:
- à esquerda, a peça em 3D; no meio, "+4 → +5" e os números de antes e depois;
- à direita, o minério, as moedas e a casa da flor;
- embaixo, a chance e **o que acontece se falhar**, por extenso; do +8 em diante sem a flor, pede para segurar o botão.

**Jogador ferreiro: a skill de ofício Têmpera de Corisco.** É feita na bigorna da oficina, sem pagar moedas. A peça esquenta, o corisco faísca em três
pontos e cada batida certa soma chance:

| Nível de ferraria | Refina até | Soma à chance (nível + três batidas perfeitas) |
|---|---|---|
| 5 | +4 | até 4 pontos |
| 15 | +7 | até 7 pontos |
| 30 | +10 | até 10 pontos |

Com os 10 pontos, o +10 sai por 43 minérios e 7 flores, contra 56 e 9 no NPC. Vale procurar um bom ferreiro, mas ninguém depende dele. Para refinar
arma de outro jogador, o dono põe a peça na bigorna e ela volta sempre para ele.

## 5. A arma quebrada
- Vira a **versão quebrada do mesmo item**: ícone rachado e escurecido por programa (vale para todas, sem arte nova), não equipa e não tem 3D na mão.
- Guarda os bônus sorteados e a marca do ferreiro.
- **Recomendo que tenha conserto:** a quebrada mais uma igual, inteira, devolvem a peça em **+0, com os bônus dela**. Assim, perder uma arma com
  sorteio ótimo dói, mas abre um motivo para voltar a caçar.

## 6. Sorte nos itens e armaduras

### 6.1 O sorteio
Vale para arma e armadura que cai, está em baú ou sai da forja. Item de quest e de loja vem comum.

| Qualidade | No drop | Número principal | Bônus |
|---|---|---|---|
| Comum | 60% | x1 | 0 |
| Bem feita | 28% | x1,08 | 1 |
| Excelente | 10% | x1,16 | 2 |
| Obra-prima | 2% | x1,25 | 3 |

Os multiplicadores são os que a ferraria já usa. No forjado, a técnica decide a qualidade e a sorte só decide os bônus.

| Bônus (cada um uma vez por peça) | Arma física | Cajado | Armadura |
|---|---|---|---|
| Atributo da linha da peça | +1 a +3 | +1 a +3 | +1 a +2 |
| Chance de crítico | +1 a +3% | | |
| Velocidade de ataque | +2 a +5% | | |
| Precisão | +2 a +5 | | |
| Velocidade de conjuração | | +2 a +6% | |
| Mana / regeneração de mana | | +5 a +20 / +0,2 a +0,5 | +5 a +15 |
| Vida | | | +5 a +20 |
| Stamina | | | +3 a +10 |

Um nível dá 3 pontos de atributo, então um bônus no máximo vale perto de um nível. A ficha mostra a faixa do sorteio ("+2 FOR, de 1 a 3"), para o
jogador saber se vale continuar caçando.

### 6.2 Armaduras: três linhas, sem "leve" e "pesada" no papel
**Recomendo não criar as categorias nem travar por classe.** O requisito de atributo já separa, e a peça diz o resto nos próprios números. Dá para
misturar peças; quem mistura paga dois requisitos.

| Linha | Pede | Conjunto simples | Conjunto de aço | O que dá e o que tira |
|---|---|---|---|---|
| Ferro e placa | FOR | 14 defesa, 4 resistência | 20 e 6 | cada peça encarece a esquiva em 3% |
| Couro | AGI ou DES | 8 defesa, 6 resistência | 12 e 9 | recuperação de stamina |
| Pano | INT | 4 defesa, 12 resistência | 6 e 18 | mana |

O peito leva 40% do conjunto, as pernas 30%, cabeça e pés 15% cada. Para quem tem 10 de defesa, o conjunto simples de ferro corta 11% do dano físico;
o de couro, 7%; o de pano, 4%.

**Atenção:** todos os mobs foram medidos com o jogador **sem armadura**. Quando elas entrarem, o dano dos mobs sobe junto, no mesmo lote do laboratório.

### 6.3 O visual no Ato 1 (régua: as armas do vau)
| Linha | Primeiro conjunto | Segundo conjunto |
|---|---|---|
| FOR | **Ferragens de Barqueiro:** gibão grosso com aro de barril no peito, panela batida de elmo | **Placas de Vigia:** aço fosco, remendo de outra cor num ombro |
| AGI/DES | **Couro de Batedor:** colete amarrado, bandana, botas de cano mole | **Couro de Caçador:** pele de lobo no ombro, capuz curto |
| INT | **Roupa de Aprendiz:** túnica de lã com a manga chamuscada, capuz | **Manto de Estrada:** pano encerado, bolsos cheios de papel, cachecol |

A forja ainda não faz armadura. O primeiro passo é uma peça piloto (o Couro de Batedor) para provar o caminho no corpo do jogador, com as animações.

## 7. O que preciso que você decida
1. **Corisco** para os tiers 1 a 3 e Véu para 4 e 5?
2. **Flor que Não Murcha** como o item raro?
3. Arma quebrada **tem conserto** com outra igual, ou é perda definitiva?
4. Armadura **só por atributo**, sem trava de classe?
5. As chances e os custos da seção 1 parecem certos para começar a testar?

## 8. Ordem do trabalho (depois de aprovado)
| Etapa | O quê |
|---|---|
| R1 | Refino no jogo: `refine/*.json`, conta nos números, peça quebrada, ferreiro NPC e a tela; medida no laboratório |
| R2 | Corisco (drusa, item, pontos no mundo) e a flor |
| R3 | Sorteio de qualidade e bônus no drop, no baú e na forja; ficha do item |
| R4 | A Têmpera de Corisco do jogador ferreiro |
| R5 | Peça piloto de armadura; depois as três linhas, com o dano dos mobs revisto |
