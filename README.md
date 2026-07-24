# NSL Audio

Implementação Python inicial do modelo auditivo NSL para deteção multilabel de
`musica`, `voz` e `outro`. Os rótulos são independentes: voz sobre música gera
dois segmentos temporalmente sobrepostos, nunca um rótulo combinado.

## Ambiente

```bash
uv sync --extra test --python 3.11
uv run pytest
```

Python 3.11/3.12 é recomendado nesta máquina por compatibilidade entre Numba,
llvmlite e o LLVM instalado.

## Pipeline de características

```python
from nsl_audio.audio import load_audio
from nsl_audio.cochlea import CochlearFilterBank, auditory_spectrogram, default_filterbank_path
from nsl_audio.config import CochlearConfig, CorticalConfig
from nsl_audio.cortical import aggregate_time, cortical_representation

x = load_audio("audio.wav", sample_rate=8_000)
bank = CochlearFilterBank.from_mat(default_filterbank_path())
auditory = auditory_spectrogram(x, bank, CochlearConfig())
cortical = cortical_representation(
    auditory,
    frame_rate_hz=125.0,
    config=CorticalConfig(),
)
features = aggregate_time(cortical)
```

`librosa` é usado para I/O, resampling e baseline log-mel. A cadeia coclear
NSL usa os coeficientes originais `software/nsltools/aud24.mat`, pois um mel
spectrogram ou CQT não é numericamente equivalente a `wav2aud.m`.

## Segmentos multilabel

`probabilities_to_segments` recebe colunas na ordem `musica, voz, outro` e
processa cada coluna separadamente. Assim, intervalos de rótulos distintos
podem sobrepor-se.

## Dataset e CLIs

A raiz padrão é `/Users/dirceusilva/Documents/BancoDados/NSL_Dataset`. O
pipeline aceita eventos em pastas, CSV de intervalos de streams ou manifesto
JSONL. Consulte [docs/formato_dataset.md](docs/formato_dataset.md) para os
esquemas e comandos de preparação, treino, avaliação e inferência.

Para o teste inicial com MUSAN, consulte
[docs/formato_dataset_musan.md](docs/formato_dataset_musan.md). O gerador
`scripts/build_musan_manifest.py` exclui música vocal/desconhecida do conjunto
puro e cria splits reproduzíveis antes do janelamento.

As misturas sobrepostas são criadas como receitas, sem novos WAVs, por
`scripts/build_musan_mixtures.py`; `scripts/prepare_mixtures.py` renderiza cada
receita em memória e `scripts/merge_features.py` une tensores puros e mistos.

## Evolução da pesquisa

O histórico de hipóteses, pipelines, resultados e decisões está em
[docs/evolucao_pesquisa.md](docs/evolucao_pesquisa.md). Cada execução científica
possui um manifesto imutável em [experiments/](experiments/README.md). O
baseline usa `--representation signed_rate`; a variante
`separate_direction` permanece reproduzível como ablação.
