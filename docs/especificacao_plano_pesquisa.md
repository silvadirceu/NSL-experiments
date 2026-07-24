# Especificação e plano de pesquisa — detecção de voz e música em baixa SNR

## 1. Objetivo e escopo

Construir e validar em Python um pipeline causal ou quase causal que, para cada janela de um stream de áudio, estime as probabilidades de:

- `voz`;
- `música`;
- `outro/ruído`.

As três saídas são independentes no tempo. Quando música e voz coexistirem, o sistema emitirá um segmento `música` e um segmento `voz` com intervalos sobrepostos; **não existe** o rótulo combinado `voz+música`. `Outro` descreve eventos que não são voz nem música e também pode sobrepor-se aos demais.

O núcleo do sistema será uma tradução verificável do modelo auditivo espectrotemporal multiescala de Mesgarani et al.: front-end coclear, representação cortical por filtros seletivos a taxa, escala e direção, redução multilinear por HOSVD e classificação. O objetivo experimental principal é manter a discriminação sob ruído branco, rosa, babble e industrial, inclusive em SNR negativa.

Esta especificação é o primeiro entregável. Ela não pressupõe que CQT, MWCNN ou uma biblioteca genérica reproduzam automaticamente o NSL MATLAB; toda substituição deve ser validada numericamente.

## 2. Evidência examinada no repositório

### 2.1 Artigo-base

`artigos/Discrimination of Speech From Nonspeech Based on Multiscale Spectr-Temporal Modulations.pdf` define:

- 128 filtros cocleares constant-Q, distribuídos em 5,3 oitavas a 24 canais/oitava;
- transdução, inibição lateral (derivada no eixo tonotópico), retificação de meia onda e integração temporal;
- banco cortical de STRFs direcionais upward/downward;
- taxas temporais de 1 a 32 Hz e escalas espectrais de 0,5 a 8 ciclos/oitava;
- média temporal por janela, resultando em um tensor `frequência × taxa/direção × escala`;
- HOSVD aprendida no conjunto de treino, projeção, vetorização, centralização/normalização e SVM RBF;
- avaliação original de fala versus não fala, com separação de locutores e amostras entre treino e teste, além de ruído e reverberação não vistos no treino.

O artigo não resolve diretamente a classificação multiclasse/overlap pedida aqui. Música pertence à classe “não fala” no experimento original; portanto, voz versus música versus ruído é uma extensão que precisa de protocolo próprio.

### 2.2 MATLAB NSL

- `wav2aud.m`: banco coclear IIR, não linearidade, membrana da célula ciliada, LIN, meia onda e integração.
- `loadload.m`: configuração padrão `[frame_ms=8, tc_ms=8, fac=-2, octave_shift=-1]`, taxas `[4, 8, 16, 32]` Hz e escalas `[0.25, 0.5, 1, 2, 4, 8]` ciclos/oitava. O artigo cita faixa de taxas iniciando em 1 Hz; a grade final será parâmetro explícito e a reprodução do artigo usará `[1, 2, 4, 8, 16, 32]`.
- `aud2cor.m`: FFT 2D separável, filtros temporais complexos, filtros espectrais, sinais de direção e saída na ordem `escala × (taxa,direção) × tempo × frequência`.
- `gen_cort.m` e `gen_corf.m`: respostas de modulação temporais e espectrais que devem ser portadas, inclusive regras de low/band/high-pass.
- `software/hosvd/svd3.m`: HOSVD truncada de tensor 3D por unfoldings. É uma referência conceitual, mas limita-se a três modos e usa o mesmo rank em todos; a versão Python deverá aceitar rank independente por modo e lotes de amostras.

### 2.3 Artigos associados

- O trabalho de denoising sustenta filtragem Wiener no domínio `tempo × frequência × taxa × escala`, usando estimativa de ruído obtida em regiões sem fala.
- O trabalho de fusão multistream sustenta streams de bandas ou grupos de modulação e fusão tardia ponderada pela confiabilidade.
- Os artigos de HOSVD alertam que truncar a HOSVD não garante a melhor aproximação multilinear; ranks devem ser escolhidos por energia e validados, e HOOI pode ser uma experiência posterior.
- MWCNN é uma extensão neural possível, não parte do método de Mesgarani. Ela não fará parte do baseline de fidelidade.

