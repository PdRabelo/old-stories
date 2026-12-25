# Fichas em lote: as 13 skills que faltam do Guerreiro

> Status: **fichas aprovadas pelo usuário em 2026-12-22 (parada 1)**; em produção | regras de `docs/CLASSE_GUERREIRO.md` §5 a §7; aqui se decide tempo,
> leitura, visual, som, ícone e as correções à spec. Onde diferir da spec, vale este arquivo. Depois de aprovado, cada
> skill ativa ganha a própria `skill_<id>.md`, com o roteiro de teste.

## Correções à spec (valem para o lote)

1. **Golpe de arma é medido pelo pesado da arma**, como no Golpe Esmagador. Com o número único da spec, o Salto (200%) e o
   fim do Arrastão (150%) bateriam menos que o pesado do espadão (320%), que é grátis. Golpe dado com o escudo ou com o
   corpo continua em % de um golpe comum.
2. **Alcances** subiram com os das armas (2026-12-21): Golpe de Escudo 2,5 → 3,5; agarrão 2,5 → 3,5; clarão do Revide 3 → 5;
   raio do Salto 3–4 → 4–5; Avanço de Muralha 3–5 → 4–6.
3. **Sem voz humana**, como já decidido no Golpe Esmagador e no Brado. Grunhido, rugido e respiração viram peso, metal,
   vapor e coração.
4. **Combo de atordoamento em chefe é impossível** (pedido do usuário). Um chefe atordoado, por qualquer fonte e qualquer
   jogador (Golpe de Escudo, maça, prensa, Esmagador, clarão do Revide...), larga o golpe e fica **10 s imune a todo
   atordoamento**. O prazo conta do fim do atordoamento e é um número no JSON das regras. O Iai do Campeão nunca é cortado.
   Mecânica própria do chefe (guarda quebrada dele, sombra que cambaleia) fica como está.
5. **Inabalável sai mesmo atordoado.** Sem isso, "cancela os controles que já estiverem em você" não funciona.

## Resumo

| Skill | id | Tipo | Momento-assinatura |
|---|---|---|---|
| Maestria de Escudo | `mastery_shield` | passiva | — |
| Golpe de Escudo | `shield_bash` | ativa, escudo | o golpe do mob morre no meio, com o "clang" |
| Avanço de Muralha | `bulwark_advance` | ativa, escudo | o mob esmagado entre o escudo e a parede |
| ★ Revide | `riposte` | passiva-chave | três brasas acesas no escudo, soltas de uma vez |
| Robustez | `sturdiness` | passiva | — |
| Golpe de Sangue | `blood_strike` | ativa | o sangue dele corre pelo braço até a arma e sai no golpe |
| Lâmina Faminta | `hungry_blade` | ativa | o fio de sangue volta do mob para ele, a cada golpe |
| ★ Último Suspiro | `last_breath` | ativa-chave | a cor some do mundo e só o coração bate |
| Sangue Quente | `hot_blood` | passiva | — |
| Arremesso | `hurl` | ativa | o mob erguido acima do ombro enquanto ele escolhe onde jogar |
| Arrastão | `plow` | ativa | a arma sai do chão e o mob sobe junto com a terra |
| Salto Esmagador | `crushing_leap` | ativa | meio segundo no alto, a sombra crescendo no alvo |
| ★ Inabalável | `unshakable` | ativa-chave | a pancada bate, ele não sai do lugar e solta vapor |

## Ramo do Escudo

### Golpe de Escudo (`shield_bash`)
Um passo curto e o escudo na cara do mob. Corta o golpe que ele estiver armando.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Potência | 80% | 100% | 120% | 140% | 160% |
| Atordoa (ticks) | 6 | 8 | 10 | 12 | 15 |
| Recarga (ticks) | 120 | 110 | 100 | 90 | 80 |

