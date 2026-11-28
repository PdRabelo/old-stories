# Ficha: Balcão do bar (`bar_counter`)

> Status: aprovada e forma aprovada em 2026-11-28 | instalado em 2026-11-28 | aguarda teste no jogo (Java do canto sem compilar)

## Conceito
- **Uma frase:** balcão de marcenaria em castanho escuro encerado, com tampo grosso polido pelo uso, frente de
  almofadas e barra de latão para o pé; emenda em fileira e faz canto em L.
- **O que é e para que serve:** é onde fica o taverneiro. Decora e separa o freguês da prateleira e dos barris.
  Não senta (quem senta usa a `bar_stool` encostada nele).
- **De quem é e de onde vem:** da taverneira da Campina. É a peça mais cara da casa, feita por um marceneiro da
  vila; o latão é o único luxo.
- **Investimento (em palavras):** caprichado: molduras com sombra, latão, tampo lustrado. Com uso à mostra, sem
  entalhe de nobre.
- **Referências:** `VITRINE_1_BLOCOS.md` 3.2; `bar_stool` (a banqueta que vai na frente), `tavern_table`
  (emenda), `wooden_railing` (piso de qualidade: emenda sem costura, poste só nas pontas).

## Como é visto no jogo
- **Onde e de que distância:** dentro da taverna, a 3 a 10 blocos, de frente e de 3/4, em fileira de 6 (a da
  construção) ou em L. O taverneiro olha por cima dele; o jogador vê o tampo de cima.
- **Perspectivas que importam:** frente a 6 blocos, 3/4 mostrando tampo e ponta, o lado de trás, o canto por fora
  e por dentro, luz baixa de taverna, com banquetas na frente.

## Forma
- **Tipo da forja:** `connected` com canto (**novo**: peças de canto externo e interno; pede Java).
- **Silhueta escolhida:** frente "Almofadas": tampo saliente, uma almofada rebaixada em moldura por bloco, barra
  de latão correndo na altura do pé, rodapé recuado. Pilastra grossa só nas pontas.
- **Ponto focal:** a borda polida do tampo (a linha mais clara, contínua pela fileira inteira) e, abaixo, o fio
  de latão. Todo o resto fica um a dois tons mais calmo.
- **Onde vai o detalhe:** (1) tampo: tábuas ao comprido, borda gasta clara, uma ou outra marca de caneca;
  (2) moldura da almofada, com luz em cima e sombra funda embaixo; (3) barra de latão e os suportes.
- **Tamanho:** bloco cheio de altura (16 px); tampo de 2 a 2,5 px que vai até a borda do bloco; o corpo recua
  para dar sombra e espaço ao pé.

### Partes da conexão
| Parte | O que tem |
|---|---|
| `single` | as duas pilastras |
| `left` / `right` | pilastra só na ponta livre |
| `middle` | sem pilastra; tampo, almofada, barra e rodapé até as bordas, sem costura |
| canto externo | frente nas duas faces de fora (quem dobra a quina é o freguês); pilastra na quina; a barra de latão dá a volta |
| canto interno | frente nas duas faces de dentro; tampo em L contínuo; a barra de latão se encontra na quina |

- **Trás (lado do taverneiro):** uma prateleira aberta em sombra sob o tampo, com divisória e pouca coisa dentro
  (três arranjos sorteados por posição, nada chamativo).
- **Emenda:** o jogo escolhe a peça pelos vizinhos, como faz com a escada: o canto aparece sozinho quando a
  fileira dobra.
- **Luz:** nenhuma. **Colisão:** sólida. **Sentar:** não.

## Cor e material
- **Materiais:** madeira castanha escura avermelhada (nogueira encerada) em tudo; latão (`BRASS`) na barra e nos
  suportes.
- **Rampas:** rampa nova de nogueira (marrom avermelhado, do quase preto ao castanho médio); o tampo e a borda
  sobem um tom para ler com luz baixa.
- **Brilho:** nenhum.
- **Animação:** nenhuma.
- **Evitar:** madeira clara ou alaranjada; virar um bloco liso com desenho pintado (a almofada tem relevo de
  verdade); latão novo e amarelo demais; coisas soltas no tampo (são do `table_setting`); detalhe marcante que se
  repita bloco a bloco.

## Regras de jogo
- Decorativo (mundo imutável).

## Lang
- pt-br: Balcão do bar · en: Bar counter

## Teste no jogo
`/give @s oldstories:bar_counter`; fileira de 1, 2, 4 e 6; L virando para os dois lados, por fora e por dentro;
quebrar e repor uma peça no meio e no canto (a emenda tem que se refazer); duas fileiras de costas uma para a
outra (não podem emendar); banquetas na frente; colisão e contorno; de dia e de noite; a 4, 8 e 16 blocos.
