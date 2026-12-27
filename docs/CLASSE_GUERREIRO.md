# Classe: Guerreiro (Aprendiz → Guerreiro → Paladino / Cavaleiro das Trevas / Berserker)

> Status: spec escrita em 2026-12-20, a partir da conversa com o usuário. Primeira classe física. Classe, árvore e passivas do tronco feitas em 2026-12-22 (seção 12).
> Base comum (golpe, armas, escudo, stamina, efeitos de arma, maestria): `COMBATE_CORPO_A_CORPO.md`.
> Sistema de árvore, ranks, marcos, pontos, HUD e calculadora: `CLASSES_MAGO.md` (§2, §5, §8, §9, §10). Esta spec
> usa o mesmo sistema e só diz o que é do Guerreiro. **Todos os números são chute** até a calculadora e o laboratório.

> **Revisão de 2026-12-22:** o usuário repassou a lista de skills e aprovou como está. Sem quest de classe por enquanto.
> As maestrias ficam. Os números e os marcos (R3, R5) continuam chute até o laboratório (G5).

## 0. Em uma frase

O Guerreiro é a linha de frente sem recurso próprio: luta com a stamina, escolhe a arma pelas maestrias e, pelos três
ramos da árvore, prova um pouco do Paladino, do Cavaleiro das Trevas ou do Berserker antes de virar um deles.

## 1. Decisões do usuário (2026-12-20, não rediscutir)

- **G1. Sem Fúria no Guerreiro.** A Fúria é do Berserker; o Paladino e o Cavaleiro das Trevas não têm por que ter
  Fúria. O recurso do Guerreiro é a **stamina** (esquiva, escudo, um pouco nas skills, mais nas fortes) mais a
  recarga de cada skill.
- **G2. Sem posturas e sem barra de equilíbrio.** Pouca regra, cada uma numa frase.
- **G3. Árvore com pré-requisitos.** Um tronco comum e três ramos; a skill-chave (★) de cada ramo é pré-requisito do
  segundo job.
- **G4. A skill da classe base é uma prévia da evolução, nunca o auge.** O modelo é o ramo do Ímpeto: marcante, mas
  não épico. As skills épicas do Paladino (seção 10) ficam para o Paladino.
- **G5. A cor e o tema da evolução só aparecem na evolução.** O Guerreiro é aço, poeira, faísca e sangue vermelho; no
  máximo a skill-chave tem uma pitada da cor que vem depois. **Exceção, decidida pelo usuário em 2026-12-22: o ramo do
  Sacrifício inteiro já é preto e roxo-escuro**, mas só uma palinha do tema, na medida do Escudo e do Ímpeto: a arma e
  o corpo ficam sempre visíveis. A primeira versão (vermelha, discreta) e a segunda (sombra cobrindo a arma, garras,
  manto, vulto) foram reprovadas; a segunda está guardada para o Cavaleiro das Trevas em
  `art/forge/out/melee/_guardado_cavaleiro_trevas/`.
- **G6. Passivas importam** (todo MMO tem): maestrias de arma (espada, espadão, machado, maça, lança, escudo) e
  passivas de ramo. **Sem maestria de adaga e de katar** para o Guerreiro: ele usa, só não tem bônus.
- **G7. Algumas skills mudam de forma com a arma** (a Investida com escudo empurra; com adagas, passa por dentro).
  Só onde a diferença aparece na hora: Investida e Golpe Esmagador (este muda efeito e forma, decidido
  2026-12-20).
- **G8. A skill-chave do Paladino funciona sozinho.** Nada que só faça sentido com outro jogador. O projeto pensa no
  multiplayer, mas talvez só o usuário jogue.
- **Escolhas de skill feitas na conversa:** Avanço de Muralha no lugar do Escudo Fincado (inútil); Revide aprovado;
  Arremesso e Arrastão aprovados; Redemoinho saiu (genérico). O ramo do Sangue ficou mais leve e virou Sacrifício.
- **G9. O Revide mantém as 3 cargas** (decidido 2026-12-20). É exceção consciente à regra do `CLASSES_MAGO.md` §1
  (sem contadores na 1ª classe): as cargas aparecem como marcas no escudo. Os acúmulos dos efeitos de arma
  (sangramento do machado, rachar da katar) são do combate comum, não da classe, e também ficam.
- **G10. Arremesso e Arrastão ficam os dois** no Ímpeto (decidido 2026-12-20); o Salto Esmagador pede um ou outro.

## 2. Identidade

| | |
|---|---|
| Fantasia | linha de frente: aguenta, segura o mob e bate |
| Recurso | stamina + recarga |
| Armas da classe (maestrias) | espada, espadão, machado, maça, lança, escudo |
| Armadura | placas (GDD §11) |
| Atributos | FOR (dano), VIT (vida, defesa, menos controle), AGI (stamina, velocidade) |
| Paleta | aço, poeira, faísca, sangue vermelho |

