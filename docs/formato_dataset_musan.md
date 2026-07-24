# Formato e protocolo do dataset MUSAN

## 1. Finalidade

Para o teste inicial do pipeline NSL será usada, somente em leitura, a base:

```text
/Users/dirceusilva/Documents/BancoDados/musan
```

Os tensores extraídos, manifestos, modelos e relatórios devem ser gravados no
diretório `artifacts/` do projeto, nunca dentro da distribuição MUSAN. Se o
protocolo funcionar, o mesmo formato canônico de manifesto será aplicado à
futura `NSL_Dataset`.

## 2. Estrutura encontrada localmente

```text
musan/
  README
  music/
    README
    fma/
    fma-western-art/
    hd-classical/
    jamendo/
    rfm/
  speech/
    README
    librivox/
    us-gov/
  noise/
    README
    free-sound/
    sound-bible/
```

Cada subdiretório de fonte contém áudio WAV e arquivos auxiliares como
`ANNOTATIONS` e `LICENSE`. A licença não é única por todo o corpus: deve-se
preservar e consultar o arquivo `LICENSE` da fonte correspondente. Segundo o
README do corpus, o conteúdo é Creative Commons ou domínio público nos EUA.

## 3. Inventário verificado em 21 de julho de 2026

Todos os 2.016 arquivos WAV foram lidos com `soundfile` sem erros. Todos são:

- mono;
- PCM de 16 bits;
- sample rate de 16 kHz.

| Classe/pasta | Fonte | Arquivos | Horas | Duração mínima | Mediana | Máxima |
|---|---|---:|---:|---:|---:|---:|
| música | `fma` | 128 | 8,390 | 48,065 s | 229,669 s | 702,537 s |
| música | `fma-western-art` | 93 | 5,852 | 21,525 s | 178,678 s | 720,039 s |
| música | `hd-classical` | 75 | 5,909 | 68,153 s | 221,100 s | 981,655 s |
| música | `jamendo` | 217 | 14,502 | 41,012 s | 231,444 s | 633,991 s |
| música | `rfm` | 147 | 7,962 | 13,296 s | 188,029 s | 987,037 s |
| outro | `free-sound` | 843 | 5,912 | 0,026 s | 11,990 s | 494,660 s |
| outro | `sound-bible` | 87 | 0,314 | 0,552 s | 6,750 s | 62,642 s |
| voz | `librivox` | 173 | 20,376 | 56,268 s | 411,115 s | 1.047,954 s |
| voz | `us-gov` | 253 | 40,073 | 19,670 s | 599,980 s | 648,307 s |
| **Total** |  | **2.016** | **109,290** |  |  |  |

O tamanho observado em disco é de aproximadamente 12,59 GB decimais (11,73
GiB), incluindo arquivos auxiliares.

Há uma pequena diferença em relação ao README de `noise`: ele informa 932
gravações, mas a cópia local contém 930 WAVs (843 + 87). O pipeline deve usar o
inventário real e registrar esta diferença no relatório experimental.

## 4. Mapeamento para os rótulos NSL

| MUSAN | Saída NSL | Observação |
|---|---|---|
| `music/**` | `musica=1` | Verificar anotação de vocais antes de usar como música pura |
| `speech/**` | `voz=1` | `librivox` possui sexo/idioma; `us-gov` é inglês |
| `noise/**` | `outro=1` | Pode incluir ambientes; o README admite eventual fala não inteligível |

As saídas permanecem multilabel. Não existe o rótulo `voz+musica`.

### 4.1 Música com e sem vocais

O terceiro campo dos arquivos `music/*/ANNOTATIONS` indica presença de vocal:

- `N`: sem vocal conhecido — 419 arquivos;
- `Y`: com vocal — 226 arquivos;
- sem linha de anotação — 15 arquivos.

Distribuição verificada:

| Fonte musical | WAVs | `N` | `Y` | Sem anotação |
|---|---:|---:|---:|---:|
| `fma` | 128 | 52 | 70 | 6 |
| `fma-western-art` | 93 | 75 | 18 | 0 |
| `hd-classical` | 75 | 75 | 0 | 0 |
| `jamendo` | 217 | 70 | 138 | 9 |
| `rfm` | 147 | 147 | 0 | 0 |
| **Total** | **660** | **419** | **226** | **15** |

A anotação `Y` é atribuída ao arquivo, não contém intervalos temporais de
vocal. Portanto, não é correto rotular automaticamente todas as janelas de
uma música `Y` como voz. Isso criaria falsos positivos nos trechos
instrumentais.

Para o teste inicial:

1. usar músicas `N` como exemplos limpos de `musica=1, voz=0, outro=0`;
2. usar `speech` como exemplos limpos de `voz=1, musica=0, outro=0`;
3. usar `noise` como exemplos de `outro=1, musica=0, voz=0`;
4. reservar músicas `Y` para avaliação exploratória/weak labels;
5. excluir as 15 músicas sem anotação vocal do conjunto “música pura”;
6. gerar overlap controlado misturando janelas de `speech` com músicas `N`.

Uma mistura controlada de fala e música recebe simultaneamente:

```text
musica=1, voz=1, outro=0
```

Se também for adicionado ruído:

```text
musica=1, voz=1, outro=1
```

Na inferência, isso gera segmentos separados de música e voz com tempos
sobrepostos.

## 5. Partições sem vazamento

O MUSAN local não está dividido em treino, validação e teste. É proibido
recortar primeiro e sortear janelas depois: janelas adjacentes do mesmo WAV
acabariam em partições diferentes e inflariam artificialmente as métricas.

Protocolo recomendado:

1. criar grupos no nível do arquivo/fonte antes do janelamento;
2. para música, agrupar pelo artista disponível em `ANNOTATIONS`, além do
   arquivo, para evitar o mesmo artista em treino e teste;
3. manter todas as janelas de um WAV na mesma partição;
4. estratificar por classe e subfonte (`fma`, `librivox`, etc.);
5. usar uma seed fixa e versionar o manifesto;
6. proporção inicial: 70% treino, 15% validação, 15% teste;
7. manter um teste adicional por fonte não vista, por exemplo treinar sem uma
   subfonte e avaliá-la integralmente.

Para `speech`, os metadados locais não fornecem um identificador confiável de
locutor em todas as fontes. O isolamento por WAV é o mínimo obrigatório; a
eventual identificação de locutores correlacionados deve ser tratada como
melhoria posterior.

## 6. Janelamento e balanceamento

Configuração inicial:

- janela: 1,0 s;
- hop: 0,25 s;
- sample rate do modelo coclear: resampling de 16 kHz para 8 kHz com
  `librosa`/SoXR;
- tensor agregado por janela: `frequência × taxa assinada × escala`;
- labels: três bits independentes na ordem `musica, voz, outro`.

O uso de hop de 0,25 s sobre todas as 109 horas produziria aproximadamente
1,57 milhão de janelas, com forte desbalanceamento por duração: fala domina em
horas, enquanto ruído possui muitos arquivos curtos. Para o primeiro teste,
não se deve extrair o corpus inteiro.

Plano inicial de amostragem:

- selecionar a mesma quantidade de janelas por classe pura;
- limitar janelas por WAV para impedir que gravações longas dominem;
- amostrar posições determinísticas com seed fixa;
- descartar gravações menores que 1 s ou completar com zero apenas em uma
  ablação explícita;
- criar misturas on-the-fly ou em manifesto, sem duplicar WAVs;
- balancear overlaps `musica+voz`, `voz+outro`, `musica+outro` e
  `musica+voz+outro` separadamente.

Sugestão para smoke test:

- 100 janelas puras por classe;
- 100 misturas `musica+voz`;
- 50 misturas por cada combinação com `outro`;
- total aproximado: 550 janelas.

Após validar o pipeline, aumentar para milhares de janelas por classe e medir
tempo, memória e estabilidade antes da extração completa.

## 7. Misturas e SNR

Para cada janela, remover apenas DC e evitar normalização individual que
elimine a relação de potência pretendida. Misturar sinais usando RMS ativo e
registrar no manifesto:

- IDs e offsets das fontes;
- ganho aplicado a cada fonte;
- SNR/SIR alvo e efetivo;
- seed;
- labels e intervalo da janela.

Grade inicial de ruído: `[-10, -5, 0, 5, 10]` dB. O conjunto de teste deve
conter arquivos de ruído que não aparecem no treino. Misturas derivadas devem
herdar a partição de todas as fontes: uma mistura só pode pertencer ao treino
se todas as fontes forem de treino.

## 8. Manifesto canônico proposto

Um JSONL por gravação ou amostra derivada:

```json
{"id":"music-fma-0098","audio":"music/fma/music-fma-0098.wav","split":"train","annotations":[{"label":"musica","start":0.0,"end":229.1}],"metadata":{"source":"fma","vocals":"N","artist":"Quiet_Music_for_Tiny_Robots"}}
```

Para misturas, recomenda-se registrar a receita em vez de gravar novo áudio:

```json
{"id":"mix-000001","split":"train","duration":1.0,"annotations":[{"label":"musica","start":0.0,"end":1.0},{"label":"voz","start":0.0,"end":1.0}],"sources":[{"audio":"music/rfm/music-rfm-0058.wav","offset":10.0,"gain_db":0.0},{"audio":"speech/librivox/speech-librivox-0001.wav","offset":20.0,"gain_db":-5.0}],"seed":42}
```

O loader atual aceita o primeiro formato. O segundo formato de receita requer
um gerador de misturas específico antes de ser usado no treino.

## 9. Integração com o código atual

O indexador genérico reconhece as pastas `music`, `speech` e `noise` e pode
ser usado para uma inspeção rápida:

```bash
uv run python scripts/prepare_dataset.py \
  --dataset-root /Users/dirceusilva/Documents/BancoDados/musan \
  --format events \
  --output artifacts/musan_features.npz
```

Esse comando, porém, considera todo o corpus como treino e inclui música com
vocal/sem anotação. Ele **não deve** ser usado para produzir resultados
experimentais finais. Antes do treino real é necessário criar o manifesto
MUSAN filtrado e particionado conforme as seções anteriores.

Fluxo correto pretendido:

```text
MUSAN somente leitura
  -> inventário + leitura de ANNOTATIONS
  -> filtro de música N/Y/desconhecida
  -> split por grupo antes do janelamento
  -> amostragem balanceada de janelas
  -> misturas controladas multilabel
  -> extração NSL
  -> HOSVD ajustada somente no treino
  -> três classificadores independentes
  -> avaliação por classe, overlap, fonte e SNR
```

### 9.1 Gerador implementado

O manifesto puro, com splits determinísticos e agrupamento de música por
artista, pode ser reconstruído com:

```bash
uv run python scripts/build_musan_manifest.py \
  --dataset-root /Users/dirceusilva/Documents/BancoDados/musan \
  --output artifacts/musan_manifest.jsonl \
  --seed 42
```

O resultado local contém 1.775 gravações: 419 músicas instrumentais, 426
falas e 930 ruídos. Música vocal e música sem anotação foram excluídas. Como
os artistas são mantidos numa única partição, as proporções por quantidade
não ficam exatamente em 70/15/15; isto é intencional para evitar vazamento.

Smoke test reproduzível:

```bash
uv run python scripts/build_musan_manifest.py \
  --output artifacts/musan_smoke_manifest.jsonl \
  --max-per-label-split 3

uv run python scripts/prepare_dataset.py \
  --dataset-root /Users/dirceusilva/Documents/BancoDados/musan \
  --format jsonl \
  --annotations artifacts/musan_smoke_manifest.jsonl \
  --max-windows-per-recording 1 \
  --output artifacts/musan_smoke_features.npz
```

Esse teste histórico foi executado com 27 tensores de forma
`128 × 6 × 5 × 2`. Essa forma separava direção como quarto modo de
característica e foi substituída pelo baseline fiel `128 × 12 × 5`. As
métricas de apenas três gravações por classe/split não devem ser interpretadas
como desempenho do método; servem exclusivamente para validar o pipeline.

### 9.2 Misturas multilabel implementadas

O gerador combina somente fontes pertencentes ao mesmo split e cobre:

- `musica+voz`;
- `musica+outro`;
- `voz+outro`;
- `musica+voz+outro`.

Cada fonte é carregada no offset registrado, tem DC removido, é normalizada
por RMS e recebe o `gain_db` da receita. Se a soma exceder 0,99 de pico, um
único ganho comum evita clipping sem alterar a relação entre fontes. As
receitas são JSONL e o áudio misto é produzido em memória, sem duplicar o
MUSAN em disco.

```bash
uv run python scripts/build_musan_mixtures.py \
  --count-per-combination-split 2 \
  --output artifacts/musan_smoke_mixtures.jsonl

uv run python scripts/prepare_mixtures.py \
  --recipes artifacts/musan_smoke_mixtures.jsonl \
  --output artifacts/musan_smoke_mixture_features.npz

uv run python scripts/merge_features.py \
  artifacts/musan_smoke_features.npz \
  artifacts/musan_smoke_mixture_features.npz \
  --output artifacts/musan_smoke_combined_features.npz

uv run python scripts/train.py \
  --features artifacts/musan_smoke_combined_features.npz \
  --output artifacts/musan_smoke_combined_model.joblib
```

