# Espuma do Rio (`river_foam`)

**Ideia:** bolha é anel; a espuma é uma renda de anéis encostados com a água aparecendo dentro e entre eles.
**Uso:** no pé da queda, encostada em pedra, margem e palafita. `shape` de chão com `on_water`, sem colisão.
**Estados:** `face=floor`, `facing`, `look=0..6`: 0 mancha redonda; 1 meia mancha, encostada no lado OPOSTO ao
`facing`; 2 quina (com `facing=north`, o canto sudeste); 3 riscos na corrente, que anda para o `facing`; 4 bolhas soltas;
5 rendada que emenda (mesmo `facing` nos vizinhos); 6 monte de 3 a 5 px.

**Decisões:** k=2 (em k=1 os anéis viravam mancha). 8 quadros de 9 ticks: cada bolha roda num círculo pequeno e
respira. Lâmina em y -1,7 (a água fonte fica em -1,78). Nada acende.

**Limites:** só visto na prévia da forja. A ficha-imagem padrão sai quase vazia (a peça fica abaixo do piso de teste):
julgar sobre água. A 5 sozinha lê quadrada; use várias. O monte é baixo e de lado lê como tufo achatado. Em água
corrente, mais baixa que a fonte, fica no ar.