## 3. A árvore

### 3.1 O sistema (o mesmo do Mago, `CLASSES_MAGO.md` §2 e §5)
- **Aprendiz** (1 a ~5) → **quest de classe** → **Guerreiro** (~5 a 20) → **evolução no 20**.
- **Pontos:** 3 na troca + 3 por nível do 6 ao 20 = **48**.
- **Todo nó vai do rank 1 ao 5.** Cada rank melhora algo; os **marcos** (R3, R5) mudam o comportamento.
- **Pré-requisito:** "Investida 3" = ter a Investida no rank 3 ou mais. "A ou B" vale qualquer uma.
- **Evolução:** nível 20 + a skill-chave do ramo + a quest de introdução do GDD §10.3 (o juramento, a armadura que
  fala, a prova dos clãs do norte). Com duas chaves, o jogador escolhe. A regra do Ragnarok (gastar todos os pontos
  antes de evoluir) segue o que for decidido no Mago.
- **Custo da árvore:** 23 nós × 5 = 115 pontos; tirando as 4 maestrias de arma que um personagem não usa, ~95 contra
  48 ganhos. Dá para fechar o tronco e um ramo, ou chegar a duas chaves sem fechar nada. Nunca os três.
- **Caminho mínimo até cada chave: 13 pontos** nos três ramos.

```
TRONCO (qualquer arma)
  Investida ─────────────┬─────────────────────────────────────┐
  Golpe Esmagador ───────┼──────────────────┐                   │
  Brado ──────┐          │                  │                   │
  Maestrias: Espada · Espadão · Machado · Maça · Lança           │
  Fôlego ── Segundo Fôlego (Fôlego 2)       │                   │
              │                             │                   │
ESCUDO → Paladino       SACRIFÍCIO → Cav. das Trevas   ÍMPETO → Berserker
  Maestria de Escudo      Robustez                        Sangue Quente
  Golpe de Escudo         Golpe de Sangue                 Arremesso · Arrastão
   (Brado 1 +              (Golpe Esmagador 1)             (Investida 1, cada)
    M. de Escudo 1)       Lâmina Faminta                  Salto Esmagador
  Avanço de Muralha        (Golpe de Sangue 3)             (Arremesso 3 ou Arrastão 3)
   (Golpe de Escudo 3)    ★ Último Suspiro                ★ Inabalável
  ★ Revide                 (Lâmina Faminta 3 +             (Salto Esmagador 3 +
   (Avanço 3 +              Robustez 5)                     Sangue Quente 5)
    M. de Escudo 5)
```

### 3.2 Abertura e arremate (2026-12-25)
Vale para a árvore inteira, e é a única regra de combo do Guerreiro:

- **Abrem** (deixam o alvo **Desequilibrado** por 3 s): Investida, Golpe de Escudo, Arrastão, Arremesso, Avanço de
  Muralha. O **golpe pesado de qualquer arma** (segurar o ataque) também abre, por 2,5 s.
- **Arrematam** (doem 50% mais em quem está Desequilibrado, atordoado ou no ar, e gastam a abertura): Golpe Esmagador,
  Golpe de Sangue, Salto Esmagador.
- Qualquer abertura serve para qualquer arremate, e vale em chefe: o estado não prende ninguém.
- Uma skill corta o fim da anterior (3 ticks depois do impacto), então as duas emendam. O golpe básico não corta.
- Nenhuma skill vem de graça: com os 3 pontos da troca de classe dá para pegar uma que abre, uma que arremata e mais uma.

Não é a barra de equilíbrio que o G2 recusou: não há o que encher, só um estado que uma skill deixa e outra aproveita.
O porquê e as medidas: [BALANCO_COMBATE.md](BALANCO_COMBATE.md), seção 8.

### 3.3 Como ler as fichas
- **Potência:** % de um golpe cheio da arma na mão (`COMBATE_CORPO_A_CORPO.md` §4.4), com a maestria por cima. É o
  equivalente físico do `power` do Mago (% do Poder Mágico): balancear é mexer num número.
- **Custo** em stamina; **recarga** em segundos; 20 ticks = 1 s. A recarga global é de 4 ticks (era 12), e uma skill
  apertada até 8 ticks cedo demais fica guardada e sai na hora.
- No JSON, cada tabela vira o bloco `ranks.values` e os marcos viram `ranks.milestones` (`CLASSES_MAGO.md` §5).

## 4. Tronco

> **Números de hoje (2026-12-25):** depois do balanço no laboratório, valem os JSON instalados e a camada
> `art/forge/lab/balanco/numeros.json`, que diz o porquê de cada um ([BALANCO_COMBATE.md](BALANCO_COMBATE.md), seção 7).
> As tabelas daqui são a proposta original.