- Stamina 10. Arco 90°, alcance 3,5; empurra 1,5. **R3:** quem foi cortado não ataca por 2 s. **R5:** arco de 180°.
- **Tempo:** recua o escudo 0–3; bate no 4 (passo de 1 bloco); trava 3; livre no 12.
- **Visual:** leque de faíscas do escudo para a frente, com o arco exato (`essential`); a cabeça do mob vai para trás. Quando
  corta um golpe: um segundo estalo, branco e maior, só nesse caso, para o jogador saber que cortou.
- **Som:** madeira e ferro; o corte soma um tinido seco. **Ícone:** o escudo de lado batendo, com faíscas.

### Avanço de Muralha (`bulwark_advance`)
Escudo erguido, passo pesado, levando o bando junto. Quem fica entre o escudo e uma parede é esmagado.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Distância em 20 ticks | 4 | 4,5 | 5 | 5,5 | 6 |
| Potência sem prensa / na prensa | 60 / 150% | 60 / 175% | 60 / 200% | 60 / 225% | 60 / 250% |
| Atordoa na prensa (ticks) | 20 | 25 | 30 | 35 | 40 |
| Stamina | 30 | 30 | 30 | 32 | 32 |
| Recarga (ticks) | 280 | 260 | 240 | 220 | 200 |

- Largura 2. Leva até `medium`; `large` ou chefe para o avanço. O bloqueio frontal fica ligado e de graça.
- **Parede** = bloco sólido na altura do peito do mob. A prensa encerra o avanço na hora. A direção trava na saída.
- **R3:** leva `large`. **R5:** termina com um Golpe de Escudo grátis, se ele foi aprendido.
- **Tempo:** planta 0–2; empurra 3–22; prensa trava 4 ticks; livre 8 depois.
- **Visual:** cunha de poeira na frente do escudo, na largura exata (`essential`); dois sulcos dos pés; na prensa, rachadura em
  estrela **na parede**, atrás do mob, poeira caindo e tremor.
- **Som:** passo do bloco pisado, raspar de metal; na prensa, um "tum" surdo com pedra. **Ícone:** o escudo de frente,
  tomando o quadro, com pedra partindo atrás.

### ★ Revide (`riposte`, passiva)
Cada golpe bloqueado acende uma marca no escudo (até 3, por 10 s). O próximo Golpe de Escudo gasta todas.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Potência somada, por carga | +20% | +25% | +30% | +35% | +40% |
| Clarão com 3 cargas (cone 60° × 5) | 50% | 60% | 75% | 85% | 100% |

- **R3:** as cargas duram 20 s. **R5:** o clarão atordoa 10 ticks. O bloqueio do Avanço de Muralha também carrega.
- **Visual:** três rebites do escudo acendem em brasa clara, um por carga; o jogador vê em primeira pessoa. O clarão é um leque
  baixo, amarelado e curto (`essential`), sem dourado nem coluna de luz (isso é do Paladino).
- **Som:** cada carga, um estalo de metal quente mais grave que o anterior; o clarão, um sopro de forja. **Ícone:** três
  rebites acesos num escudo escuro.

### Maestria de Escudo (`mastery_shield`, passiva)
Bloquear custa 6 / 12 / 18 / 24 / 30% menos stamina. **R3:** guarda quebrada dura a metade. **R5:** bloqueio cobre +30°.
Ícone: o próprio escudo, como as outras maestrias.

## Ramo do Sacrifício

> **V3 em 2026-12-22.** A v1 (vermelha, discreta) foi reprovada; a v2 (sombra em tudo) também: "exagerou demais, mal dá pra
> ver as armas; primeira classe é só uma palinha". Números, tempos e áreas não mudam. Paleta: preto com borda roxo-escura.
> Nada de vermelho, lilás claro ou brilho arcano. Régua: Escudo e Ímpeto. **A arma e o corpo ficam sempre visíveis, e
> cada skill tem uma ideia só.**
> **Golpe de Sangue v3:** no preparo, um fio escuro corre pelo braço até a arma, que fica limpa com um risco roxo no fio;
> no golpe, o rastro normal da arma sai preto de borda roxa, com um respingo escuro em cada mob e uma marca rasa no chão.
> **Lâmina Faminta v3:** um risco roxo-escuro no fio da arma enquanto durar; a cada acerto, um fio fino de sombra vai do mob
> à arma. Sem chama e sem crescer.
> **Último Suspiro v3:** a tela desbota (o roxo fica) e uns poucos fiapos escuros sobem dos ombros; no golpe que mataria,
> um baque escuro curto no peito. Sem manto e sem vulto: são do Cavaleiro das Trevas.
> O que os textos abaixo dizem de cor e visual do ramo ficou vencido.