## 3. Hipóteses de pesquisa

H1. Magnitudes direcionais de STRFs retêm mais informação discriminativa em baixa SNR que MFCC/log-mel com o mesmo classificador.

H2. A projeção HOSVD por modo preserva desempenho com menor dimensão, memória e latência que a simples vetorização do tensor.

H3. Preservar taxas assinadas (upward/downward) melhora a distinção entre fala e música em relação à soma das direções. Um eixo de direção separado é apenas uma ablação, não o baseline do artigo.

H4. Treino com diversidade de ruído e/ou filtragem no domínio de modulação melhora a macro-F1 nos SNRs de -10 a 0 dB sem degradar excessivamente o áudio limpo.

H5. Fusão tardia de streams de modulação supera uma única representação concatenada quando a confiabilidade varia por tipo de ruído.

## 4. Requisitos funcionais

### RF-01 — Entrada e padronização

- Aceitar arquivo, array NumPy e blocos PCM de stream.
- Converter para mono `float32`, validar finitude e padronizar sample rate.
- Perfil de fidelidade NSL: 8 kHz, compatível com `octave_shift=-1`.
- Perfil de produção: 16 kHz, com coeficientes/frequências recalculados ou front-end equivalente validado.
- Não normalizar cada janela de teste de modo que a SNR real seja removida. Normalização global deve ser aprendida apenas no treino.

### RF-02 — Espectrograma auditivo

Implementar dois backends com a mesma interface:

1. `nsl_iir`: tradução dos coeficientes `aud24.mat` e da sequência exata de `wav2aud.m`;
2. `scipy_constant_q` ou gammatone: alternativa portátil, tratada como ablação e nunca como equivalência presumida.

Contrato de saída:

```text
AuditorySpectrogram
  values: float32[frames, cochlear_channels]
  frame_rate_hz: float
  center_frequencies_hz: float32[cochlear_channels]
  channels_per_octave: float
```

Sequência NSL obrigatória: filtragem coclear → transdução configurável → low-pass da célula ciliada quando aplicável → diferença entre canais adjacentes → meia onda → integração temporal/amostragem por frame.

### RF-03 — Representação cortical

- Portar `gen_cort`, `gen_corf` e `aud2cor` com FFTs complexas.
- Grade padrão: taxas assinadas `[-32, -16, -8, -4, -2, -1, 1, 2, 4, 8, 16, 32]` Hz e escalas `[0.5, 1, 2, 4, 8]` ciclos/oitava. Taxas negativas representam upward e positivas downward.
- Preservar magnitudes direcionais dentro do eixo de taxa; preservar valores complexos opcionalmente para reconstrução/denoising.
- Evitar materializar tensores integrais desnecessários: processar por janela ou blocos de taxa/escala.

Contrato canônico Python:

```text
CorticalTensor
  values: complex64|float32[time, frequency, signed_rate, scale]
  rates_hz: float32[2R]
  scales_cyc_per_oct: float32[S]
```

A diferença de ordem em relação ao MATLAB deve ser coberta por testes explícitos de transposição.

### RF-04 — Janelamento e características

- Janela primária: 1,0 s; ablação: 0,5 s e 2,0 s.
- Hop de streaming inicial: 0,25 s.
- Agregar o eixo temporal por média de magnitude para reproduzir o artigo.
- Avaliar estatísticas adicionais separadamente (desvio, quantis, deltas), sem contaminar o baseline.
- O tensor com 128 frequências, 12 taxas assinadas e 5 escalas possui 7.680 valores por janela antes da redução.

### RF-05 — HOSVD/TSVD

No ajuste, empilhar amostras de treino como um modo adicional e calcular SVD de cada unfolding dos modos de característica. Não reduzir inicialmente o modo `amostra`.

Para cada modo `n`, selecionar o menor rank `r_n` cuja energia acumulada satisfaça:

```text
sum(s[:r_n]^2) / sum(s^2) >= energy_threshold
```

