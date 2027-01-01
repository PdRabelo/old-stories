# Ficha: Rede de Pesca (`fishing_net`)

> Status: feita em 2027-01-01, exportada só para ensaio. Aguarda o olhar no jogo.

**Pedido.** Rede de casca de salgueiro com boias de cortiça e pesos de barro (MESA_BLOCOS_LOTES).

**Conceito.** A rede posta a secar na parede ou entre estacas, caindo em barriga.

**Tipo.** `connected` de parede: `part` single, left, middle, right; três variantes (inteira, rasgada, remendada com uma
erva do rio presa), pesos 4, 2, 2. Pintura em `_net.py`, a mesma da Rede Amontoada.

**Decisões.**
- Três panos de carta com inclinações diferentes, para a barriga sair da parede.
- Malha com buraco de verdade; o fio ondula e o losango estica para baixo. Tudo periódico em 16 px, para emendar.
- Barra em festão, um arco por bloco.

**Limites.** Só emenda na horizontal (é o que o `connected` faz): empilhadas, as redes se sobrepõem em camadas. A barra
desce uns 7 px para o bloco de baixo. Entre estacas funciona com bloco cheio ou tora; em cerca sobra um vão. Em parede de
tábua o contraste é baixo e à noite vira silhueta.

**Substitui.** Nada: é peça nova.
