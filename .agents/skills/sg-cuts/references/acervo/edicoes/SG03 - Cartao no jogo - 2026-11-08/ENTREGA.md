# SG03 — Usou o cartão da mãe no jogo

Produção de 08/11/2026 para @sg_cutss_videos. Corte extraído do mesmo debate do Paulinho solicitado pelo usuário, aplicando a direção de ritmo aprovada após a análise do SG02. Entrega para avaliação; nenhuma publicação realizada.

## Entrega

- renders/SG03_Cartao_no_Jogo_FINAL_1080p.mp4 — 1080×1920, H.264/AAC256k, 30fps,14,2s/426quadros.
- renders/SG03_PREVIA_720p.mp4 —720×1280, mesmo áudio do final por cópia.
- renders/SG03_CAPA.jpg —primeiro quadro do MP4 final.
- ROTEIRO_EDITADO.md —texto integral atual, legenda curta, fonte, exclusões e limites.
- PESQUISA.md —triagem e referência recente consultada no TikTok.
- post.json —legenda e hashtags, status de prévia, não publicado.

## Decisões

Entrada direta no uso do cartão, sem saudação ou interjeição. Recorte de humor com uma só situação concreta, diferente do argumento sobre CLT/games do SG02. Não foi esticado para atingir25–35s: a troca fecha em14,2s. Isso é uma hipótese editorial, não previsão de alcance.

Grafite/branco/ciano, marca discreta, imagem começa190px mais acima do que no SG02, rostos maiores, título curto e legenda em blocos de1–3palavras. Sem fases de explicação, emojis, janelas de reação repetidas ou trilha competindo com a conversa. A capa aparece somente no primeiro quadro e há voz desde a entrada.

## Conferência e correções

Sincronização medida em três pontos,29,27–29,29ms entre AAC e Opus. O Opus foi compensado antes da montagem. MMS_FA e envelope de10ms usados nas pontas. Whisper local conferiu o texto da montagem inteira; duas falas secundárias/sobrepostas e a pergunta pelo nome do item foram retiradas após divergirem na transcrição. Xingamento ao filho e repetições ficaram fora. Não foram usadas reações de outro instante.

Folhas de contato da fonte, planos e montagem inspecionadas. Na primeira conferência, corrigidos os recortes da mãe no plano dividido e no plano aberto lateral, preservando o rosto inteiro. A câmera da fonte ocasionalmente permanece na participante durante interjeição de Paulinho; isso foi preservado como reação real, com rótulo da voz audível.

Área segura passou e não há erros JavaScript. Resultado técnico final, volume medido no MP4, capa e verificação de travamentos estão em conferencias/QA_final.json; folha do arquivo final em conferencias/folha_final.jpg. Conferir esses dados para os valores observados, sem confundir os campos simulados output do loudnorm com a medição real input.

Última conferência do arquivo:426quadros,14,2s,27.308.070bytes; zero erros de decodificação e nenhuma sequência de quadros quase idênticos detectada. Capa somente no primeiro quadro confirmada por comparação de imagem. Áudio audível nos primeiros100ms. Volume real medido:−15,30LUFS integrados,−1,45dBTP; abaixo do alvo nominal de−14LUFS, sem afirmar que atingiu esse alvo. Prévia7.503.163bytes, áudio copiado do final.

## GPU

GTX1050Ti: NVENC para fonte H.264 de trabalho, montagem, render final e prévia; CUDA/NVDEC na leitura dos trechos H.264 e scale_cuda na prévia. HyperFrames com --gpu e FFmpeg portátil7.1.1; a captura do navegador identificou IntelHD630 por ANGLE. Original AV1 foi decodificado na CPU por incompatibilidade da GTX1050Ti. WhisperCUDA falhou por cublas64_12.dll; Whisper e MMS_FA na CPU com2threads. Nenhuma API paga.

## Reprodução

No ambiente.ps1 da skill, usar o Python da .venv. Ordem: conferir_candidato.py, preparar_fonte.py, inspecionar_fonte.py, medir_pontas.py, produzir_sg03.py, montar_visual.py, node zona_segura.mjs, auditar_fala.py, snapshots e render pelo hyperframes_gpu.py, finalizar_sg03.py. Depois de corrigir exclusivamente recorte de imagem, produzir_sg03.py --video-only preserva áudio e legendas. Logs do último render em conferencias/render_final.log.

SG01 e SG02 publicados foram preservados. Próximo passo: avaliação desta prévia antes da postagem.
