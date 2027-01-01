# Persiana de Ripa (`river_shutter`)

**Ideia:** folha de janela aberta contra a parede, tinta verde-água fosca e gasta, dobradiça de couro. Um foco: a ripa
que falta e a que ficou pendurada.

**Uso:** ao lado de janela de 1 ou 2 blocos de altura.

**Estados:** `face=wall`, `facing`, `look`. "Esquerda" é a folha à esquerda da janela, de quem olha.

| look | folha |
|---|---|
| 0 / 1 | esquerda / direita, 1 bloco |
| 2 + 3 | esquerda, 2 blocos (baixo + cima) |
| 4 + 5 | direita, 2 blocos (baixo + cima) |
| 6 / 7 | esquerda / direita entreaberta (45 graus), 1 bloco |

Sem água.

## Decisões

- `shape` com `looks`, porque é o único tipo que permite escolher o lado. Nenhum tipo junta direção e emenda vertical,
  então a folha de 2 blocos são dois desenhos que casam na travessa do meio.
- As ripas não inclinam (um eixo de rotação só): o relevo delas é pintado e desencontrado.

## Limites conhecidos

- Ao pôr, o desenho sai sorteado pela posição: a construção precisa gravar o `look`; à mão, clicar de mão vazia no
  criativo até o certo.
- A entreaberta só existe com 1 bloco de altura.
