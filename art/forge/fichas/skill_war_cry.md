# Ficha: Brado (`war_cry`), G1 do Guerreiro

> Status: **ficha e prévia aprovadas, tudo instalado em 2026-12-22 (Java compila com `javac`; números lidos pelo codec do jogo nos 5 ranks e 9 formas); aguarda teste no jogo. O ícone é novo e o usuário ainda não o julgou** | prévia: `python -m forge.melee.brado` (um vídeo por arma) | regras de `docs/CLASSE_GUERREIRO.md` §4; aqui se decide o tempo, a
> leitura, o visual, o som, o Java que falta e três mudanças à spec (seção "Decidido")

## Conceito
- **Uma frase:** o Guerreiro bate a arma duas vezes, abre o peito, e todo mob em volta larga o que fazia e vem nele.
- **Quem conjura:** Guerreiro (tronco, sem pré-requisito). **Barra:** posição 3, já na barra da classe.
- **Fantasia:** desafio. Aço, poeira e sangue vermelho; nenhuma cor de magia (G5).
- **Papel em combate:** defesa e controle do bando. Não causa dano.
- **Momento-assinatura: o bando responde.** A onda passa e, um a um, conforme ela chega, cada mob vira a cabeça para o
  Guerreiro, ganha a marca e solta a própria voz.

## Jogo

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Raio (blocos) | 10 | 11 | 12 | 13 | 14 |
| Provocação (ticks) | 60 | 70 | 80 | 90 | 100 |
| Dano recebido por 6 s | −10% | −12,5% | −15% | −17,5% | −20% |
| A mais, por mob provocado além do primeiro (até 5) | −2% | −2% | −2% | −2% | −2% |
| Stamina | 15 | 15 | 15 | 15 | 15 |
| Recarga (ticks) | 400 | 380 | 360 | 340 | 320 |
| Marco | | | lentidão de 2 s nos provocados | | aliados no raio também tomam menos dano |

- **Provocado:** o alvo do mob fica preso em você pelo tempo da tabela, mesmo que outro jogador cause mais dano. Quando
  acaba, a sua ameaça fica igual à maior da lista: ele não larga você na hora, mas outro pode tomá-lo batendo mais.
- **Chefe:** metade do tempo.
- **Quem ouve:** mob no raio com linha de visão até você. O lobo calmo ouve e fica hostil.
- **Quem não ouve:** estátua e mob enterrado continuam dormindo; quem está voltando para casa continua voltando. A coleira
  da zona vale: o Brado não arrasta um mob para longe do território dele.
- **Redução de dano:** vale para dano físico e mágico, depois da defesa. Sem mob nenhum no raio, vale a da tabela.
- **Durante os 20 ticks de preparo (eram 8; pedido de cadência):** anda a 50%; dano não corta; atordoar corta; a esquiva cancela sem custo.
- Pede arma de corpo a corpo na mão, como as outras duas.

## Linha do tempo (rank 1)

| Momento | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| batidas | 4 e 12 | — | a arma bate duas vezes; recuo grande, golpe seco, trava 2 ticks; faísca ou poeira e a câmera sente | duas batidas do material |
| recolhe | 14–19 | — | o corpo recolhe e a poeira dos pés é puxada para dentro | — |
| brado | 20 | paga stamina e recarga; redução de dano por 120 ticks | braços abertos; estouro de poeira vermelha; tremor forte e curto | estouro de ar com um grave longo por baixo |
| onda | 20–27 | cada mob é provocado quando a onda o alcança (7 ticks até a borda, em qualquer rank) | anel no chão até o raio exato (`essential`) | cada mob responde com a voz dele |
| provocados | até 60 depois | alvo preso em você | marca sobre a cabeça enquanto durar (`essential`) | — |
| recuperação | 20–29 | a esquiva corta | o corpo volta ao descanso | — |

## O gesto muda com a arma (só animação e som; a regra é a mesma)

| Na mão | As duas batidas | Som |
|---|---|---|
| Escudo e arma | a arma no escudo | aço na madeira do escudo |
| Uma mão, sem escudo (espada, machado, adaga) | o punho da arma no peito | couro e fivela, seco |
| Espadão | erguido de ponta para baixo com as duas mãos e cravado na terra; no brado é arrancado e erguido | bloco pisado, mais grave, e o aço entrando |
| Maça, sem escudo | a cabeça da maça cai de cima no chão à frente | bloco pisado, mais grave, e o ferro pesado |
| Lança | o pé da haste no chão | o som do bloco pisado, mais grave |
| Adagas duplas, katar | uma lâmina na outra | aço com aço, curto |