Padrão inicial: `energy_threshold=0.95`, com ranks limitados por orçamento de memória. Armazenar matrizes de projeção, médias/escala de treino, ranks, convenção de eixos e versão da configuração. Na inferência, projetar uma janela nos fatores aprendidos, vetorizá-la e normalizá-la com estatísticas do treino.

É proibido ajustar HOSVD, normalizador ou seleção de rank usando validação/teste. Para grandes datasets, usar SVD randômica/incremental e comparar o erro de projeção com SVD completa em um subconjunto.

### RF-06 — Classificação

Baseline científico:

- SVM RBF com busca de `C` e `gamma` somente na validação;
- probabilidades calibradas em conjunto separado ou por cross-validation interna;
- pesos de classe quando necessário.

Dois modos de tarefa:

1. multiclasse exclusiva: `voz`, `música`, `outro`;
2. multilabel para áudio sobreposto: três saídas independentes `voz`, `música` e `outro`.

O modo multilabel é o contrato definitivo. Uma experiência multiclasse exclusiva pode ser usada apenas como baseline em dados sem sobreposição, sem alterar a API final.

### RF-07 — Robustez e denoising

- Misturar sinais limpos com ruídos branco, rosa, babble e industrial nos SNRs `[-15, -10, -5, 0, 5, 10, 20]` dB usando potência ativa e política documentada para silêncio.
- Manter testes “unseen noise”: famílias/fontes de ruído do teste não podem aparecer no treino.
- Avaliar reverberação separadamente por RIR ou RT60.
- Implementar posteriormente máscara Wiener no domínio de modulação, com piso para estabilidade e atualização de ruído apenas em janelas de alta confiança `outro/sem voz`.
- Comparar: sem filtro, filtro espectral convencional e filtro de modulação.

### RF-08 — Streaming

- Buffer circular, extração a cada hop e timestamps referidos ao centro da janela.
- Estado de filtros IIR preservado entre blocos; não reiniciar o front-end a cada callback.
- Inferência fora da callback de áudio, com fila limitada e política explícita de backpressure.
- Suavização temporal/histerese configurável e evento contendo probabilidades, classe(s), início, fim e confiança.
- `flush()` deve tratar o final do stream de forma determinística.

## 5. Requisitos não funcionais

- Python 3.11+, NumPy/SciPy como núcleo; scikit-learn no baseline; TensorLy apenas se trouxer vantagem demonstrável.
- Determinismo por seeds e configuração serializável.
- Sem dependência obrigatória de GPU para o baseline.
- Tipos `float32/complex64` em inferência; `float64/complex128` disponível nos testes de equivalência.
- Logs sem áudio bruto por padrão; artefatos de modelo versionados e com hash da configuração/dataset.
- Cobertura unitária das operações numéricas e testes end-to-end com sinais sintéticos.
- Documentação das unidades em todos os eixos.

Meta inicial de desempenho em hardware de referência a ser registrado:

- fator de tempo real menor que 1 para um stream mono;
- p95 de inferência menor que o hop (250 ms);
- memória residente menor que 1 GB no baseline em streaming.

## 6. Arquitetura proposta

```text
audio I/O
  -> resample/mono/validation
  -> cochlear frontend (stateful)
  -> auditory spectrogram
  -> cortical filterbank (rate × scale × direction)
  -> window aggregation
  -> frozen HOSVD projection
  -> frozen normalization
  -> calibrated classifier(s)
  -> temporal smoothing
  -> timestamped detections
```

Estrutura de pacote prevista:

```text
src/nsl_audio/
  config.py
  io.py
  cochlea.py
  cortical.py
  tensor.py
  features.py
  classifier.py
  denoise.py
  streaming.py
  artifacts.py
scripts/
  train.py
  evaluate.py
  infer.py
  stream.py
tests/
  matlab_parity/
  fixtures/
```

## 7. Protocolo de dados e avaliação

### 7.1 Partições