### Investida (ativa, qualquer arma)
Corre até o ponto mirado e bate na chegada. Para no primeiro mob que encostar.
*Visual:* rastro de poeira no chão, estouro de impacto na chegada. *Som:* passos pesados acelerando, pancada.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Distância (blocos) | 5 | 5,5 | 6 | 6,5 | 7 |
| Potência na chegada | 150% | 170% | 190% | 210% | 230% |
| Stamina | 20 | 20 | 22 | 22 | 24 |
| Recarga (s) | 8 | 7,5 | 7 | 6,5 | 6 |

- **R3:** a chegada derruba mob `small` (10 ticks).
- **R5:** 2 cargas (a recarga enche uma por vez).

**Formas pela arma (G7):**
- **Com escudo:** potência ×0,8; empurra 2 blocos e atordoa 10 ticks (mob até `medium`).
- **Com espadão:** acerta todos no caminho (largura 1,5) com a potência cheia.
- **Com adagas duplas:** atravessa o alvo e para 2 blocos atrás dele, sem colidir; a chegada conta como "pelas
  costas".
- **Qualquer outra:** golpe na chegada.

### Golpe Esmagador (ativa, qualquer arma)
> Instalado com números novos (2026-12-22): valem os da ficha `art/forge/fichas/skill_crushing_blow.md`.
Um golpe forte com preparo visível que **aplica o efeito da arma com certeza**. O movimento e a área mudam com a
arma (abaixo).
*Visual comum:* a arma brilha no alto no preparo, pausa no impacto maior. *Som:* grunhido, estrondo.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Preparo (ticks) | 10 | 10 | 9 | 9 | 8 |
| Potência | 250% | 280% | 310% | 340% | 370% |
| Stamina | 25 | 25 | 27 | 27 | 30 |
| Recarga (s) | 10 | 9,5 | 9 | 8,5 | 8 |

- **R3:** a área de cada forma fica 30% maior.
- **R5:** o efeito da arma vale em dobro (duração ou acúmulos).

**Formas pela arma (G7; efeito e forma, decidido 2026-12-20):**

| Arma | Forma | Área | Potência | Efeito |
|---|---|---|---|---|
| **Espada** | passo à frente e corte vertical que abre uma fenda curta no chão | linha 1 × 4 | ×1,0 | sangramento garantido |
| **Espadão** | golpe de cima que racha o chão em linha; a rachadura corre à frente | linha 2 × 6 | ×1,0 | derruba e empurra 3 blocos |
| **Machado** | crava no alvo e arranca: dois impactos seguidos no mesmo alvo | arco 45°, 3, 1 alvo | 2 × 0,65 | 1 acúmulo de sangramento por impacto |
| **Maça / martelo** | pulo curto e martelada no chão em volta de si | círculo raio 3 no jogador | ×0,85 | atordoa 20 ticks |
| **Lança** | avança 2 blocos numa estocada que atravessa a fila | linha 1 × 6, até 5 alvos | ×1,0 | perfura 60% da defesa |
| **Outras** (adaga, adagas duplas, katar) | o golpe pesado da arma, mais forte | a do golpe pesado | ×1,0 | o efeito da arma, garantido |

*Visual por forma:* fenda fina com faíscas (espada); rachadura correndo com poeira e torrões (espadão, block
displays); lasca de sangue nos dois impactos (machado); anel de poeira e rachadura em estrela no chão (maça); rastro
reto de vento e o alvo da frente erguido um palmo (lança). Rachaduras são decalque; o mundo não quebra.

### Brado (ativa)
Um grito que puxa a atenção dos mobs em volta e reduz o dano que você toma por alguns segundos. Sozinho, traz o
bando para o lugar que você escolheu; em grupo, tira o mob de cima do mago.
*Visual:* duas batidas da arma, onda de poeira cor de sangue pelo chão, marca sobre cada provocado. *Som:* batidas do
material, estouro de ar grave; sem voz humana, quem responde são os mobs. (Números revistos na ficha, 2026-12-22.)

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Raio (blocos) | 10 | 11 | 12 | 13 | 14 |
| Provocação (s) | 3 | 3,5 | 4 | 4,5 | 5 |
| Dano recebido por 6 s | −10% | −12,5% | −15% | −17,5% | −20% |
| Stamina | 15 | 15 | 15 | 15 | 15 |
| Recarga (s) | 20 | 19 | 18 | 17 | 16 |

- **Bando:** −2% de dano a mais por mob provocado além do primeiro, até 5.
- **R3:** os provocados ficam 15% mais lentos por 2 s.
- **R5:** os aliados no raio também recebem a redução de dano.

Chefe provocado fica a metade do tempo.

