# Ficha: Mexilhão do Rio (`river_clam`)

**Ideia.** Concha escura de anéis que se abre e mostra o nácar; num desenho há uma pérola verde-água.
**Tipo.** `shape`, face `floor`, `waterlog`, sem colisão, `looks`: 0 entreaberto com pérola, 1 fechado com lodo, 2 cacho de
quatro, 3 valva solta, 4 par aberto.
**Decisões.** Luz 4 no bloco inteiro (pedido); só a pérola brilha. Valvas em tiras de 1 px, para a borda sair redonda.
**Limites.** A luz 4 vale também para os desenhos sem pérola (o motor só tem `light` por bloco). O cacho é o que menos lê.