- Dividir por fonte antes de cortar janelas: locutor, faixa musical, gravação ambiente e arquivo de ruído não podem atravessar partições.
- Deduplicar por hash acústico/metadata quando possível.
- Congelar `train/validation/test` em manifesto versionado.
- Construir um teste limpo, matrizes por SNR, teste com ruído não visto, teste de reverberação e teste de overlap voz+música.

### 7.2 Métricas

- macro-F1 e balanced accuracy como métricas primárias no multiclasse;
- F1/precision/recall por rótulo e mAP no multilabel;
- ROC-AUC/PR-AUC e erro de calibração (ECE/Brier);
- desempenho por SNR, tipo de ruído, RT60 e duração de janela;
- para segmentação: event-F1 com tolerância temporal e latência de detecção;
- custo: real-time factor, p50/p95, memória e tamanho do artefato.

Critério mínimo de sucesso da pesquisa: o modelo cortical-HOSVD deve superar o baseline log-mel/MFCC com SVM em macro-F1 médio entre -10 e 0 dB, com intervalo de confiança bootstrap de 95%, sem perda superior a 2 pontos percentuais no conjunto limpo. Valores absolutos serão definidos após o benchmark inicial para evitar metas sem base empírica.

### 7.3 Baselines e ablações

- MFCC + deltas + SVM RBF;
- log-mel agregado + SVM RBF;
- cortical sem HOSVD;
- cortical + PCA global;
- cortical + HOSVD;
- taxa assinada do artigo versus direção somada ou modo separado (ablações);
- grades de taxa/escala;
- 0,5/1/2 s;
- front-end NSL versus alternativa portátil;
- treino limpo versus augmentado;
- filtro de modulação e fusão multistream, somente após o baseline.

## 8. Verificação contra MATLAB

Como MATLAB não está disponível no ambiente atual, a validação será feita por testes analíticos/sintéticos, invariantes numéricos e comparação com parâmetros extraídos diretamente dos arquivos `.m` e `.mat`. A infraestrutura continuará preparada para receber fixtures MATLAB/Octave futuramente, mas elas não bloqueiam o desenvolvimento. Usar impulso, seno, chirp ascendente, chirp descendente, ruído e um áudio real curto para verificar etapa a etapa:

1. frequências e coeficientes cocleares;
2. saída de canais antes/depois da LIN;
3. espectrograma auditivo;
4. `gen_cort` e `gen_corf`, magnitude e fase;
5. tensor cortical por frequência, taxa assinada e escala;
6. unfoldings, fatores e reconstrução HOSVD.

Como vetores singulares podem trocar sinal/fase e bases podem girar em subespaços degenerados, a validação HOSVD deve comparar projeções/subespaços e erro de reconstrução, não igualdade literal dos fatores.

Tolerâncias iniciais:

- coeficientes/transferências em `float64`: `rtol=1e-6`, `atol=1e-8` onde numericamente aplicável;
- representações completas: correlação maior que 0,999 e erro relativo menor que `1e-4` no perfil de fidelidade;
- qualquer relaxamento deve ser justificado por etapa e documentado.

## 9. Plano de execução

### Fase 0 — Reprodutibilidade e decisões de dados

1. Criar pacote, configuração, CI local e manifesto de dependências, usando `librosa` para carregamento, resampling e baselines espectrais sempre que não houver requisito específico de fidelidade NSL.
2. Definir ontologia exclusiva e multilabel, política de silêncio e overlap.
3. Inventariar/licenciar datasets e congelar splits sem vazamento.
4. Criar exportador MATLAB/Octave e fixtures de paridade.

Saída: projeto instalável, manifestos e corpus mínimo de teste.

### Fase 1 — Front-end coclear fiel

1. Ler `aud24.mat` e portar `sigmoid`/estado IIR.
2. Implementar LIN, retificação e integração.
3. Validar sinais sintéticos e áudio real contra `wav2aud.m`.
4. Medir estabilidade, custo e resposta a blocos.

Gate: critérios de paridade do espectrograma atendidos.

### Fase 2 — Banco cortical

1. Portar `gen_cort`, `gen_corf` e FFT separável.
2. Implementar direções e convenção canônica de eixos.
3. Adicionar API por janela/bloco e testes de chirps direcionais.
4. Validar tensor contra `aud2cor.m`.