### Maestrias (passivas): Espada, Espadão, Machado, Maça, Lança
Cada uma vale só com a sua família (`COMBATE_CORPO_A_CORPO.md` §9). Sem penalidade em arma sem maestria.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Dano com a família | +4% | +8% | +12% | +16% | +20% |
| Velocidade de ataque | +2% | +4% | +6% | +8% | +10% |

**R5, o efeito da arma fica mais forte:**
- **Espada:** +15 na chance de sangramento.
- **Espadão:** derrubar empurra 50% mais longe.
- **Machado:** sangramento acumula até 5.
- **Maça:** atordoar dura 5 ticks a mais.
- **Lança:** perfura 45% em vez de 30%.

### Fôlego (passiva)
| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Stamina máxima | +8 | +16 | +24 | +32 | +40 |
| Regeneração | +5% | +10% | +15% | +20% | +25% |

- **R5:** a esquiva custa 5 a menos.

### Segundo Fôlego (passiva; ← Fôlego 2)
Matar um inimigo devolve stamina. Recompensa quem fica na briga.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Stamina por morte | 6 | 9 | 12 | 15 | 18 |

- **R5:** matar com uma skill devolve o dobro.

## 5. Ramo do Escudo → Paladino

*A parede que aguenta e devolve. Ainda sem luz: o clarão do Revide é a única pitada da Chama.*

### Maestria de Escudo (passiva)
| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Custo de stamina do bloqueio | −6% | −12% | −18% | −24% | −30% |
| Dano que o escudo segura (sobre os 75% do escudo) | +3 | +6 | +9 | +12 | +15 |

- **R3:** a guarda quebrada dura a metade (10 ticks).
- **R5:** o bloqueio cobre 150° em vez de 120°.

### Golpe de Escudo (ativa, exige escudo; ← Brado 1 e Maestria de Escudo 1)
Pancada curta com o escudo que empurra e **interrompe o mob que estiver conjurando**. É a resposta do Guerreiro aos
mobs de cura e de magia (GDD §8, mobs com papéis).
*Visual:* faíscas, o mob dá um passo para trás. *Som:* "clang" metálico.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Potência | 80% | 100% | 120% | 140% | 160% |
| Atordoa (ticks) | 6 | 8 | 10 | 12 | 15 |
| Stamina | 10 | 10 | 10 | 10 | 10 |
| Recarga (s) | 6 | 5,5 | 5 | 4,5 | 4 |

Forma: arco 90°, alcance 2,5, empurra 1,5 bloco. Interromper funciona sempre, até em chefe (a conjuração dele
recomeça).
- **R3:** o mob interrompido não consegue conjurar de novo por 2 s.
- **R5:** o arco vira 180°.

### Avanço de Muralha (ativa, exige escudo; ← Golpe de Escudo 3)
Você ergue o escudo e avança devagar, como um aríete, levando junto os mobs da frente. **Quem for prensado contra uma
parede ou um bloco fica atordoado.** Durante o avanço, o bloqueio frontal está ativo e não gasta stamina.
*Visual:* escudo raspando, poeira à frente, mobs arrastados; na prensa, tremor leve e rachaduras na parede (decalque;
o mundo não quebra). *Som:* raspar de metal, um "tum" surdo na prensa.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Distância em 1 s (blocos) | 3 | 3,5 | 4 | 4,5 | 5 |
| Potência sem prensa | 60% | 60% | 60% | 60% | 60% |
| Potência na prensa | 150% | 175% | 200% | 225% | 250% |
| Atordoa na prensa (ticks) | 20 | 25 | 30 | 35 | 40 |
| Stamina | 30 | 30 | 30 | 32 | 32 |
| Recarga (s) | 14 | 13 | 12 | 11 | 10 |

Arrasta mobs até `medium`; um mob `large` ou chefe para o avanço ao encostar e leva só a potência sem prensa.
- **R3:** arrasta também mob `large` (chefe não).
- **R5:** no fim do avanço sai um Golpe de Escudo de graça (sem gastar a recarga dele).

### ★ Revide (passiva-chave; ← Avanço de Muralha 3 e Maestria de Escudo 5)
> A contagem é só no escudo, sem nada na tela (decidido 2026-12-24): as brasas ficam no alto da primeira tábua, para aparecerem em
> primeira pessoa também com ele abaixado. Escudo novo: conferir os `shield_points` nas duas posições.

Cada golpe bloqueado carrega o escudo (até 3 cargas, que duram 10 s). O próximo Golpe de Escudo gasta as cargas e
sai mais forte. **Com 3 cargas, sai com um clarão quente e fraco**, o primeiro sinal da Chama: acerta todos num cone
curto à frente.
*Visual:* uma marca no escudo por carga, acendendo em brasa clara; o clarão é curto e amarelado, sem dourado nem
coluna de luz. *Som:* o "clang" ganha um zumbido grave por carga.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Potência extra por carga | +20% | +25% | +30% | +35% | +40% |
| Clarão (3 cargas): cone 60°, alcance 3 | 50% | 60% | 75% | 85% | 100% |