### Golpe de Sangue (`blood_strike`)
Paga vida, não stamina, e bate mais forte e mais cedo que o Golpe Esmagador.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Potência, × o pesado da arma | 1,6 | 1,8 | 2,0 | 2,2 | 2,4 |
| Recarga (ticks) | 160 | 160 | 150 | 150 | 140 |

- Custa 6% da vida máxima, **cobrada no começo** (decisão do usuário): cancelar ou ser atordoado no preparo não devolve. Com
  vida igual ou menor que o custo, não sai. A recarga só começa se o golpe sair.
- Área: a do pesado da arma. Efeito da arma pelo sorteio comum (garantido é do Esmagador).
- **R3:** se matar, a vida paga volta. **R5:** área 50% maior.
- **Tempo:** preparo 0–5; bate no 6; trava 3; livre no 16.
- **Visual:** no preparo, o sangue corre pelo braço até a arma; no golpe, uma lâmina de sangue sai da arma e preenche a área
  exata (`essential`), e cai em respingos no chão (2 s). Vermelho vivo, sem brilho e sem névoa.
- **Som:** couro apertado, um jorro curto, o pesado da arma. **Ícone:** braçal de aço com sangue escorrendo até o punho.

### Lâmina Faminta (`hungry_blade`)
Passa a mão pelo fio da arma. Por alguns segundos, cada golpe devolve vida.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Duração (ticks) | 120 | 120 | 140 | 140 | 160 |
| Cura, do dano causado | 6% | 8% | 10% | 12% | 14% |
| Recarga (ticks) | 500 | 480 | 460 | 440 | 400 |

- Stamina 20. Vale para golpe comum e skill com a arma. Só o dano que saiu da vida conta (sem sobra de golpe final).
- **R3:** o sangramento também cura. **R5:** matar renova a duração.
- **Tempo:** gesto de 10 ticks a 50% da velocidade; a esquiva cancela de graça.
- **Visual:** um risco vermelho fica no fio da arma enquanto durar (`essential`); a cada acerto, um fio curto de sangue vai do
  mob ao peito do Guerreiro. Maça e lança: a mão passa pela cabeça ou pela ponta.
- **Som:** aço riscado ao ativar; uma batida de coração baixa a cada cura, no máximo uma por segundo. **Ícone:** lâmina com
  dentes no fio, uma gota pendurada.

### ★ Último Suspiro (`last_breath`)
A vida não cai abaixo de 1. No fim, uma parte do que você curou nesse tempo vai embora.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Duração (ticks) | 80 | 90 | 100 | 110 | 120 |
| Perde no fim, do que curou | 50% | 45% | 40% | 35% | 30% |
| Recarga (ticks) | 2400 | 2240 | 2100 | 1940 | 1800 |

- Sem custo. **Sai na hora**, sem preparo e sem travar o corpo: é botão de desespero. A conta final nunca mata (mínimo 1).
- `/kill` e o vazio matam assim mesmo. **R3:** +15% de dano enquanto dura. **R5:** matou alguém, não paga nada.
- **Visual:** a tela perde a cor pelas bordas (`essential` para quem usa); uma borda escura e fraca no corpo (`essential` para
  os outros); no último segundo, a cor volta aos pulsos. Golpe que mataria: a borda pisca.
- **Som:** coração, acelerando no fim; um golpe seco quando a conta chega. **Ícone:** elmo rachado, um olho ainda aceso.