Gate: direção correta para chirps e paridade por canal cortical.

### Fase 3 — HOSVD e baseline do artigo

1. Implementar unfold/fold e produtos n-mode genéricos.
2. Ajustar fatores apenas no treino e selecionar ranks por energia.
3. Reproduzir fala versus não fala com SVM RBF.
4. Comparar HOSVD, PCA e sem redução.

Gate: projeção serializável, sem leakage, erro/energia e desempenho registrados.

### Fase 4 — Voz, música e ruído

1. Treinar tarefa multiclasse com splits por fonte.
2. Treinar três detetores multilabel e incluir misturas anotadas com segmentos sobrepostos.
3. Calibrar thresholds no conjunto de validação.
4. Executar matriz completa por SNR/ruído/reverberação.

Gate: relatório reproduzível com métricas, CIs, confusões e falhas conhecidas.

### Fase 5 — Robustez avançada

1. Implementar estimador de ruído e máscara no domínio de modulação.
2. Experimentar streams de bandas/rates/scales e fusão por confiança.
3. Considerar HOOI, modelo linear leve ou MWCNN apenas como experimentos controlados.
4. Manter o baseline congelado para atribuir ganhos corretamente.

Gate: cada extensão vence o baseline em teste não visto ou é rejeitada.

### Fase 6 — Streaming e entrega

1. Implementar buffer, estado, fila, timestamps e suavização.
2. Testar equivalência offline/streaming para os mesmos limites de frame.
3. Fazer profiling e otimizar materialização/FFT.
4. Entregar CLI, artefato versionado, exemplo e relatório final.

Gate: tempo real sustentado, memória/latência dentro das metas e teste de longa duração sem crescimento de memória.

## 10. Riscos e mitigação

| Risco | Impacto | Mitigação |
|---|---:|---|
| CQT não reproduz o NSL | Alto | backend fiel primeiro; alternativa como ablação |
| Tensor cortical explode memória | Alto | janelas, blocos, `complex64`, agregação precoce e profiling |
| HOSVD sofre leakage | Alto | pipeline `fit/transform`, fatores ajustados só no treino |
| Música com voz torna classes ambíguas | Alto | ontologia multilabel e conjunto explícito de overlap |
| SNR por potência total distorce silêncio | Médio | potência ativa/VAD de referência e política documentada |
| Ruído de treino reaparece no teste | Alto | split por gravação e família de ruído |
| Fase/sinal da SVD gera falso erro de paridade | Médio | comparar subespaços e reconstrução |
| Janela de 1 s aumenta latência | Médio | medir 0,5 s, hop menor e decisão progressiva |
| Licenças de TIMIT/RWC/BBC | Alto | confirmar acesso; usar alternativas abertas com manifestos |
| MWCNN desvia da hipótese científica | Médio | somente após baseline, com ablação separada |

## 11. Critério de pronto por entregável

Um módulo só é considerado pronto quando possui:

- API tipada e unidades/eixos documentados;
- testes unitários e fixture de paridade relevante;
- configuração serializável e resultado determinístico;
- benchmark de tempo/memória;
- tratamento explícito de NaN, silêncio, áudio curto e sample rate inválido;
- integração em pelo menos um teste end-to-end.

O sistema final é considerado pronto para pesquisa quando todos os experimentos podem ser reconstruídos a partir de manifestos e seeds. “Pronto para produção” exigirá, além disso, validação no hardware/cenário alvo, política de privacidade, monitoramento de drift e limiares definidos segundo custos reais de falso positivo/negativo.

## 12. Decisões ainda dependentes do contexto de aplicação

Estas decisões não bloqueiam as Fases 0–3, mas devem ser fechadas antes da Fase 4:

- se `voz` inclui canto, vocalizações e fala sintetizada;
- música com vocal recebe segmentos `música` e `voz` sobrepostos (decisão fechada);
- sample rate e hardware alvo;
- latência máxima e custo relativo dos erros;
- datasets disponíveis e suas licenças;
- idiomas, domínios acústicos e tipos de ruído prioritários.