- **R3:** as cargas duram 20 s.
- **R5:** o clarão atordoa 10 ticks.

## 6. Ramo do Sacrifício → Cavaleiro das Trevas

*Força comprada com a própria vida, e o que atende é escuro: um toque de preto com borda roxo-escura (G5, exceção de
2026-12-22), nunca cobrindo a arma. O visual das três ativas é o da ficha `art/forge/fichas/guerreiro_lote.md`; os números daqui não mudam.*

### Robustez (passiva)
| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Vida máxima | +4% | +8% | +12% | +16% | +20% |

- **R5:** a vida regenera em combate também (um décimo da regeneração de fora de combate; era metade, e o Sacrifício
  vencia o Campeão até no nível de habilidade novato).

### Golpe de Sangue (ativa, qualquer arma; ← Golpe Esmagador 1)
Paga vida em vez de stamina e dá um golpe muito forte. Não sai se a vida atual for menor que o custo.
*Visual:* respingo vermelho ao pagar, rastro da arma avermelhado. *Som:* grunhido de dor, golpe pesado.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Custo (% da vida máxima) | 4% | 4% | 4% | 4% | 4% |
| Potência | 300% | 340% | 380% | 420% | 460% |
| Recarga (s) | 8 | 8 | 7,5 | 7,5 | 7 |

Forma: a do golpe pesado da arma na mão.
- **R3:** se o golpe matar o alvo, a vida paga volta.
- **R5:** a área do golpe fica 50% maior.

### Lâmina Faminta (ativa; ← Golpe de Sangue 3)
Por alguns segundos, seus golpes curam uma parte do dano causado.
*Visual:* faíscas vermelhas pequenas saindo do alvo a cada golpe. *Som:* batida de coração leve.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Duração (s) | 6 | 6 | 7 | 7 | 8 |
| Cura (% do dano causado) | 12% | 14% | 16% | 19% | 22% |
| Stamina | 20 | 20 | 20 | 20 | 20 |
| Recarga (s) | 25 | 24 | 23 | 22 | 20 |

- **R3:** o dano do sangramento também cura.
- **R5:** matar um inimigo renova a duração.

### ★ Último Suspiro (ativa-chave; ← Lâmina Faminta 3 e Robustez 5)
Por alguns segundos, a vida não cai abaixo de 1. Quando acaba, você perde uma parte da vida que recuperou nesse
tempo. É o embrião do "vira espectro e renasce" do Cavaleiro das Trevas.
*Visual:* a tela desbota, o personagem ganha uma borda escura bem fraca (a pitada). *Som:* coração batendo alto.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Duração (s) | 4 | 4,5 | 5 | 5,5 | 6 |
| Perde, no fim, da vida curada no tempo | 50% | 45% | 40% | 35% | 30% |
| Recarga (s) | 120 | 112 | 105 | 97 | 90 |

Custo: 0 de stamina (o preço é o fim).
- **R3:** durante, +15% de dano.
- **R5:** se você matar alguém durante, não paga nada no fim.

## 7. Ramo do Ímpeto → Berserker

*Avançar e não parar. Brutalidade de prévia: o modelo do G4.*

### Sangue Quente (passiva)
| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Dano com vida abaixo de 50% | +3% | +6% | +9% | +12% | +15% |
| Dano com vida abaixo de 25% | +6% | +12% | +18% | +24% | +30% |

- **R5:** abaixo de 25% de vida, +10% de velocidade de ataque.

### Arremesso (ativa; ← Investida 1)
Agarra o mob à frente e o atira na direção da mira; quem for atingido cai junto. Contra mob grande ou chefe vira uma
ombrada.
*Visual:* o mob voa com rastro de poeira, impacto onde cai. *Som:* grunhido de esforço, baque.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Distância do arremesso (blocos) | 6 | 6,5 | 7 | 7,5 | 8 |
| Potência no arremessado | 120% | 140% | 160% | 180% | 200% |
| Potência em quem ele atinge | 80% | 100% | 120% | 140% | 160% |
| Ombrada (`large`/chefe) | 100% | 120% | 140% | 160% | 180% |
| Stamina | 25 | 25 | 27 | 27 | 30 |
| Recarga (s) | 12 | 11 | 10,5 | 10 | 9 |

Alcance do agarrão: 2,5. Arremessa até `medium`; quem é atingido cai por 10 ticks. A ombrada empurra 1 bloco.
- **R3:** o mob atirado contra uma parede fica atordoado 20 ticks.
- **R5:** arremessa também mob `large`.

