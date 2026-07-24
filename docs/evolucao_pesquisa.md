# Evolução da pesquisa NSL

## Objetivo do diário

Este arquivo registra a evolução científica do projeto: hipóteses, pipelines,
resultados, falhas, motivações e decisões. O objetivo não é apresentar apenas
o melhor modelo, mas permitir reconstruir por que cada alternativa foi aceita,
rejeitada ou mantida como ablação.

Os manifests executáveis ficam em `experiments/`. Métricas aqui apresentadas
só são comparáveis quando dataset, splits, janelas e receitas são iguais.

## Convenções fixadas

- Saídas independentes: `musica`, `voz`, `outro`.
- Overlap gera segmentos sobrepostos; não existe `voz+musica`.
- HOSVD, normalização, SVM e calibração nunca usam o teste para ajuste.
- Todas as fontes de uma mistura pertencem ao mesmo split.
- Música MUSAN `Y` ou sem anotação vocal não entra como música pura.
- O baseline de referência segue o tensor 3D do artigo.
- Resultados negativos não são apagados.

## Linha do tempo

### Etapa 0 — Especificação e tradução inicial

Data: 20 de julho de 2026.

Foi definida a arquitetura:

```text
áudio
  -> banco coclear NSL
  -> espectrograma auditivo
  -> filtros corticais rate/scale
  -> média temporal
  -> HOSVD
  -> SVM RBF multilabel
  -> segmentos
```

Decisões:

- usar `librosa` para I/O/resampling, sem substituir o banco coclear NSL;
- converter `aud24.mat` para `aud24.npy` preservando `complex128`;
- usar três classificadores binários independentes para permitir overlap;
- validar sem MATLAB por invariantes e sinais sintéticos.

Limitação aberta: equivalência numérica integral com `aud2cor.m` ainda não foi
certificada contra uma execução MATLAB/Octave.

### Etapa 1 — MUSAN e smoke test

Data: 21 de julho de 2026.

Inventário local:

- 2.016 WAVs, 109,29 horas;
- 660 músicas, 426 falas, 930 ruídos;
- 419 músicas instrumentais `N`, 226 com vocal `Y`, 15 desconhecidas;
- todos mono PCM16 a 16 kHz.

Foi criado um manifesto puro de 1.775 gravações e misturas controladas em
memória. O primeiro smoke test confirmou extração, HOSVD, treino, calibração e
avaliação, mas não foi usado para conclusões por conter somente três arquivos
por classe/split.

### Experimento 001 — direção como modo separado

Manifesto: `experiments/exp_001_direction_separate.json`.

Hipótese: preservar `upward/downward` como um modo independente poderia ajudar
a HOSVD a modelar seletividade direcional.

Pipeline:

```text
MUSAN 16 kHz -> 8 kHz
  -> coclear aud24, 128 canais
  -> cortical: 6 taxas × 5 escalas × 2 direções
  -> média temporal
  -> tensor por janela 128 × 6 × 5 × 2
  -> HOSVD ranks (20, 3, 3, 1)
  -> três SVMs RBF
  -> thresholds (0,42; 0,42; 0,28)
```

Dataset: 300 janelas fixas, 100 por split.

Resultados calibrados:

| Macro-F1 | Micro-F1 | mAP | Exact-match | Hamming loss |
|---:|---:|---:|---:|---:|
| 0,700 | 0,698 | 0,698 | 0,250 | 0,380 |

Decisão: manter como ablação. O resultado motivou preservar a opção no código,
mas a estrutura não corresponde à HOSVD tridimensional do artigo.

### Experimento 002 — taxa assinada, baseline do artigo

Manifesto: `experiments/exp_002_signed_rate_baseline.json`.

Motivação: o artigo incorpora direção ao sinal da taxa. As 12 taxas formam um
único modo, e cada janela é `frequência × taxa × escala`.

Pipeline:

