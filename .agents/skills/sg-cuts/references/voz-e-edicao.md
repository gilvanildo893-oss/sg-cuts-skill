# Voz e direção visual

## Vozes do canal

| Quadro | Amostra aprovada | Referência de condicionamento | Fluxo local testado |
| --- | --- | --- | --- |
| Mundo Hoje | [Teste 2 local V3](../assets/vozes/mundo-hoje-local-v3.wav) | [Teste 2 original](../assets/vozes/mundo-hoje-referencia.mp3) | Qwen3-TTS 12Hz 0.6B Base Q4_K com CrispASR, usando áudio e transcrição de referência |
| Curiosidades | [Teste 3 local V2](../assets/vozes/curiosidades-local-v2.wav) | [Teste 3 original](../assets/vozes/curiosidades-referencia.mp3) | Pocket TTS português Q8_0 com CrispASR e redução de velocidade de aproximadamente 6% mantendo a altura da voz |

A voz masculina do Caminho de Jesus serviu de exemplo de interpretação. As matrizes femininas acima são as do SG Cuts. As prévias originais foram geradas com ElevenLabs Voice Design v4. Os testes locais foram aprovados individualmente. Na produção completa de 21/12, o usuário rejeitou a naturalidade e percebeu mudança de timbre dentro de ambos os vídeos. O motor, o ritmo e a direção de voz podem ser revistos após análise das novas referências, seguindo a orientação do usuário.

Priorize uma tomada contínua, com gancho em voz de conversa, pausas naturais e português brasileiro. Se o motor exigir blocos, mantenha matriz, parâmetros e estilo, compare cada trecho com a matriz e ouça a narração montada do início ao fim. Refaça somente as passagens afetadas quando isso preservar a consistência. Um transcritor ajuda a detectar cortes, omissões e nomes problemáticos. A audição avalia sotaque, timbre, entonação e as junções.

O [texto da referência](transcricao-voz.txt) acompanha os dois MP3. Na máquina Windows, o Qwen funcionou com GTX 1050 Ti via Vulkan no modelo principal e CPU para código e decodificação. As variáveis usadas foram `CRISPASR_QWEN3_TTS_CP_BACKEND=cpu`, `CRISPASR_QWEN3_TTS_CP_DIRECT=0` e `CRISPASR_QWEN3_TTS_CODEC_CPU=1`. Pocket TTS funcionou com Vulkan na GTX. Confira dispositivo, memória e dependências reais antes de portar. Os scripts de 21/12 documentam a execução histórica e suas dependências locais.

## Edição e referências

Mantenha grafite, branco e ciano como cores de identidade, e preserve as cores naturais de fotos e mapas quando forem importantes ao estilo. A direção de Mundo Hoje deve ser redesenhada com a próxima referência enviada pelo usuário. A versão de 21/12 com globo escuro e cartões recorrentes foi rejeitada. Na revisão de Curiosidades, fotos da ponte, vista de satélite em cor natural, perspectiva e relevo aproximaram a edição do pedido.

Ao analisar uma referência, registre por intervalo o enquadramento inicial, o que a câmera segue, os cortes, as camadas, a entrada dos números e das legendas, a textura da imagem e a interpretação da voz. Use esses mecanismos numa composição original com as cores do SG Cuts. Em mapas, exponha pinos, contornos e rotas quando a narração os mencionar. Use profundidade, inclinação ou escala para tornar a informação compreensível.

- Em 17/12, as referências Política em Tradução e Mundo em Detalhes usavam deslocamento de câmera, pinos e fotos inclinadas sobre mapas que permaneciam visíveis.
- Em 20/12, o arquivo `v14025g50000dcjgob7og65mp3n6vg5g.mp4` mostrou um giro encadeado por mapas, imagens ligadas ao ponto geográfico, dados e efeitos no Brasil. O trecho de 1:32 a 1:48 liga votação nos EUA, automóvel e Camaçari.
- Em 20/12, o arquivo `v1c044g50000dbigsfvog65vvhsjesqg.mp4` abriu com localização da Ilha da Queimada Grande e seguiu por visão aérea em cor natural, câmera baixa perto do relevo, corte em perspectiva e comparação de área. Use este raciocínio visual quando o roteiro de Curiosidades precisar explicar lugar, história e escala.

A [direção anotada antes da última revisão](acervo/DIRECAO_MOTION_SG_CUTS.md) preserva os intervalos observados. As referências de vídeo originais ficam no arquivo local do usuário e podem ser anexadas à tarefa que precisar analisá-las diretamente.
