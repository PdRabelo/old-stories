# Uma passagem por vez

> A volta comum, de um agente só, é a do [método do lugar](LUGAR_METODO.md). Este ciclo, com papéis e crítico cego, custa mais: use-o quando a
> dúvida for de gosto e a folha de fotos não decidir.

A direção começa com uma pergunta sobre a experiência. No Vau, quando o jogador sai da curandeira, o que o faz querer atravessar a água até aquela árvore em particular?

O [método do mundo](MUNDO_METODO.md#9-trabalho-em-paralelo) continua responsável pelas aprovações. O ciclo organiza o trabalho dentro de uma passagem e guarda as evidências. Para retomar o estudo externo do Vau na raiz do projeto, rode `.\mesa.cmd ciclo vau --serie arco --tarefa`. O painel de direção da Mesa também mostra a vez e a próxima ação.

## Quem decide o quê

| Papel | Decisão | O que entrega ao próximo |
|---|---|---|
| Diretor de arte, exercido pelo coordenador | Qual imagem fica na memória, qual caminho a revela e onde o jogador age. Decide conflitos entre os ofícios. | Intenção, referências, recorte, restrições e uma hipótese verificável. Depois reúne a obra, caminha, confere as falhas e decide o que revisar. |
| Escultor de terreno | Onde o relevo esconde, enquadra e permite atravessar. | Perfil, cotas, margem, luz de saída e área onde a obra pode se apoiar. |
| Arquiteto | Como o lugar é usado e como se liga ao chão. | Acesso, apoio, destino visível e volumes a manter livres para o corpo, a água e as plantas. |
| Paisagista | Como a região se reconhece pela silhueta, porte, distribuição, cor e luz. | Massas e intervalos, caminho desobstruído e detalhes que se descobrem de perto. Se faltar uma forma, descreve para a Forja onde ela aparece e o que precisa fazer. |
| Crítico independente | O que leu nas imagens sem conhecer a solução pretendida. | Escolha, vista decisiva, motivo e perda ou dúvida. Sem editar o mundo. |

**No Vau**, o salgueiro orienta o esboço desde o início. Antes de esculpir, o diretor combina com o paisagista o volume do braço e o vão sob ele. O escultor deixa a margem, o arquiteto reserva o piso e o paisagista fecha a composição. Se o nenúfar cobrir a escada, o diretor verifica a reserva do cais. Se o piso já nasceu submerso, devolve ao arquiteto. Se uma folha ocupou a reserva depois, devolve ao paisagista. Os dois casos terminam com a mesma caminhada de verificação.

**Em outro lugar**, copiar a [ficha de direção](../worldgen/avaliacoes/campina/direcao/vau.yaml) ao lado das [fichas de avaliação](MESA_ARTE.md), em `worldgen/avaliacoes/<vitrine>/direcao/<lugar>.yaml`. Incluir somente os ofícios necessários em `autores`, em ordem de edição. Uma gruta sem construções pode ter apenas escultor e paisagista. Uma cidade sobre uma barragem pode começar pelo arquiteto para determinar as cotas do vertedouro. O primeiro esboço instalado serve como referência para lugar inédito.

## Roteiro do coordenador

A Mesa não inicia agentes. O coordenador lê `--tarefa`, entrega esse pedido ao responsável e registra o resultado após conferir a obra. Pode assumir ofícios em sequência. Não enviar o histórico da conversa ao crítico. A saída completa de `--json` é da direção e contém o gabarito.

### 1. Começar por fora do jogo

O identificador é o de uma ficha. Pode ser uma encosta, passagem subterrânea, floresta, monumento ou estrada sem assentamento. Para o Olho bastam a ficha artística e uma montagem com vegetação e marcas. As câmeras vêm de `vistas`. Só é preciso informar `fotos` para trabalhar com o cliente. O cadastro de uma vila e o censo não entram no cálculo.

Em cada região, use o mesmo nome de ficha nos subcomandos. Por exemplo, estes comandos montam e desenham a referência da passagem sem abrir o jogo. Para continuar uma série já iniciada, consulte a tarefa pendente.

```powershell
.\mesa.cmd --vitrine campina terreno --sem-imagens --sem-regiao
.\mesa.cmd avaliar vau --externa --guardar olho_inicial
.\mesa.cmd ciclo vau --serie olho --base olho_inicial
.\mesa.cmd ciclo vau --serie olho --fixar --nota "<hipótese depois de olhar as imagens>"
.\mesa.cmd ciclo vau --serie olho --tarefa
```

O Olho usa os modelos e texturas locais, com recorte calculado pelas vistas e pelas caixas técnicas. Ajuste a área e acrescente vistas em `avaliacoes/<vitrine>/olho/<lugar>.yaml` quando necessário. [Exemplo de dia e noite](../worldgen/avaliacoes/campina/olho/vau.yaml). As quatro coordenadas do recorte são X e Z mínimos e máximos, com fim exclusivo. Deixe margem suficiente para o fundo e os troncos das árvores vizinhas. Cortar uma copa na borda pode dar a impressão de folhas suspensas.

Entre uma leitura e outra, trabalhe com `mesa avaliar <lugar> --rascunho [vista ...]` (cerca de 30 segundos) e só remonte quando a forma convencer. As luzes invisíveis das copas contam na noite do Olho desde 31/12/2026. Leituras noturnas mais antigas saíam escuras demais e não servem de base.

As etapas de entrega e crítica abaixo são iguais nas duas fontes. Para o Olho, acrescente `--serie olho` a cada comando de ciclo. Após as mudanças, repita a montagem e use `mesa avaliar vau --externa --guardar pente_final --comparar olho_inicial --exigir`. Registre a candidata com esse novo nome e descreva o que foi verificado na montagem. O painel oferece **Comparar vistas** quando houver um par pronto. O arquivo local `volta_N/comparar.html` abre diretamente, sem servidor. O crítico recebe somente a subpasta `critica`.

A conclusão externa fica em `estudo`. Depois de instalar o pacote, `mesa avaliar <lugar> --motor --exigir` confere os blocos que o motor gera, ainda sem cliente. O chão simplificado do Olho pode omitir materiais das paredes, decoração do motor, retoques manuais e detalhes das cavernas. As luzes são aproximadas. As verificações de piso, travessia e pertences usam os blocos visíveis da montagem. O teste em jogo continua útil para colisão, movimento, clima e iluminação final. Nunca misture render externo e captura do cliente no mesmo par.

### O que a primeira volta completa ensinou

Vau, 31/12/2026. Duas séries, `pente` e `arco`, cada uma com um crítico novo que só recebeu as imagens.

- **O crítico viu o que o número não via.** A primeira candidata passava em toda a parte técnica e o marco ocupava 28% da entrada. O crítico a escolheu e disse, sem saber de nada, que o galho florido parecia **outra árvore**, uma "lagarta" atravessada na frente do salgueiro. Nenhuma medida apontava isso.
- **Vista feia também é prova.** A câmera do alto, onde o jogador quase nunca está, mostrou a fila de tufos iguais. Toda ficha ganha uma vista de cima e uma de lado, além das de quem anda.
- **Devolver pode virar série nova.** Se a correção muda a ficha (o caminho por baixo do arco entrou na segunda), abra outra série com outra base. A anterior fica como registro.
- **Peça ao crítico a posição na tela e as três correções em ordem.** "Está estranho" não se conserta. "Tora solta em 835, 323" se conserta em um minuto. Copie a pasta `critica` para um caminho neutro: o nome da pasta também conta a história.
- **A tarefa seguinte do autor é a ferramenta.** Toras ligadas só pela quina, raiz deitada em cima da folha e florada sem transição foram consertadas no gerador, para todas as árvores, não no Vau.

### Alternativa para validação no jogo

O exemplo usa a Campina. Em outra região, passe `--vitrine <id>` antes de cada subcomando. Consulte o estado antes de começar. Uma série iniciada continua no ponto onde parou.

```powershell
.\mesa.cmd --vitrine campina validar
.\mesa.cmd ciclo vau
.\mesa.cmd avaliar vau --guardar arte_inicial
.\mesa.cmd ciclo vau --base arte_inicial
.\mesa.cmd --vitrine campina foto --fonte save vau_primeira_imagem vau_remanso vau_achados vau_noite
.\mesa.cmd ciclo vau --fixar --nota "Separar as copas pelo vão de água sem apagar a trilha luminosa."
.\mesa.cmd ciclo vau --tarefa
```

Se a leitura já existe e o save continua igual, reutilize-a com `--base`. A base pode conter defeitos. O fotógrafo abre o cliente numa cópia. Confira as fotos antes de fixar. A ordem dos pares vem de `fotos` na ficha de arte. As posições relativas ao solo acompanham o novo chão. Confira também a altura aparente do olho.

### 2. Trabalhar e integrar

- Cada autor lê as entregas anteriores e deixa explícitos a mudança, a evidência, o espaço reservado ao próximo e a dúvida. Trabalha na montagem com as [checagens do ofício](MUNDO_METODO.md#71-quando-usar-cada-uma). A prévia serve para corrigir antes de gastar uma volta.
- O diretor integra, confere os contatos e registra `mesa ciclo vau --entregar escultor --nota "<registro real>"`. Consultar `--tarefa` novamente. Repetir com o papel indicado. Somente o coordenador escreve no caderno da série.
- Com a candidata instalada e os chunks completos, refazer o percurso a pé nos dois sentidos. No Vau, descer da curandeira, testar o acesso à lanterna e o salto Norte–Praça, procurar os pertences e voltar pela trilha seca. As quatro fotos gerais não cobrem todo o cais. Registrar o teste e guardar vistas de detalhe à parte.
- Rodar `mesa avaliar vau --comparar arte_inicial --guardar volta_um --exigir`. Se houver falha, corrigir antes da submissão ou registrar a tentativa bloqueada para devolução. Com a integridade em dia, refazer as fotos com o mesmo comando da base. Registrar `mesa ciclo vau --candidata volta_um --nota "<percurso, resultado e dúvida>"`. Usar outro nome de leitura em cada volta.

### 3. Decidir com evidência

1. Uma falha técnica dispensa a comparação visual e impede a conclusão. Um aviso artístico pede inspeção. A Mesa só verifica o que está nas fichas. Quando o lugar só tem ficha artística, a conferência técnica fica a cargo do diretor.
2. Na fase de crítica, `--tarefa` indica apenas o pacote a entregar a um leitor novo. Enviar exclusivamente a pasta `critica`. As letras são sorteadas uma vez por volta e mantidas durante o percurso. A referência é sempre a base fixada. Cada versão tem o mesmo conjunto de câmeras. O crítico pode empatar.
3. Registrar `mesa ciclo vau --parecer A --nota "<vista, evidência e perda>"` com a escolha recebida, que pode ser `A`, `B` ou `empate`. Só depois confrontar o parecer com `estado.voltas[-1].diferencas` em `--json`. Investigar o que a imagem mostrou e se os números ajudaram.
4. Se necessário, usar `mesa ciclo vau --devolver paisagista --nota "<problema, vista e efeito esperado>"` com o ofício responsável. Só ele volta à fila. O diretor repete a integração completa. Empate ou vitória da base exigem revisão. Se a candidata vencer, o diretor ainda pode devolver ou usar `--concluir --nota "<ganho, perda aceita e lição sobre a métrica>"`. Uma terceira tentativa sem acordo leva o impasse ao usuário.

## O que fica registrado

As fichas fazem parte do projeto. O caderno e as imagens ficam na máquina do coordenador em `worldgen/out/avaliacoes/<vitrine>/<lugar>/ciclos/<serie>/`. Leve a pasta com as leituras para continuar em outra máquina. A série padrão chama-se `principal`. Para outra intervenção, use `--serie <nome>` em todos os comandos de ciclo. Preserve a série anterior se a intenção, a ficha ou a câmera mudar.

O programa verifica a revisão do pacote, a ficha, a origem das fotos, os avisos de chunks ausentes, a assinatura da câmera e resolução, a data e os bytes do PNG. Uma edição manual no save pode conservar a revisão. Mantenha o mundo parado entre a leitura e as fotos. As notas registram observações humanas ou do agente. A ferramenta não comprova a caminhada, a independência do leitor nem a qualidade artística por conta própria.
