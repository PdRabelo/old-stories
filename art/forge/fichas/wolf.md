# Ficha: Lobo (`wolf`)

> Status: aprovada | forma aprovada (olho "alongado") | **instalado em 2026-11-29**, aguardando compilar e testar no
> jogo. 179 cubos, 33 ossos, 3 pelagens, `art/forge/mobs/wolf.py`. Uma versão blocuda, sobre o Lobo Corrompido antigo, foi
> testada no mesmo dia e descartada. Os tempos finais dos golpes são as constantes `*_HIT` do script.

## Conceito
- **Uma frase:** o lobo magro da campina, que não quer briga mas avisa uma vez só, e não anda sozinho.
- **Papel:** comum — **nível:** 2
- **Impressão no jogador:** respeito. Dá para passar de longe; chegar perto é uma escolha.
- **Onde vive:** bordas de mata e pastos afastados da Campina, em grupos de 2 ou 3; também sozinho.
- **Natureza (GDD §9.1):** Bestial.
- **Lore:** só um animal. É o "antes" do Lobo Corrompido, que reaproveita este esqueleto doente.
- **Referências:** nenhuma imagem.
- **Lição:** escolher a briga. Um lobo isolado é fácil; bater num lobo perto da alcateia traz todos.

## Forma
- **Plano de corpo e tamanho:** quadrúpede. Cernelha ~15 px (quase 1 bloco, acima da cintura do jogador), topo das
  orelhas ~19 px, ~35 px do focinho à ponta da cauda. Hitbox 0,9 × 1,1.
- **Silhueta:** pernas longas e finas, peito fundo e cintura recolhida; um colar de juba nos ombros que faz a frente
  parecer maior que a anca; cabeça carregada abaixo da linha dos ombros; orelhas pontudas; cauda cheia e caída.
- **Proporções:** esguio, perna com mais da metade da altura da cernelha, patas um pouco grandes.
- **Ponto focal:** os olhos âmbar sob a testa escura, acima do focinho claro com o nariz preto.
- **Onde vai o detalhe:** cabeça, juba e peito em cards, pernas (escápula, cotovelo, jarrete, dedos e garras).
- **Orçamento:** 179 cubos, 33 ossos, k=2.

## Cor
- **Rampas:** cor livre. O cinza sai da rampa Ferro, aquecida (a paleta dá o Ferro aos lobos); barriga, focinho e parte
  de dentro das pernas em Pergaminho sujo; dorso e ponta da cauda escuros.
- **Variantes:** três pelagens sorteadas ao nascer: cinza (base), parda e escura. Ainda não feitas.
- **Brilho:** nenhum. É um animal; o brilho fica para o Corrompido ter o que mostrar.
- **Evitar:** pelo em listras de tábua; olho grande (cartum); sobrancelha em V (cara de bravo).

## Articulações
Quadril e peito separados; pescoço em 2; cabeça, mandíbula, língua, 2 orelhas; juba (esquerda, direita e crista, para
eriçar); 4 patas com 4 ossos (coxa/braço, canela/antebraço, jarrete/metacarpo, pata); cauda em 3.

## Animações
| Nome | Duração | O que acontece |
|---|---|---|
| idle | 4,0 s, loop | respira, cheira o ar, vira as orelhas uma de cada vez, balança pouco a cauda |
| walk | ~1,0 s, loop | trote macio, cabeça baixa, passada de quatro tempos |
| run | ~0,6 s, loop | galope: o corpo encolhe e estica, as patas de trás passam à frente das da frente |
| growl | 2,0 s | o aviso: planta as patas, abaixa a cabeça, orelhas para trás, juba eriça, lábio sobe, rabo duro |
| howl | 1,4 s | senta o peso atrás, joga a cabeça para cima e uiva |
| bite | 0,9 s | abaixa a cabeça, estoca e fecha a boca, pula para trás |
| leap | 1,4 s | agacha com a anca balançando, salta, morde no ar, aterrissa e se recompõe |
| hurt | 0,5 s | encolhe o lado atingido, gane, volta com os dentes à mostra |

## Comportamento (neutro)
1. **Calmo:** passeia e não ataca ao ver o jogador.
2. **Aviso:** jogador a menos de **5 blocos**: o lobo para, encara e rosna (`growl`, com som). Se o jogador se afasta,
   ele relaxa depois de um instante.
3. **Provocado:** se o jogador fica **3 s** no aviso, chega a **2,5 blocos** ou o fere, o lobo ataca.
4. **Alcateia:** se há outro lobo a até **10 blocos**, o provocado uiva (`howl`, 1,4 s, sem atacar) e os outros entram
   na luta no fim do uivo. Sozinho, ele não uiva. O uivo é o aviso de que a luta vai crescer.
5. **Desiste:** se o jogador foge para além do alcance de perseguição, ele volta e fica calmo de novo.

## Ataques
| Ataque | Preparação | Impacto | Recuperação | Alcance (blocos) | Dano | Telegrafia | Efeitos |
|---|---|---|---|---|---|---|---|
| bite (peso 3) | 0,40 s | 0,40 s (tick 8) | até 0,9 s | até 1,0; arco 90° | 7 | cabeça baixa e rosnado curto | recua num pulinho em 0,6 s |
| leap (peso 2) | 0,65 s | 0,80 s (tick 16) | até 1,4 s | de 1,5 a 3,5; arco 70° | 9 | agacha, anca balança, um latido | salto à frente; empurra pouco |

Depois de cada golpe há ~1 s de recarga. O pulinho para trás depois da mordida impede que o lobo fique colado.

## O que precisa de Java (você compila e testa)
1. **Temperamento neutro:** bloco novo no JSON do mob, com as distâncias, o tempo e o raio da alcateia (as 5 regras
   acima), tudo ajustável com `/reload`. A Lebre-galhada e os inofensivos partem dele.
2. **Sons próprios:** hoje o jogo não deixa o mob escolher o som parado, de dor e de morte. Com um bloco `sounds` no
   JSON, o lobo usa os sons de lobo do Minecraft.

O uivo não usa o `rally_cry`: faz parte do temperamento, sem bufe de Força. Cercar o jogador em matilha fica de fora.

## Atributos e drops
- Vida 45, dano 7, defesa 1, velocidade 0,3 (passeio ~2,5 b/s, perseguição ~5,1 b/s: o jogador correndo, a 5,6,
  escapa por pouco), alcance de perseguição 16.
- XP 22. Sem moedas (é um animal). Família `wolf`.
- Drops: couro (60%, 1 a 2).

## Spawn
Sugestão: zonas nas bordas de mata longe da granja, `max_mobs` 3, grupo de 2 a 3, recarga de 60 s. Só gravar no save
com autorização.

## Bestiário
Magro, de pernas longas e juba nos ombros, o lobo da campina não procura gente. Quem chega perto ganha um rosnado; quem
insiste ganha os dentes. E se houver outros por perto, o primeiro uiva antes de a luta crescer.

## Ajuste de combate (2026-11-29, aguarda compilar e testar)
- O salto mede a força pela distância (`aim`; `forward` 1,35 é o teto) e trava a direção ao sair do chão (`lock_ticks` 4).
- Depois de 75% das mordidas ele se afasta circulando (até ~2,6 blocos, 0,9 a 1,8 s) e tenta o salto (`spacing`).
- O cerco da alcateia continua de fora.
