# Floreira de Janela (`window_flower_box`)

**Ideia:** caixa de tábua presa sob a janela, transbordando. Um foco: o ramo que pende na frente.

**Uso:** na parede, no bloco da janela (a caixa fica no peitoril; mão-francesa e ramos descem para o bloco de baixo).
Substitui os vasos soltos em cima de alçapão.

**Estados:** `facing`, `part=single|left|middle|right` (o jogo resolve pelos vizinhos). Sem água.

## Decisões

- `connected` apoiado na parede: emenda com a vizinha e só tem mão-francesa nas pontas.
- Três plantios sorteados pela posição, pesos 3:2:2: florida (branco, rosado, azul-lavanda), folhagem e samambaia, ervas
  (cebolinha, sálvia, alecrim, salsa, tomilho).
- As flores são chapas presas em apoios invisíveis (visíveis, viravam cruzes escuras na frente delas).

## Limites conhecidos

- O plantio não se escolhe: `looks` não existe em `connected`.
- De 76 a 96 elementos por modelo.
- Em janela rente ao chão, mão-francesa e ramos entram no piso.