```text
MUSAN 16 kHz -> 8 kHz
  -> coclear aud24, 128 canais
  -> cortical: 12 taxas assinadas × 5 escalas
  -> média temporal
  -> tensor por janela 128 × 12 × 5
  -> HOSVD ranks (20, 2, 3)
  -> três SVMs RBF
  -> thresholds (0,42; 0,46; 0,30)
```

Foram reutilizadas exatamente as mesmas 300 janelas do Experimento 001.

Resultados calibrados:

| Macro-F1 | Micro-F1 | mAP | Exact-match | Hamming loss |
|---:|---:|---:|---:|---:|
| 0,694 | 0,693 | 0,693 | 0,240 | 0,390 |

Interpretação:

- a diferença para o Experimento 001 é pequena;
- o conjunto é insuficiente para concluir superioridade estatística;
- direção separada obteve números ligeiramente maiores, mas adiciona um modo
  que o artigo não usa;
- taxa assinada passa a ser o baseline; direção separada continua como ablação.

### Decisão sobre calibração

No Experimento 002, sem calibração:

| Macro-F1 | Micro-F1 | Exact-match | Hamming loss |
|---:|---:|---:|---:|
| 0,683 | 0,681 | 0,150 | 0,333 |

Com calibração:

| Macro-F1 | Micro-F1 | Exact-match | Hamming loss |
|---:|---:|---:|---:|
| 0,694 | 0,693 | 0,240 | 0,390 |

Decisão: manter thresholds calibrados quando o objetivo priorizar recall/F1 e
exact-match. Para aplicações sensíveis a falsos positivos, reportar também
threshold 0,5 ou calibrar segundo custo operacional. Nunca selecionar a opção
com base no teste.

### Experimentos 003 e 004 — baselines MFCC e log-mel

Foram usados exatamente os mesmos IDs, offsets, labels, splits e receitas do
Experimento 002. A igualdade de metadata e targets foi verificada no código.

```text
MFCC: 20 coeficientes por frame -> média+desvio -> 40 atributos -> SVMs
log-mel: 64 bandas por frame -> média+desvio -> 128 atributos -> SVMs
```

| Experimento | Macro-F1 | Micro-F1 | mAP | Exact-match | Hamming loss |
|---|---:|---:|---:|---:|---:|
| MFCC | 0,691 | 0,687 | 0,614 | 0,140 | 0,417 |
| log-mel | **0,714** | **0,711** | 0,688 | 0,200 | **0,360** |
| cortical-HOSVD | 0,694 | 0,693 | **0,693** | **0,240** | 0,390 |

MFCC foi inferior ao cortical na maioria das métricas. Log-mel superou o
cortical em macro/micro-F1 e Hamming loss; cortical manteve mAP e exact-match
ligeiramente maiores. A superioridade automática da representação cortical
não foi confirmada. Log-mel passa a ser baseline competitivo obrigatório.

Decisão: não descartar o cortical, pois a hipótese principal é robustez em
baixa SNR. O próximo teste deve estratificar resultados por ganho/SNR e tipo de
overlap, comparando os três pipelines.

## Backlog científico priorizado

1. Escalar o número de fontes, mantendo grupos e receitas fixos.
2. Calcular intervalos de confiança bootstrap e testes pareados entre variantes.
3. Avaliar por SNR e por tipo de overlap, comparando cortical, log-mel e MFCC.
4. Comparar compressão coclear linear (`fac=-2`) e não linear.
5. [Concluído] Implementar baseline MFCC/log-mel com os mesmos splits e SVM.
6. Comparar HOSVD, PCA global e tensor sem redução.
7. Avaliar filtragem no domínio de modulação.
8. Testar reverberação e fontes de ruído não vistas.
9. Medir latência, memória e fator de tempo real.
10. Migrar o protocolo validado para `NSL_Dataset` com intervalos reais.

## Modelo para novas entradas

```text
### Experimento XXX — título
Data:
Manifesto:
Hipótese:
Mudança em relação ao baseline:
Dataset/splits/seed:
Pipeline:
Hiperparâmetros:
Resultados de validação:
Resultados de teste:
Análise de falhas:
Decisão:
Próxima ação:
```
