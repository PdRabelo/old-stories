# Ficha: Linha de Ley (`ley_line`)

> Status: visual, gesto, som e ícone aprovados; **instalada em 2026-12-25** com o Java. Compila (`javac` direto) e o JSON passa no codec; sem teste no jogo.

## Conceito
- **Uma frase:** o Mago risca um traço no ar, de um ponto a outro, e o traço corta tudo o que está nele.
- **Quem conjura:** Mago, ramo arcano. **Árvore:** ← Projétil Arcano 3. **Barra:** o jogador monta a dele.
- **Elemento e fantasia:** arcano, magia escrita. É um corte, não um raio: fino, reto, quase sem brilho em volta.
- **Papel em combate:** dano em quem está alinhado. É a única skill arcana em que **posicionar o traço** decide quantos você acerta.
- **Diferente de:** Lâmina de Vento (sai de você, reta, um alvo atrás do outro), Lança de Pedra (projétil, carrega). Aqui a linha pode
  ficar atravessada, de lado, ou atrás do mob.
- **Momento-assinatura:** o fio branco estica, tudo cala por um instante, e o corte passa num piscar; a cicatriz fica no ar e se fecha.

## Controle: riscar com a câmera
1. **Aperta uma vez** (não segura): uma runa acende onde o Mago está olhando (0,15 s).
2. **Risca:** por 0,8 s a mira é a pena. O traço branco segue o olhar, reto ou em curva, e só quem conjura o vê.
3. **Corta:** acabou o tempo ou a tinta, a linha fica pronta para todos, a tela escurece 0,15 s, e o corte percorre o risco.

- **O que a mira cruzou é o que o corte acerta** (folga de 0,3 bloco; só o primeiro mob em cada ponto do olhar; cada um uma vez). A linha passa pelo
  corpo deles: a distância de cada ponto vem dos mobs cruzados, ligando um ao outro (`trace()` em `ley_line.py`). Mob mais de 2,5 blocos atrás do
  anterior é cortado, mas não puxa a linha.
- **Tinta:** o comprimento por rank, contado só de lado. **Câmera parada:** corta 4 blocos atravessados no ponto mirado.
- Anda devagar enquanto risca. Dano interrompe (a Concentração ajuda); interrompida, não cobra.

## Jogo

| Rank | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Dano (% do Poder Mágico, cada mob uma vez) | 85 | 92 | 99 | 102 | 108 |
| Comprimento máximo (blocos) | 6 | 7 | 8 | 9 | 10 |
| Mana | 18 | 19 | 20 | 21 | 22 |
| Recarga (s) | 7 | 7 | 6,5 | 6,5 | 6 |

- **Área:** o risco; não passa por parede. Alcance 12 blocos.
- **R3:** o corte abre quem foi atingido: Lento II por 1,5 s.
- **R5:** a cicatriz corta de novo ao se fechar, 0,6 s depois, com 40% do dano.
- **Afeta:** regra padrão. Sem status de elemento e sem reação: é arcano.
- Números são ponto de partida; passar pela calculadora antes de instalar.

## Linha do tempo

| Fase | Ticks | Jogo | Visual | Som |
|---|---|---|---|---|
| runa | 0–2 | apertou | a runa acende na mira | a lâmina tocada de leve |
| risco | 3–18 | a câmera risca; lento | ponta de luz e o fio branco atrás dela | fio contínuo que cresce e cala |
| silêncio | 19–21 | — | runas ao longo da linha, a tela escurece (`essential`) | nada |
| corte | 22 | dano | gume branco largo com sombra, farpas para os dois lados, clarão curto, tranco de 1,7° | lâmina mágica: gume claro e canto afinado |
| cicatriz | 23–34 | — | as runas partidas se afastam | o canto some |
| fecho | 35 | R5: segundo corte, 40% | o mesmo, menor, no sentido contrário | o mesmo, uma quinta acima |

## Visual
- **Paleta da família:** branco `#f6f3ff`, lilás `#cbb8f0`, violeta `#8a74c9`, fundo `#4b3d7a`. Sem azul, sem ciano.
- **Forma:** uma lâmina fina de pé sobre a linha, mais alta no meio e afiada nas pontas; nunca um raio cilíndrico nem uma parede.
- **Enfeite:** lascas de runa que saem para os dois lados do corte; nos mobs, um risco no sentido da linha.
- **Ícone próprio:** um traço branco diagonal que parte uma runa em duas metades desencontradas.

## Como ficou no motor
- Evento `draw_line` (`spell/LeyLine`), conta do risco em `spell/LeyTrace` (espelho de `trace()`), cliente em `client/ClientLeyLine`.
- O cliente risca (8 amostras por tick, em qualquer taxa de quadros) e manda a linha pronta; o servidor confere alcance, direção, visão e regra de
  afetar. Se ela não chega em 8 ticks, sai o corte de câmera parada.
- `fixed_time`: a velocidade de conjuração não encurta o tempo de riscar.

## Teste no jogo
Riscar uma fila de zumbis reto, em curva e na vertical; sem mexer a câmera; mob atrás de outro; perto de parede e do chão; levar dano riscando;
primeira pessoa com FOV 110; outro jogador vê a linha pronta, não o risco.
