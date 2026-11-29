# Ficha: Rebolo de pedal (`grindstone_wheel`)

> Status: ficha e forma aprovadas em 2026-11-28; instalado no mesmo dia, Java sem compilar, aguarda o teste no jogo.
> Etapa O3 de `docs/OFICIOS_FERRARIA.md`. 47 elementos (o disco de 16 lados custa 8), 48 cores; a calha avança 7,5 px
> para a frente do eixo, porque embaixo da pedra a água não aparece.
> **Peça incompleta de propósito:** o uso fica para a O4 e a O5: ver "Voltar nesta peça".

## Conceito
- **Uma frase:** uma pedra de amolar grande, em pé num cavalete de carvalho, com manivela, biela e pedal à mostra e
  uma calha de água por baixo.
- **O que é e para que serve:** onde o ferreiro dá o fio à lâmina temperada e mói a drusa em pó (spec 8.5). O
  jogador lê "amolar" pelo disco, sem placa.
- **De quem é e de onde vem:** o ferreiro da vila, Reino central. Feito na vila, molhado e gasto todo dia.
- **Investimento (em palavras):** de ofício: pedra de grão cinza-quente, carvalho escuro com cavilhas, ferro batido.
  Sem latão e sem enfeite.
- **Referências:** `forge_bellows` (mesmo cavalete escuro e mesmo ferro; a peça que se mexe), `quench_barrel` (a
  água), `wooden_railing` e `wall_lantern` (piso de qualidade). O papel `amolar` do kit de obra já aponta para este
  id (hoje cai no rebolo vanilla), e a silhueta precisa ser outra que a dele.

## Como é visto no jogo
- **Trabalhando:** a 1 a 3 blocos, de pé, olhando para baixo, do lado do pedal. A borda da pedra, onde a lâmina
  encosta, é o que o jogador olha.
- **Da porta e do terreiro:** a 4 a 12 blocos, de lado e de três quartos, de dia e de noite.

## Forma
- **Tipo da forja:** `shape`, face `floor`, `k=2`, com partes móveis.
- **Silhueta escolhida:** "Roda grande": o disco domina, sobre um cavalete em A aberto, que deixa ver o ar embaixo
  do eixo.
- **Ponto focal:** a borda da pedra: a face de trabalho mais clara e polida, com o sulco do uso.
- **Onde vai o detalhe:** (1) a pedra (aro de trabalho, cubo quadrado com cunha, uma lasca e um veio que deixam o
  giro visível); (2) manivela, biela e pedal; (3) cavalete (pés abertos, travessa, cavilhas) e a calha.
- **Medidas (alvo):** pedra de 12 a 13 px de diâmetro e 3 a 4 px de espessura, redonda em 16 lados se couber; eixo
  a cerca de 9 px do chão; altura total de até 16 px. O pé da pedra mergulha cerca de 1 px na água da calha.
- **Orientação:** o jogador fica na frente (`facing`), com a pedra de quina para ele. O eixo vai de um lado ao
  outro. A manivela e a biela ficam de um lado só, descendo até o pedal, que sai para a frente.
- **Boca de trabalho:** o topo e a frente da pedra ficam livres; na O5 a lâmina encosta ali.
- **Orçamento:** até ~80 elementos (o disco redondo custa caro); dentro do bloco.
- **Colisão e contorno:** uma caixa só (`outline="bounds"`). Não senta, não dá luz. Só no chão.

## Cor e material
- **Materiais:** `stone` (pedra de grão), `wood` (cavalete, pedal), `metal_forged` (eixo, manivela, biela,
  cintas), água pintada.
- **Rampas:** pedra cinza-quente, mais clara que a pedra do mundo, com grão fino; carvalho do fole; ferro do
  braseiro; água da rampa do barril. `quantize="lab"`.
- **Brilho:** nenhum.
- **Animação de textura:** a água da calha se move devagar (4 quadros, como no barril).
- **Evitar:** parecer o `grindstone` vanilla, uma roda de carroça ou uma mó de moinho deitada; pedra lisa e
  simétrica (o giro some); cavalete fechado (vira mesa); aros grossos.

## Animação (pede forja e Java novos)
- **Ritmo:** parado, tudo quieto. Cada clique direito é uma pedalada: o pedal desce, a pedra ganha velocidade,
  perde força sozinha e para. Pedalar de novo antes de parar soma, até um teto. Sem loop.
- **O que se mexe:** a pedra com o cubo e a manivela (giro contínuo no eixo X), o pedal (charneira no eixo X) e a
  biela (uma ponta presa na manivela, a outra no pedal).
- **Na forja (genérico):** `META["motion"]` ganha um segundo tipo, `spin`, ao lado do fole: pivô do eixo, impulso por
  pedalada, atrito, velocidade máxima, e como o pedal e a biela seguem o ângulo da manivela. O fole continua igual.
  O cartão ganha quadros em quatro ângulos.
- **No Java (sem compilar):** `SpinMotion`, `SpinShapeBlock`, `SpinPieceBlockEntity` e `SpinPieceRenderer`, ao
  lado das classes do fole (que não mudam de comportamento). Parada, a pedra repousa no ângulo em que parou; esse
  ângulo não é salvo, então ao recarregar o mundo ela volta ao ângulo de repouso. Segurar o botão pedala em
  sequência.
- **Números** (`META["motion"]`, mudar pede reinstalar e reabrir o jogo): uma pedalada gira meia volta e para em
  2,2 s; no teto, 1,7 volta em 3,6 s.
- **Som:** rangido e pedra rodando, provisórios (vanilla) até a O5.

## Voltar nesta peça (O4 e O5)
**O4:** [x] ligado ao núcleo (braseiro) a até 4 blocos e contado como estação da oficina (2026-11-29). Pedalar pede braseiro perto e direito de uso. O nível de equipamento na nota é da O6.

**O5:**
- [ ] Segurar para pedalar (em vez de um clique por pedalada) e o mini-jogo de ângulo (spec 8.5).
- [ ] A lâmina na tenaz encostando na pedra, com **faíscas** no ponto de contato.
- [ ] Moer drusa e fragmento em pó, com poeira ciano.
- [ ] Sons definitivos e o gesto de pedalar do jogador (1ª e 3ª pessoa).

## Regras de jogo
- Nesta etapa é decorativo; qualquer jogador pedala.

## Lang
- pt-br: Rebolo de pedal · en: Pedal grindstone

## Teste no jogo
`/give @s oldstories:grindstone_wheel`; os quatro `facing`; uma pedalada e várias seguidas, até parar; pedal e biela
sem soltar da manivela em nenhum ângulo; sair e voltar ao mundo; contorno e colisão; de cima a 1 a 3 blocos e a 6 e
12 blocos, de dia e de noite; ao lado do fole, do braseiro, do barril e do rebolo vanilla.