### Arrastão (ativa; ← Investida 1)
Crava a arma no chão e avança arrastando, abrindo um sulco; no fim, um golpe para cima joga o alvo da frente no ar.
*Visual:* sulco de faíscas e terra (decalque), torrões soltando (block displays), o alvo subindo. *Som:* metal
raspando pedra, golpe seco.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Distância em 15 ticks (blocos) | 5 | 5 | 5,5 | 5,5 | 6 |
| Potência no sulco (largura 1,5) | 60% | 70% | 80% | 90% | 100% |
| Potência do golpe final | 150% | 175% | 200% | 225% | 250% |
| Stamina | 25 | 25 | 27 | 27 | 30 |
| Recarga (s) | 12 | 11 | 10,5 | 10 | 9 |

O golpe final lança 1,5 bloco para cima (mob até `medium`).
- **R3:** o sulco fica 3 s no chão e deixa lento quem pisar nele.
- **R5:** o golpe final lança todos num cone à frente, não só um.

### Salto Esmagador (ativa; ← Arremesso 3 ou Arrastão 3)
Pula alto e cai num ponto marcado; todos em volta são atirados para fora. Um pulo curto e seco: reduzido em
2026-12-22 a pedido do usuário; não chama mais atenção que o Arrastão.
*Visual:* círculo discreto no chão antes do salto, a sombra crescendo, rachadura curta debaixo do golpe, poucos torrões,
poeira baixa, tremor leve. *Som:* arranque, sopro curto de vento, baque seco na queda.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Alcance do salto (blocos) | 4 | 4,25 | 4,5 | 4,75 | 5 |
| Raio do impacto | 2,5 | 2,6 | 2,75 | 2,9 | 3 |
| Potência | 200% | 240% | 280% | 320% | 360% |
| Stamina | 35 | 35 | 37 | 37 | 40 |
| Recarga (s) | 18 | 17 | 16 | 15 | 14 |

Altura de 2 blocos. Agacha 3 ticks, 12 no ar, impacto no 16, livre no 29; sem invulnerabilidade (a única janela de invulnerabilidade é a da esquiva). Derruba e empurra
1,5 bloco para fora (mob até `medium`).
- **R3:** derruba também mob `large`.
- **R5:** um segundo salto em até 3 s, sem gastar a recarga (paga a stamina de novo).

### ★ Inabalável (ativa-chave; ← Salto Esmagador 3 e Sangue Quente 5)
Por alguns segundos, nada te atordoa, empurra, derruba ou deixa lento. A prévia do "imparável" do Berserker.
*Visual:* olhos em brasa e vapor saindo do corpo (a pitada da cor do Berserker). *Som:* respiração pesada, rosnado.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Duração (s) | 5 | 5,5 | 6 | 6,5 | 7 |
| Stamina | 20 | 20 | 20 | 20 | 20 |
| Recarga (s) | 60 | 56 | 52 | 48 | 45 |

Não reduz dano. Ao ativar, cancela os controles que já estiverem em você.
- **R3:** durante, +10% de velocidade de ataque.
- **R5:** ao ativar, um rugido empurra os mobs a até 3 blocos.

## 8. Builds de exemplo no nível 20 (48 pontos)

| Build | Pontos |
|---|---|
| **Espada e escudo → Paladino** | Brado 5, Maestria de Escudo 5, Golpe de Escudo 5, Avanço de Muralha 5, Revide 5 (25) · Maestria de Espada 5 · Investida 5 · Golpe Esmagador 3 · Fôlego 5 · Segundo Fôlego 5 |
| **Espadão sacrificado → Cavaleiro das Trevas** | Golpe Esmagador 5, Golpe de Sangue 5, Lâmina Faminta 5, Robustez 5, Último Suspiro 5 (25) · Maestria de Espadão 5 · Investida 5 · Brado 3 · Fôlego 5 · Segundo Fôlego 5 |
| **Machado bruto → Berserker** | Investida 5, Arremesso 5, Arrastão 5, Salto Esmagador 5, Sangue Quente 5, Inabalável 5 (30) · Maestria de Machado 5 · Golpe Esmagador 5 · Fôlego 5 · Segundo Fôlego 3. Sem Brado. |
| **Maça com duas chaves** | Brado 1, Maestria de Escudo 5, Golpe de Escudo 3, Avanço 3, Revide 1 (13) · Investida 5, Arremesso 3, Salto 3, Sangue Quente 5, Inabalável 1 (17) · Maestria de Maça 5 · Golpe Esmagador 5 · Fôlego 5 · Segundo Fôlego 3. Chega às duas chaves, mas fraco nas duas. |

