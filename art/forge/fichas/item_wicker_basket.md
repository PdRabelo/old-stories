# Cesto de Vime (`wicker_basket`)

**Ideia:** o cesto de todo dia da margem. Um foco: a boca, com a trança grossa.

**Uso:** chão de casa, banca e beira d'água. Substitui a composteira.

**Estados:** `face` (todas desenham o chão), `facing`, `look` (0 fundo e vazio, 1 raso com ervas, 2 peixe, 3 roupa
torcida, 4 tombado com raízes, 5 dois em um; 6 e 7 repetem). Sem água.

## Decisões

- Trama em relevo: 16 lados, vara chata que passa por fora de uma estaca e por dentro da outra, subindo e descendo meio
  pixel; uma fiada mais escura.
- Os desenhos mudam a forma (fundo, raso, tombado, encaixado), não só o recheio.
- Sem colisão; contorno em volta da peça.

## Limites conhecidos

- De 85 a 117 elementos por modelo: é o bloco mais pesado para espalhar em quantidade.
- O "dois em um" é o desenho mais fraco: de longe pode ler como potes empilhados.
- Quem põe não escolhe o desenho (sorteio pela posição; clique de mão vazia no criativo troca).
