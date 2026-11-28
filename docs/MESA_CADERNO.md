# Projeto Mesa: caderno de obras

> Toda construção feita entra aqui, com o que a torna ela mesma. Serve para duas coisas: não repetir (antes de
> desenhar uma casa nova, ler o caderno) e fazer o brainstorm em linguagem natural antes de qualquer código. O
> código das construções está em `worldgen/vitrines/campina/construcoes/`; o kit, em [`MESA_OBRA.md`](MESA_OBRA.md).

## Como uma obra nasce

1. **Conversa e ficha, em texto:** quem mora, o que faz, o objeto assinatura, onde fica (plano, encosta, beira
   d'água), e uma frase de silhueta: como ela se lê **de cima**, que é a vista do mapa ("uma cruz torta", "um
   asterisco de empenas", "uma torre magra com chapéu largo").
2. **Conferir o caderno:** a frase de silhueta e o telhado não podem repetir os de outra obra do mesmo lugar.
3. **Só então o arquivo.** O kit assenta; quem decide a forma é a ficha.

## Regra do kit (o que o código pode e não pode decidir)

- **Pode:** o ofício. Como assentar telha numa forma dada, onde vai escada de canto, como a fundação desce até o
  chão, como o contorno segue a borda, como o musgo se espalha.
- **Não pode:** a forma, a planta, o perfil do telhado, a quantidade, o lugar. Isso é escrito à mão em cada
  arquivo, a partir da ficha. Não existe "gerar uma casa", só "assentar a casa que foi desenhada".
- **Sinal de alarme:** se duas obras saem parecidas sem ninguém ter decidido isso, o kit está decidindo demais.

## Obras

### Ferraria (bancada do E2) · prova de conceito

- **Ficha:** ferreiro mora em cima da loja; oficina numa ala de pedra um degrau abaixo, aberta para o terreiro.
  Assinatura: o braseiro aceso visto do terreiro e a placa pendurada na quina.
- **Silhueta de cima:** uma cruz torta. Casa com empena para a rua; a ala entra pela água leste (rincão); trapeira
  na água oeste; telheiro de lenha encostado a oeste; chaminé alta com coroa.
- **Telhado:** sino com pontas levantadas, tijolo, contorno de pedra em toda borda.
- **Encaixe:** encosta caindo para sul e leste. Corta o morro atrás (beco com arrimo), soco à mostra na frente,
  oficina um degrau abaixo, terreiro em patamar com arrimo e escada.
- **Nota:** v1 (caixa com V, num platô) 6-7. v2: 8 de longe; de perto, madeira da forja e pontas soltas ([`MESA_INSPETOR.md`](MESA_INSPETOR.md)). v3 (2026-11-27): inspetor limpo; estrutura de tora, escada que alcança o sobrado, telheiro com forro, pontas apoiadas; aguarda o olhar do usuário.
- **Não repetir no mesmo lugar:** cruz com ala de oficina; telhado em sino com contorno de pedra.

### Taverna (bancada do E2) · a segunda casa não pode ser a primeira

- **Ficha:** a taverneira serve no salão e aluga os quartos de cima; o filho faz a cerveja na ala da cervejaria.
  Adega sob o salão. Assinatura: o caramanchão de lúpulo no pátio, com mesas debaixo, e a torre redonda da escada
  com chapéu de ardósia, que se vê da estrada.
- **Silhueta de cima:** um L deitado abraçando o pátio, com um círculo na dobra. O salão põe o lado comprido para a
  estrada (a ferraria põe a empena); a ponta leste vira cumeeira cruzada; a ala da cervejaria desce para a estrada.
- **Telhado:** quatro águas de madeira escura com beiral comprido (perfil 1-1-2-2-3) e cantos levantados; cumeeira
  cruzada na ponta leste; contorno de pedra rústica só no beiral e nas empenas; cone de ardósia à parte (no mesmo
  telhado ele descia em parede preta até o vizinho); alpendre de carvalho claro em uma água.
- **Encaixe:** frente plana (estrada, pátio); os fundos caem. A adega aproveita a queda: soco de pedra à mostra e
  porta da adega num terraço cortado no barranco.
- **Passadas:** v0 com a torre virando obelisco preto (cone fundido aos outros telhados) e duas chaminés que
  liam como torres gêmeas; v1 com o cone separado, a torre mais alta que a cumeeira, a chaminé da caldeira saindo
  pela cumeeira da ala e a cumeeira cruzada quebrando o telhadão; v2 sem contorno nos espigões (serrilhava).
- **Nota:** v1: 8 de longe; de perto não fecha (ver [`MESA_INSPETOR.md`](MESA_INSPETOR.md)). v2 (2026-11-27): inspetor limpo; andar de cima refeito como corredor + 3 quartos fechados, torre atravessando o telhado, escadas que alcançam os andares; aguarda o olhar do usuário.
- **Não repetir no mesmo lugar:** L com torre redonda no cotovelo; caramanchão de lúpulo; quatro águas com cumeeira
  cruzada.

