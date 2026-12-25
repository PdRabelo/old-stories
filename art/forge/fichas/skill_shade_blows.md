# Ficha: Golpes da Sombra (`shade_blows`)

> Status: instalada em 2026-12-25, sem teste no jogo | R5 parte 2, efeito 10 de docs/CAMPEAO_REFORMA.md
> Aprovação delegada: o usuário pediu a finalização inteira; as decisões e o porquê estão no fim.

## Conceito
- **Uma frase:** a sombra dela chega antes dela.
- **Quem:** a sombra do Campeão (`champion_shade`), nas fases 2 e 3, e o Eco dele (a sombra repete o golpe com atraso).
- **Papel em combate:** dizer **onde** o golpe vai cair e **quando**. Ela voa alto e bate de longe; quem luta com o Campeão
  olha para baixo, não para o teto. Então o aviso é no chão, no alcance e no arco de verdade do acerto.
- **Momento-assinatura:** a sombra no chão se mexe sozinha: vira dedo, boca, farrapo, sol negro. Quando chega na borda clara,
  o corpo cai em cima dela.

### Propostas
- **A, "aura na lâmina":** ela carrega luz e o golpe sai. Descartada: o aviso fica a 3 blocos de altura, fora da vista.
- **B, "a sombra chega antes" (escolhida):** todo golpe começa por uma mancha no chão que cresce até o limite do alcance, com
  uma linha clara fina marcando onde acaba. O desenho muda com o golpe, a gramática não.
- **C, "círculo de aviso":** disco liso na cor dela. Legível, mas é interface colada no chão, não é ela.

## Linha do tempo (ticks da animação; o acerto em negrito)
| Golpe | Aviso no chão | Corpo | Acerto |
|---|---|---|---|
| Talho (`shade_cleave`) | 4: línguas largas se abrem em leque de 150° até 3,6 blocos | trilha da lâmina (já existia) | **22** o chão racha no leque; cacos em pé |
| Mordida (`memory_bite`) | 5: boca aberta no chão, 2,6 blocos, e oito dentes negros que se levantam dela (na R9: só o chão não se via em primeira pessoa) | cabeça dela desce | **20** a boca fecha; fiapos claros saem da sua cabeça e vão para ela |
| Garra (`claw_pull`) | 2: quatro dedos tortos rastejam até 4,6 blocos, 60° | 12: os dedos disparam da mão até o peito do alvo | **14** três tiras de pano fecham em você e apontam para onde ela puxa |
| Grito (`shade_scream`) | 2: sol negro cobre 4,2 blocos e é chupado de volta com o ar | peito arqueado | **17** o sol volta inteiro, parede de vento negro, chão ondula |
| Varrida (`rag_sweep`) | 3: farrapos em 300°, 4 blocos; o vão nas costas dela é a saída | três voltas de pano em alturas diferentes | **17 a 20**, na ordem em que o pano passa |
| Mergulho (`dive_cut`) | 5: a linha (efeito 5) trava em 11 | 3: a fumaça sobe para a lâmina; 13: fitas no corpo | **14 a 18** passa; no fim o chão risca |
| Eco (`echo.marker_fx`) | −12: o talho deitado, lâminas fecham nele, quatro pontas negras crescem em volta | a sombra repete o golpe | **0** a fenda sai do chão |
| Atordoada | | 0: vidro que racha para longe de quem bateu | 30 ticks de fios frouxos na nuca e nas mãos; no fim, esticam de uma vez |
| Desperta (`wake_fx`) | | 1: ela se desdobra do pano | 17: abre e grita calada |

## Visual
- **`essential`:** toda sombra de chão e a linha do limite, o rasgo do talho, as cordas da garra, a parede do grito, duas das três
  voltas da varrida, a marca do Eco.
- **Enfeite:** lascas, poeira, fumaça, faíscas, tremor.
- **Cor:** a da família: negro-violeta com o claro só no fio. Nada aceso por mais de 3 ticks.
- **Texturas novas:** `art/forge/fx/skills/_shade_blows_tex.py` (línguas, dedos, boca aberta e fechada, sol, farrapos, talho,
  limites, tiras, parede, rachas).

## Som
Treze eventos próprios (`shade_creep`, `shade_cleave_fall`, `shade_bite_take`, `shade_snatch`, `shade_inhale`, `shade_burst`,
`shade_lash`, `shade_dive`, `shade_echo_mark`, `shade_echo_fall`, `shade_crack`, `shade_limp`, `shade_unfurl`), em camadas de
gravação CC0 (`art/forge/sound/receitas/shade_blows.py`): pano pesado arrastado na pedra, vidro, vento, corda. O aviso fica entre
−22 e −24 LUFS e o acerto entre −11 e −14. A **voz** dela é da reforma dos sons (`mob_champion_shade_*`) e toca por cima.

## Decisões tomadas no lugar do usuário
1. **O aviso mostra o alcance de verdade.** A linha clara é exatamente onde o acerto acaba (com 3% de folga), medida do centro
   dela. **Corrigido na R8:** o `reach` do JSON não é essa distância. O motor soma meia largura do mob e a folga da caixa de
   ataque do Minecraft (0,83), então ela acertava 1 a 1,4 bloco além da linha. Agora o desenho dita a área e o JSON sai da conta
   (`shade_blows.area`, `champion_shade.edge`), e a área dos chefes é redonda (a caixa do Minecraft alcança 41% a mais na diagonal). Fica mais fácil de ler
   que os golpes do Campeão, de propósito: na fase 3 são dois atacando.
2. **A mordida tira lembrança, não sangue.** Os fiapos claros saem da cabeça de quem foi mordido; é a mesma ideia do
   Esquecimento e do soldado sem rosto.
3. **O atordoamento mostra os fios de marionete.** Os mesmos da arrancada no fim: quem bate nela vê, por um segundo e meio, que ela
   também é segurada por alguém. É a pista mais barata da história do Eco.
4. **O grito perdeu a partícula velha** (30 pontos de `minecraft:dust`).

## Desvios da prévia
- a cabeça das tiras da varrida lia como bandeira → seis tiras desencontradas, de ponta;
- as cordas da garra liam como néon e passavam ao lado do alvo → negras, miradas no alvo (`dir: target`) e fechando no peito dele;
- em primeira pessoa a marca do Eco ficava toda debaixo do pé de quem estava marcado → quatro pontas negras crescem em volta e entram
  pelos cantos da vista;
- o anel do grito lia como bambolê → parede em pé e coroas inclinadas.