## Visual
- **`essential`:** o anel que corre pelo chão e a marca dos provocados.
- **Anel:** parede baixa de poeira cor de sangue, com uma mancha leve no chão atrás dela. Para exatamente no raio de jogo.
- **Marca:** uma coroa de riscos em V, vermelho de sangue, girando devagar sobre a cabeça (malha: lê de qualquer lado); tamanho pelo corpo do mob. Entra com um tranco, fica
  parada e some no último meio segundo.
- **Enfeite:** segunda onda de poeira mais fraca, folhas e lascas levantadas perto dos pés.
- **No Guerreiro, durante os 6 s:** só o ícone do efeito. Nada preso ao corpo, para não sujar a primeira pessoa.
- **Diferença para o grito da gárgula:** lá é brasa e luz à altura do peito; aqui é poeira vermelha rente ao chão, sem brilho.
- **Tremor** leve, até 8 blocos. Sem clarão de tela.
- **Texturas novas:** `fx/cry_ring`, a marca, dois ícones de efeito (Provocado, Firme). Ícone próprio: `forja pixel skill_war_cry` (elmo de crista bradando, moldura `ferro`).
- **Orçamento:** menos de 400 partículas vivas.

## Som

| Som | De onde sai | Quando | Variantes |
|---|---|---|---|
| `war_cry_beat_shield`, `_chest`, `_blade` | novas, com gravação do jogo por baixo | ticks 4 e 12 | 4 cada |
| batida no chão | `war_cry_beat_ground`, nova, com o som do próprio bloco (`surface`) | ticks 4 e 12 | — |
| `war_cry_blast` | nova: estouro de ar grave com eco ao ar livre, sem tom que desliza | tick 20 | 4 |
| `war_cry_weight` | nova: o grave do brado, que rola por mais de 1 s | tick 20 | 4 |
| resposta | o som de cada mob, já no JSON dele | quando a onda chega | até 5 mobs respondem |

## Java (escrito em 2026-12-22: `Taunts`, `GestureServer`, `GestureSpec`, `RpgMob.taunt`, `TauntedEffect`, `BracedEffect`)
1. **Evento `taunt`:** raio, ticks, ticks da onda até a borda, linha de visão, fração do tempo em chefe, resposta do mob.
2. **`RpgMob`:** o alvo preso, por cima da tabela de ameaça, e a ameaça igualada no fim.
3. **Dois efeitos:** Provocado (com a marca, na tag `#oldstories:visual`) e Firme (redução de dano, no `DamagePipeline`).
4. **Evento de gesto:** animação de skill sem golpe, com preparo e cancelamento pela esquiva. Reaproveita o
   `WindupPayload` do Golpe Esmagador; serve depois à Lâmina Faminta e ao Inabalável.

Fora do motor e **fora desta skill:** distorção do ar de verdade (a spec pedia). Exigiria um shader próprio; o fio claro do
anel faz a leitura.

## Decidido (usuário, 2026-12-22: as três propostas aceitas)
1. **Raio maior e prêmio pelo bando.** A spec dá raio de 6 a 10. Sozinho isso quase não faz nada: a maioria dos mobs já
   vê o jogador a 14 blocos ou mais, então quem está a 6 já está em cima de você. Sobraria só o −10% de dano.
   Proposta: raio de 10 a 14 e −2% de dano a mais por mob provocado. Assim compensa juntar o bando antes de bradar.
2. **A voz.** No Golpe Esmagador ficou decidido "sem voz", porque a forja não sintetiza voz. Aqui ela era o centro da spec.
   Proposta: sem voz humana. As batidas da arma chamam, o ar estoura e quem grita de volta são os mobs. Alternativa: você
   grava um grito e eu trato e instalo no tick 20.
3. **Lentidão do R3.** A spec diz 20%. O efeito Lentidão do jogo dá 15% por nível. Proposta: usar os 15%, sem Java a mais.

## Teste no jogo
1. Três saqueadores: duas batidas, a onda sai, e cada um ganha a marca quando ela chega, não todos juntos.
2. Um mob dentro do anel e outro um passo fora: só o de dentro fica marcado.
3. Mesmo golpe do mesmo mob, antes e depois: com um provocado, dano −10%; com seis, −20%.
4. Dois jogadores: o outro bate mais forte e o mob só volta para ele quando a marca some.
5. Lobo calmo no raio: fica hostil. Gárgula em pedra e ermitão enterrado: continuam dormindo.
6. Mob atrás de parede: não ouve. Mob puxado além do território: desiste e volta, mesmo marcado.
7. Esquivar no preparo: nada é cobrado. Atordoado no preparo: corta.
8. Chefe: a marca dura a metade.
9. Rank 3: provocados lentos por 2 s. Rank 5: aliado no raio com o ícone Firme.
10. Os seis gestos, nas nove armas (espada, espadão, machado, maça, lança, adaga, adagas duplas, katar, escudo); outro jogador vendo; `/osfx qualidade baixa` e `/osfx tremor 0`.
