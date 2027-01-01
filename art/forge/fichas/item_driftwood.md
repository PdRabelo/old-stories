# Galho do Rio (`driftwood`)

**Ideia:** madeira grande que desceu o rio e encalhou, lavada até ficar prateada.
**Uso:** margem e praia de seixo. `shape` de chão, sem colisão, quatro `look`: 0 galho com forquilha e uma ponta enfiada
na lama, 1 toco deitado com as raízes para cima, 2 dois galhos cruzados com capim preso, 3 tábua de barco quebrada com
prego e resto de corda.
**Estados:** `face=floor`, `facing`, `look=0..3`.

**Decisões:** curvas em trechos curtos que mudam de rumo e afinam (`_margem.Galho`); o tronco grosso é em quatro camadas,
para a quina sumir. Rampa prata própria (parente de `WET_WOOD`, mais clara e fria). Corda em dois cordões (`_margem.corda`),
porque a `cord_paint` virava xadrez em trechos deitados.

**Limites:** passa do bloco em até uns 8 px para cada lado e não tem colisão: deixar vizinhos livres. Substitui: nada.