### Robustez (`sturdiness`, passiva)
Vida máxima +4 / 8 / 12 / 16 / 20%. **R5:** regenera em combate, à metade. Ícone: gibão de placas com rebites, em vermelho
escuro.

## Ramo do Ímpeto

### Arremesso (`hurl`)
Agarra o mob da frente, ergue e joga onde a mira estiver.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Distância (blocos) | 6 | 6,5 | 7 | 7,5 | 8 |
| No arremessado / em quem ele atinge | 120 / 80% | 140 / 100% | 160 / 120% | 180 / 140% | 200 / 160% |
| Ombrada (`large`, chefe) | 100% | 120% | 140% | 160% | 180% |
| Stamina | 25 | 25 | 27 | 27 | 30 |
| Recarga (ticks) | 240 | 220 | 210 | 200 | 180 |

- Alcance do agarrão 3,5, até `medium`. **Sem ninguém para agarrar, não sai e não cobra.**
- Agarrado, o mob não ataca. Quem ele atinge cai por 10 ticks, e ele também. Ombrada: empurra 1 bloco.
- **R3:** bateu na parede, 20 ticks atordoado. **R5:** agarra `large`.
- **Tempo:** agarra no 3; segura no alto 4–11, e aí dá para girar e mirar; joga no 12; voo de 0,9 bloco por tick; livre no 20.
- **Visual:** durante a mira, um arco no chão mostra onde ele vai cair (`essential`, só para você); rastro de poeira no voo; no
  impacto, terra e poeira no tamanho do corpo.
- **Mão:** agarra com a mão esquerda; arma de duas mãos fica baixa na direita; com escudo, prende com o braço dele.
- **Som:** couro esticando, sopro do corpo no ar, baque do bloco onde cai. **Ícone:** manopla aberta e um corpo voando.

### Arrastão (`plow`)
Crava a arma e avança rasgando o chão; no fim, arranca para cima e o mob sobe junto.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Distância em 15 ticks | 5 | 5 | 5,5 | 5,5 | 6 |
| No sulco (largura 1,5), % de um golpe comum | 60% | 70% | 80% | 90% | 100% |
| Golpe final, × o pesado da arma | 0,8 | 0,9 | 1,0 | 1,15 | 1,3 |
| Stamina | 25 | 25 | 27 | 27 | 30 |
| Recarga (ticks) | 240 | 220 | 210 | 200 | 180 |

- Quem está no caminho (até `medium`) é levado pela ponta da arma. O golpe final joga o da frente 1,5 bloco para o alto; ele
  cai atordoado 10 ticks. `large` e chefe levam o dano e não saem do lugar.
- **R3:** o sulco fica 3 s e deixa lento. **R5:** joga todos num cone de 60° × 3,5.
- **Tempo:** crava 0–2; arrasta 3–17; arranca no 19; livre no 29. Segue degrau; parede ou buraco encerra e o golpe sai ali.
- **Diferença para a Investida e o Avanço:** a Investida é rápida e escolhe um alvo; o Avanço prensa na parede e protege; o
  Arrastão junta uma fila e joga para o alto, e aí você emenda.
- **Visual:** sulco no chão com terra virada dos dois lados, na largura exata (`essential`); faíscas na ponta da arma; no fim,
  jorro de terra do bloco de verdade subindo com o mob.
- **Som:** metal raspando o bloco pisado, estalo na saída, torrões. **Ícone:** ponta de arma abrindo a terra.

### Salto Esmagador (`crushing_leap`)
Salta até o ponto marcado e cai com a arma. Quem está em volta voa para fora.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Alcance (blocos) | 4 | 4,25 | 4,5 | 4,75 | 5 |
| Raio | 2,5 | 2,6 | 2,75 | 2,9 | 3 |
| Potência, × o pesado da arma | 1,5 | 1,7 | 1,9 | 2,1 | 2,3 |
| Stamina | 35 | 35 | 37 | 37 | 40 |
| Recarga (ticks) | 360 | 340 | 320 | 300 | 280 |

