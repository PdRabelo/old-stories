# Ficha: Telhado de Musgo (`moss_roof`)

> Feito em 2027-01-01, sem parada de aprovação (pedido do usuário). Instalado só em ensaio; falta o veredito no jogo.

- **Ideia:** cada fiada é uma fileira de almofadas de musgo que descem a água como escamas moles; o musgo cobre a tábua,
  que aparece só em frestas curtas debaixo da borda.
- **Uso:** a cobertura do Vau. Substitui `moss_block` + tapete de musgo.
- **Tipo:** `cube_all`, `roof`, família laje e escada (a cumeeira sai junto). 4 variantes, pesos 9/8/6/1; a rara tem
  quatro florzinhas.
- **Decisões:**
  - almofadas lado a lado, de larguras e alturas diferentes, em três tons vizinhos, com a luz no alto de cada uma;
  - o beiral é a própria barriga em sombra verde-escura, ondulada;
  - duas ou três frestas por bloco (2 a 4 px), largas e baixas, com o degrau de um lado só;
  - verde frio (claridade 42, agitação 6; `moss_block` é 44, mais amarelo);
  - sem luz. Som de grama: a forja não tem som de musgo.
- **Descartado no caminho:** colunas com lado escuro (sebe), barrigas penduradas sem topo (franja de capim), almofadas
  ovais sobrepostas (camuflagem), linha de tábua no beiral (tracejado de caneta) e fresta em ponta (furo).
- **Limites conhecidos:** a cor média fica perto da do `moss_block`; quem separa é o desenho. De longe as fiadas são
  mais discretas que as da palha.
