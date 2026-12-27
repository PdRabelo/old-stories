# Ficha: Golpes da Sombra (`shade_blows`)

> Status: 1ª versão jogada em 2026-12-25 (varrida e mergulho aprovados; mordida, garra, grito e espinhos reprovados);
> 2ª versão instalada no mesmo dia, sem teste no jogo | R5 parte 2, efeito 10 de docs/CAMPEAO_REFORMA.md
> Aprovação delegada: o usuário pediu a finalização inteira; as decisões e o porquê estão no fim.
> 2026-12-26: o aviso do talho virou a sombra da espada erguida (`shade_cleave_shadow`, `shade_cleave_draw`), e o rastro e o acerto dele são `shade_slash` e `shade_gash`, de `champion_steel`.

## Conceito
- **Uma frase:** a sombra dela chega antes dela.
- **Quem:** a sombra do Campeão (`champion_shade`), nas fases 2 e 3, e o Eco dele (a sombra repete o golpe com atraso).
- **Papel em combate:** dizer **onde** o golpe vai cair e **quando**. Golpe que varre o chão (talho, varrida, mergulho, Eco) avisa
  no chão, no alcance e no arco de verdade. Golpe que vem do corpo (mordida, garra) avisa **no corpo e em você**: um fio preso ao seu
  peito. O grito enche o ar. E todos avisam na beirada da tela quando ela está fora da vista.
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
| Mordida (`memory_bite`) | nada. 7: a goela puxa o ar, e fiapos claros da **sua** cabeça vão para dentro dela | o elmo racha em mandíbula, o pescoço estica, a boca abre maior que a cabeça; no 18 recua, no 19 o corpo inteiro é um borrão esticado até você | **20** os dentes fecham dentro da sua vista e a mandíbula bate; a lembrança mordida volta para ela |
| Garra (`claw_pull`) | nada. 2: dois fios saem das pontas dos dedos e se prendem ao seu peito, frouxos | 11: os fios ficam **tesos**: é a hora de sair; 12: os dedos esticam até você | **14** os dedos de tinta fecham em você e recolhem para a mão, na direção do puxão |
| Grito (`shade_scream`) | 2: o chão treme em anéis de som até o limite de 4,2 blocos, com a linha clara na borda | ela engole o próprio grito de trás para a frente e se dobra; no 16 a cabeça vira boca | **17** ondas tortas saem da goela, o ar e o chão vão junto |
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
- **O que sai do chão é braço de tinta** (`art/forge/fx/skills/_ink.py`): tubo de verdade, que nasce do chão, se curva, vira e tem
  casca e fio claro na silhueta (`rim`). Nunca cone nem espinho de folha chapada: em qualquer ângulo aquilo lia como papel recortado.
- **Texturas novas:** `art/forge/fx/skills/_shade_blows_tex.py` (línguas, anéis de som, dentes na tela, farrapos, talho, limites,
  rachas) e as de `_ink.py` (casca, onda, lembrança, beirada da tela).

## Som
Dezessete eventos próprios (`shade_creep`, `shade_cleave_fall`, `shade_bite_gape`, `shade_bite_snap`, `shade_bite_take`,
`shade_thread`, `shade_snatch`, `shade_inhale`, `shade_burst`, `shade_cry`,
`shade_lash`, `shade_dive`, `shade_echo_mark`, `shade_echo_fall`, `shade_crack`, `shade_limp`, `shade_unfurl`), em camadas de
gravação CC0 (`art/forge/sound/receitas/shade_blows.py`): pano pesado arrastado na pedra, vidro, vento, corda. O aviso fica entre
−22 e −24 LUFS e o acerto entre −11 e −14. A **voz** dela é da reforma dos sons (`mob_champion_shade_*`) e toca por cima, **menos na
mordida, na garra e no grito**: os seis golpes usavam o mesmo sussurro de aviso (`champion_whisper`) e por isso soavam iguais.
Agora cada um se anuncia com o que ele é: a goela que abre e engasga, o fio que range, o grito engolido de trás para a frente.
- **Mordida:** mordidas de verdade gravadas, inteiras, sem estalo por cima (cama de estalo vira "algo quebrando").
- **Grito:** gritos humanos gravados, desafinados entre si, com um tremor de 43 e 57 Hz e o final rasgado. Sem pedra, sem vidro e
  sem grave de bicho: a v1 era vento e estilhaço, e soava "um tijolo quebrando". Conferido com `forge.sound.juiz`: a v1 saía como
  estouro e tiro; esta sai como grito em primeiro lugar.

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
- **parecer do jogo (2026-12-25):** aviso de chão em golpe de boca e de mão não faz sentido → saiu; no lugar, o fio preso ao alvo e a
  deformação do corpo;
- cones negros em pé (despertar, mordida, coroa da possessão) liam como espinho de papel → braços de tinta;
- a mordida sem quadro torto lia como cabeçada → um quadro borrado de 1 tick (pescoço, mandíbula e corpo esticados até o alvo), como nas
  lutas de anime: parado ele é feio, em movimento é o que dá a velocidade.