- Até `medium`: cai (10 ticks) e é jogado 1,5 bloco para fora. Sem invulnerabilidade no ar; sem dano de queda.
- **R3:** derruba `large`. **R5:** segundo salto em até 3 s, pagando só a stamina.
- **Tempo:** agacha 0–3; no ar 4–15 (2 blocos de altura, pausa curta no alto); impacto no 16; trava 4; livre no 29.
  Reduzido em 2026-12-22 a pedido do usuário ("demasiado impressionante"): não pode chamar mais atenção que o Arrastão.
- **Visual:** círculo discreto no chão desde o tick 0, no raio exato, e a sombra dele crescendo (`essential`); no impacto, rachadura
  curta debaixo do golpe por 1,5 s, poucos torrões, poeira baixa que para na borda, tremor leve. O chão não levanta.
- **Na arma:** golpe de cima; a lança e as adagas caem de ponta. Primeira pessoa: a câmera não gira.
- **Som:** arranque do chão, um sopro curto de vento e um baque seco. **Ícone:** duas
  grevas caindo sobre o chão em estrela.

### ★ Inabalável (`unshakable`)
Nada te atordoa, empurra, derruba, deixa lento nem corta o seu preparo. O dano continua entrando.

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Duração (ticks) | 100 | 110 | 120 | 130 | 140 |
| Recarga (ticks) | 1200 | 1120 | 1040 | 960 | 900 |

- Stamina 20. Sai na hora, até atordoado, e limpa o controle que estiver em você.
- **R3:** +10% de velocidade de ataque enquanto dura. **R5:** ao ativar, empurra 2 blocos os mobs a até 4 blocos.
- **O que isso resolve hoje:** quase todo mob empurra e oito golpes deixam lento; atordoamento no jogador é raro (guarda
  quebrada).
- **Visual:** um pisão que racha o chão; olhos em brasa e vapor dos ombros enquanto dura (`essential` para os outros). Cada
  controle recusado solta um estalo de poeira aos pés: é o aviso de que funcionou. Em primeira pessoa, só vapor na borda.
- **Som:** pisão e metal; vapor baixo; "tum" curto a cada recusa. **Ícone:** elmo de frente, olhos em brasa, vapor.

### Sangue Quente (`hot_blood`, passiva)
Dano +3 / 6 / 9 / 12 / 15% abaixo de metade da vida; o dobro abaixo de um quarto. **R5:** abaixo de um quarto, +10% de
velocidade de ataque. Ícone: ombreira quente, soltando vapor.

## Comum a todas
- **Prévia:** nove vídeos por skill de arma (espada, espadão, machado, maça, lança, adaga, adagas duplas, katar e escudo); as que
  pedem escudo, um vídeo por arma de uma mão. Tudo numa página só.
- **Paleta:** aço, poeira, faísca, sangue vermelho; o Sacrifício é preto e roxo-escuro (v2). Pitada da evolução só nas chaves (brasa clara, borda escura, olhos em
  brasa).
- **Barra da classe:** não muda. As skills novas entram quando o jogador arrasta da árvore.
- **Ícones:** 12 novos, na família da armadura que já existe; a Maestria de Escudo usa o do próprio escudo.

## Java novo
Custo em vida; golpe de escudo; empurrar com o escudo e achar a parede; agarrar e jogar; saltar; sulco que leva o mob; estados
Lâmina Faminta, Último Suspiro e Inabalável; cargas do Revide; passivas que dependem da vida e do escudo; o prazo do chefe.
Um agente só escreve o Java, porque quase tudo passa pelos mesmos arquivos.

## Execução depois da aprovação
1. Prévia comum às skills corporais (hoje cada skill tem a sua cópia), para os agentes não a reescreverem.
2. Em paralelo: Escudo; Sacrifício; Arremesso e Arrastão; Salto e Inabalável; ícones; Java.
3. **Parada 2:** uma página com todos os visuais, sons e ícones.
4. Correções, instalação, `javac` do projeto e leitura dos números pelo codec, commit se pedido.