O smoke test histórico produziu 24 misturas, tensores na antiga forma
`128 × 6 × 5 × 2` e um conjunto combinado de 51 janelas. Os artefatos são
anteriores à correção do eixo de taxa e não devem ser usados com o baseline
atual. Na avaliação
das oito misturas de teste, o fluxo obteve micro-F1 de 0,778 e mAP de 0,876.
Esses valores comprovam apenas que targets simultâneos são aprendidos e
avaliados corretamente; a amostra é pequena demais para estimar generalização.

Para um benchmark maior, aumentar `--count-per-combination-split`, manter as
receitas versionadas e ajustar thresholds exclusivamente na validação.

### 9.3 Benchmark preliminar corrigido de 300 janelas

Foi executado um benchmark intermediário com:

- 90 gravações puras: 10 por classe e split;
- duas janelas uniformemente espaçadas por gravação pura: 180 tensores;
- 120 misturas: 10 por combinação e split;
- 300 tensores no total, 100 por split;
- HOSVD ajustada somente nas 100 amostras de treino;
- tensor por janela: `128 × 12 × 5`;
- ranks HOSVD aprendidos nos três modos: `(20, 2, 3)`;
- thresholds ajustados somente nas 100 amostras de validação.

Thresholds calibrados:

| Rótulo | Threshold |
|---|---:|
| música | 0,42 |
| voz | 0,46 |
| outro | 0,30 |

Resultados nas 100 amostras de teste:

| Métrica | Threshold 0,50 | Calibrado |
|---|---:|---:|
| macro-F1 | 0,683 | 0,694 |
| micro-F1 | 0,681 | 0,693 |
| mAP | 0,693 | 0,693 |
| exact-match accuracy | 0,150 | 0,240 |
| Hamming loss (menor é melhor) | 0,333 | 0,390 |

F1 calibrado por rótulo:

| Música | Voz | Outro |
|---:|---:|---:|
| 0,626 | 0,676 | 0,780 |

A calibração aumentou recall e exact-match, mas também elevou falsos positivos,
refletidos no Hamming loss. O critério final de threshold deve ser escolhido
conforme o custo operacional, não apenas pelo F1 individual. O desempenho por
combinação ainda é instável: o modelo reconheceu todas as misturas triplas do
teste, mas teve dificuldade com classes puras e overlaps duplos. Isso indica
necessidade de mais diversidade por classe, não somente mais misturas.

Comparação estrutural, mantendo exatamente as mesmas 300 janelas:

| Organização | Macro-F1 calibrado | Micro-F1 | mAP | Exact-match |
|---|---:|---:|---:|---:|
| antiga `128 × 6 × 5 × 2` | 0,700 | 0,698 | 0,698 | 0,250 |
| artigo `128 × 12 × 5` | 0,694 | 0,693 | 0,693 | 0,240 |

A diferença é pequena e este benchmark não permite declarar superioridade.
O tensor 3D permanece o baseline porque reproduz a organização do artigo; a
variante com direção como modo separado poderá ser mantida como ablação.

Comandos adicionais:

```bash
uv run python scripts/calibrate.py \
  --features artifacts/musan_benchmark_signed_features.npz \
  --model artifacts/musan_benchmark_signed_uncalibrated.joblib \
  --output artifacts/musan_benchmark_signed_model.joblib

uv run python scripts/evaluate.py \
  --features artifacts/musan_benchmark_signed_features.npz \
  --model artifacts/musan_benchmark_signed_model.joblib \
  --split test \
  --output artifacts/musan_benchmark_signed_report.json
```

## 10. Critérios para migrar à NSL_Dataset

A migração deve ocorrer quando o teste MUSAN demonstrar:

- leitura e resampling sem erros;
- manifestos reproduzíveis e sem IDs/fontes entre partições;
- extração coclear/cortical estável;
- HOSVD ajustada apenas no treino;
- deteção de classes puras e overlaps sintéticos;
- segmentos de música e voz realmente sobrepostos na saída;
- relatório por SNR e fonte;
- tempo e memória aceitáveis para ampliar o corpus.

## 11. Limitações do MUSAN para este projeto

- não contém timestamps detalhados de vocais dentro da música;
- classes principais são majoritariamente arquivos puros, não streams
  naturalmente sobrepostos;
- o volume de ruído é muito menor em horas que fala e música;
- áudio a 16 kHz precisa ser convertido para o perfil NSL fiel de 8 kHz;
- metadados de identidade de locutor são incompletos;
- `Y` é um weak label de presença vocal, não uma segmentação temporal.

Por isso, o MUSAN é adequado para validar a engenharia e estabelecer um
baseline, mas a validação final de segmentação temporal deverá usar a
`NSL_Dataset` com anotações de intervalos e overlaps reais.