## 9. Personagem de referência (laboratório)
No formato de `art/forge/lab/personagens/` (`LAB_COMBATE.md` §5.4; `CLASSES_MAGO.md` §10.3, build por nível):
- **Nível:** o do mob. **Atributos:** 3 pontos por nível depois do 1, ½ em FOR, ¼ em VIT e ¼ em AGI, arredondando
  para a FOR.
- **Skills:** a build "Espada e escudo" da seção 8, distribuída por nível na ordem: Investida, Maestria de Espada,
  Brado, Maestria de Escudo, Golpe de Escudo, Fôlego, o resto.
- **Equipamento:** espada do tier do nível (`guild_sword` no começo) e escudo quando existir.
- **Variações de sensibilidade:** "vidro" (tudo em FOR, espadão, build do Ímpeto) e "resistente" (½ VIT).
- A calculadora do Mago (`python -m forge lab calc`, C3) ganha o Guerreiro: dano sustentado e pico por nível, fatia de
  cada skill, gasto de stamina em rotação.

## 10. Guardado para o segundo job

**Paladino.** O usuário aprovou estas skills, mas como "muito foda para a primeira classe":
- **Retribuição:** o Revide crescido. O escudo acende em 3 estágios a cada golpe bloqueado e solta tudo num cone de
  chama branco-dourada.
- **Chão Consagrado:** crava a arma e abre um círculo de luz; os inimigos dentro queimam, você se cura e não é
  empurrado.
- **★ Juízo:** uma coluna de fogo sagrado desce do céu num ponto marcado. Corrompidos e Abissais sofrem mais; contra
  Imutáveis enfraquece, porque a chama é a mesma (GDD §3.6).
- **Guardião:** liga a um aliado e puxa o dano dele para você. É bônus de grupo, não a porta de entrada (G8).

**Cavaleiro das Trevas.** O preto e o roxo entram aqui; o Último Suspiro vira o espectro que renasce (GDD §10.3).

**Berserker.** A Fúria mora aqui (G1); o Inabalável vira o imparável de verdade.

## 11. Dados
- `class/warrior.json`: nome, `"tree": "oldstories:warrior"`, `"evolutions"` (Paladino, Cavaleiro das Trevas,
  Berserker, cada um com a skill-chave) e a barra sugerida (Investida, Golpe Esmagador, Brado). As maestrias não
  precisam de campo próprio: a passiva soma `damage_<família>` e `attack_speed_<família>`.
- `skill_tree/warrior.json`: os 23 nós numa árvore só, com os pré-requisitos da seção 3. **Sem abas** (decisão do
  usuário, 2026-12-22): árvore que não cabe no painel usa zoom e arraste.
- Skills físicas no formato de linha do tempo com `ranks` (`CLASSES_MAGO.md` §5). Eventos novos (por fase na
  seção 12): `dash`, `weapon_strike` (golpe com a arma: forma, efeito, potência),
  `taunt`, `grab_throw`, `leap`, `shield_push`, `interrupt`, `immune_cc`, cargas do Revide.
- `SkillCost` ganha `health_percent` (o Golpe de Sangue).
- Passivas sem linha do tempo: um tipo de nó `passive` que soma chaves do `CharacterStats` por rank (o Mago também
  precisa disso para Fluxo de Mana e Concentração).

## 12. Fases (depois da CC2 de `COMBATE_CORPO_A_CORPO.md` e da C1/C2 do Mago, que fazem o motor da árvore)

Cada skill passa pela `/forge-skill` (visual, som, JSON), pela calculadora e pelo laboratório antes do jogo.

| Fase | O que entra | Portão |
|---|---|---|
| **G1. Classe e tronco** | `class/warrior.json` (sem quest de classe por enquanto), maestrias e passivas, Investida e Golpe Esmagador (com as formas por arma), Brado. Eventos `dash`, `weapon_strike`, `taunt`. | O Guerreiro luta só com o tronco contra o Ceifador. |
| **G2. Ramo do Ímpeto** | Sangue Quente, Arremesso, Arrastão, Salto Esmagador, Inabalável. Eventos `grab_throw`, `leap`, `immune_cc`. | O Salto Esmagador impressiona. |
| **G3. Ramo do Escudo** | Maestria de Escudo, Golpe de Escudo, Avanço de Muralha, Revide. Eventos `shield_push`, `interrupt`, cargas. | Prensar um mob na parede. |
| **G4. Ramo do Sacrifício** | Robustez, Golpe de Sangue (`health_percent`), Lâmina Faminta, Último Suspiro. | Sobreviver com 1 de vida. |
| **G5. Laboratório e calculadora** | Referência por nível, kit físico no cérebro, metas de dano e de stamina. | Nenhuma skill acima de ~40% do dano (meta do Mago). |

O Ímpeto vem antes do Escudo porque é o ramo de que o usuário mais gostou e porque não depende do item de escudo.

### G1, primeira parte: classe, árvore e passivas (2026-12-22, Java sem compilar)

