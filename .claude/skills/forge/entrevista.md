# Entrevista do /forge

Objetivo: sair com o conceito decidido em poucos minutos, sem interrogatório. Use a ferramenta de
perguntas de múltipla escolha (até 4 perguntas por vez, 2–4 opções cada; o usuário sempre pode
responder livre). Pule o que a descrição inicial do usuário já respondeu. Quando você tiver uma
recomendação, ela é a primeira opção.

## Rodada 1 — Fundação

1. **Papel:** comum (aparece muito, morre rápido) · elite (mais forte, aparece em grupo ou sozinho) ·
   mini-boss (guarda um lugar) · boss (luta marcante, aparece uma vez).
2. **Impressão no jogador:** medo/inquietação · ameaça pesada (tanque) · urgência (rápido, caçador) ·
   maravilha/estranhamento · incômodo (enxame, irritante).
3. **Plano de corpo:** bípede · quadrúpede · muitas patas · serpente/rastejante · flutuante/voador ·
   amorfo.
4. **Tamanho:** menor que o jogador · do tamanho do jogador · 2–3 blocos · gigante (4+).

## Rodada 2 — Mundo

Monte as opções a partir do GDD (regiões, naturezas) e do bestiário (o que já vive em cada lugar).

1. **Onde vive:** as 2–3 regiões que combinam com o que já foi dito, mais "outra".
2. **Natureza** (GDD §9.1): sugira a que o conceito pede e explique em meia frase; o usuário confirma.
   Lembre as regras de lore (Imutável só Sagrado; Mácula só Corrompido/Abissal).
3. **Tem lore?** sim, com gancho (pergunte qual) · não, é só um monstro.
4. **Referência:** vai mandar imagem (peça o caminho do arquivo e olhe a imagem) · só texto ·
   nenhuma (você propõe).

## Rodada 3 — Combate e movimento

1. **Golpe assinatura:** proponha 2–3 a partir do conceito e do corpo (mordida que agarra, pancada
   no chão, investida, cuspe, varrida de cauda...).
2. **Como avisa que vai atacar** (telegrafia, GDD de combate): postura (empina, recua), som,
   partícula, marca no chão. Mob forte e boss sempre telegrafam.
3. **Locomoção:** só anda · anda e corre/galopa · voa/flutua · rasteja.
4. **Habilidade especial:** liste as que já existem em `MobAbilities` (hoje: `ground_slam`,
   `war_cry`, `frost_howl` — confira no código) · nenhuma · "outra" (avise que habilidade nova é Java
   e o usuário compila).

Para elite e boss, pergunte também: **quantos ataques** e se há **fases** (muda de comportamento com
a vida baixa).

## Proposta

Depois das rodadas, apresente **2 ou 3 variações** do conceito, cada uma com:
- nome e id sugeridos;
- uma frase de conceito;
- silhueta em uma linha (o que se reconhece de longe);
- ponto focal (para onde o olho vai);
- golpe assinatura e telegrafia;
- uma ideia de cor (rampas da casa e a derivação: "Terra dessaturada para o couro, fendas em
  Chama").

As variações têm que ser **diferentes de verdade** (silhueta ou papel no combate), não a mesma ideia
com outra cor. O usuário escolhe uma, mistura ou pede outra rodada. Então siga para a ficha.
