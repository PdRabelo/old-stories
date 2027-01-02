# Canoa Emborcada (`upturned_canoe`)

**Ideia:** a canoa velha de boca para baixo, à espera de breu. De longe se vê o dorso claro com as costuras escuras.
**Uso:** rancho das canoas, margem, quintal. `face="floor"`, com colisão.
**Estados:** uma peça por bloco ao longo do eixo: `look` 0 proa, 1 meio, 2 meio com a tábua nova, 3 meio furado, 4 popa.
Sete blocos: proa (`facing` norte), 1, 2, 3, popa (`facing` sul).

**Decisões:** o casco é o da `river_canoe` virado, então as duas têm o mesmo tamanho lado a lado.
**Limites:** passa do bloco dos dois lados (28 px de boca): deixe um bloco livre. Não é assento nem se entra embaixo.