**Feito:**
- `class/warrior.json`; o Aprendiz evolui para Mago ou Guerreiro no nível 5 (sem quest, pelo comando).
- A árvore com os 23 nós: passivas em cima, os três ramos lado a lado embaixo. Os 16 sem skill pronta aparecem "em construção".
- Motor da árvore: `requires_any` no nó (basta um da lista: o Salto Esmagador), linha reta entre nós da mesma
  linha. Protocolo 22.
- Tela da árvore sem abas: roda do mouse dá zoom no cursor, arrastar no vazio (ou botão do meio) move. Abre com a
  árvore inteira à vista; a do Mago cabe e abre no tamanho normal. Classe evoluída empilha a árvore dela embaixo da
  base, na mesma área.
- As cinco maestrias, Fôlego e Segundo Fôlego, pela forja (`art/forge/fx/skills/_warrior_passives.py`).
- O R5 das maestrias: `effect_chance_`, `effect_ticks_`, `effect_percent_`, `effect_stacks_` e `effect_distance_` +
  família (`WeaponEffect.boosted`). Fôlego: `stamina_regen_percent` e `dodge_cost_reduction`. Segundo Fôlego:
  `stamina_on_kill` e `stamina_on_skill_kill`, para quem dá o último golpe. Sangramento não conta como skill. Quando o
  `weapon_strike` nascer, a morte por skill física tem de contar (`PlayerStatsEvents.staminaOnKill`).

**Ícones:** Fôlego (couraça com os pulmões em âmbar) e Segundo Fôlego (caveira soltando o fôlego) instalados em 2026-12-22. As
maestrias usam o ícone da própria arma.

**Roteiro de teste no jogo:**
1. `/reload` sem erro de skill, classe ou árvore no log.
2. Aprendiz: `/oldstories setlevel 5` e `/oldstories class evolve oldstories:warrior`. Vira Guerreiro com 3 pontos. (De
   um Mago: `/oldstories class set oldstories:warrior` e depois `/oldstories skill reset`.)
3. K, aba Skills: a árvore inteira à vista; 7 nós com ícone, 16 com "?". Zoom até o máximo num canto, arrastar até as
   bordas, clicar e ler a dica com zoom, arrastar uma skill para a barra. No Mago, a tela abre igual a antes.
4. Segundo Fôlego antes do Fôlego 2: recusa e diz o porquê. Dica do Salto Esmagador: "Precisa de um: Arremesso 3 /
   Arrastão 3".
5. `/oldstories skill points add 45`. Maestria de Machado 5: mais dano só com o machado, e o sangramento chega a 5.
6. Fôlego 5: a barra vai a +40 e a esquiva custa 25. Segundo Fôlego: matar um mob devolve stamina.

### G1, segunda parte: em andamento (2026-12-22)
Sons de golpe por arma instalados (`COMBATE_CORPO_A_CORPO.md` 15.8). 

**Investida: aprovada em prévia, instalada, aguarda teste no jogo** (ficha e roteiro em
`art/forge/fichas/skill_warrior_charge.md`). O projeto inteiro compila com `javac` direto, e o JSON é lido pelo codec do
jogo nos 5 ranks e em cada forma. Ícone próprio (greva). O Java dela serve às próximas skills do Guerreiro
(`FORJA_EFEITOS_V2.md`, "Skills corporais"): eventos `dash` e `weapon_strike`, bloco `forms`, animação de skill.

**Golpe Esmagador: aprovado em prévia, instalado, aguarda teste no jogo** (ficha e roteiro em
`art/forge/fichas/skill_crushing_blow.md`; vale ela onde diferir da seção 4: potência relativa ao pesado, alcances novos,
sem voz). O projeto inteiro compila com `javac` direto, e os números dos 5 ranks em cada uma das 8 armas foram lidos pelo
codec do jogo. Ícone próprio (manopla). O Java dela é o evento `windup_strike`.

**Brado: aprovado em prévia, instalado com ícone próprio, aguarda teste no jogo** (ficha e roteiro em
`art/forge/fichas/skill_war_cry.md`). O projeto inteiro compila com `javac` direto e o codec do jogo lê os 5 ranks em cada
forma. O Java dele são os eventos `gesture` e `taunt` e os efeitos `taunted` e `braced`.

Com ele o tronco ativo da G1 está todo escrito. Os ícones próprios de Investida, Golpe Esmagador, Fôlego
e Segundo Fôlego foram aprovados e instalados em 2026-12-22. Falta: o teste no jogo.

## 13. Em aberto
1. **Marcos (R3, R5):** todos são proposta desta spec; o usuário ainda não viu nenhum.
2. **Armadura de placas:** os números dela (`EQUIPAMENTO.md`) e se o Guerreiro ganha algo com ela.
