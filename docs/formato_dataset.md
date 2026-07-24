# Formato do dataset NSL

Raiz padrão:

```text
/Users/dirceusilva/Documents/BancoDados/NSL_Dataset
```

O pipeline não escreve na raiz. Tensores, modelos e relatórios devem ser
guardados dentro do repositório ou noutro diretório de artefatos.

## Opção A — eventos separados

```text
NSL_Dataset/
  train/
    mus/                  # musica, music e mus são aceites
      faixa_001.wav
    speech/               # voz, voice e speech são aceites
      fala_001.wav
    outro/                # outro, other e noise são aceites
      maquina_001.wav
  validation/
    ...
  test/
    ...
```

As pastas de split são opcionais; sem elas, os rótulos podem ficar diretamente
na raiz e `--format events` atribui inicialmente o split `train`. Todo o
ficheiro recebe o rótulo da pasta. Este formato é simples, mas não
representa sobreposição. A separação em treino/validação/teste deve ser feita
posteriormente por manifesto e por fonte, nunca por janelas aleatórias.

Preparação:

```bash
uv run python scripts/prepare_dataset.py \
  --format events \
  --output artifacts/features_events.npz
```

## Opção B — streams rotulados

CSV com uma linha por intervalo:

```csv
id,audio,split,label,start,end
stream_001,streams/stream_001.wav,train,musica,0.0,18.4
stream_001,streams/stream_001.wav,train,voz,4.2,11.8
stream_001,streams/stream_001.wav,train,outro,15.0,17.0
```

As linhas `musica` e `voz` podem sobrepor-se. Elas continuam sendo dois
rótulos distintos e serão convertidas em targets multilabel independentes.

Preparação:

```bash
uv run python scripts/prepare_dataset.py \
  --format csv \
  --annotations /caminho/anotacoes.csv \
  --output artifacts/features_streams.npz
```

## Manifesto JSONL canônico

Também é possível fornecer diretamente um objeto por gravação:

```json
{"id":"stream_001","audio":"streams/stream_001.wav","split":"train","annotations":[{"label":"musica","start":0.0,"end":18.4},{"label":"voz","start":4.2,"end":11.8}]}
```

Valores válidos:

- `split`: `train`, `validation`, `test`;
- `label`: `musica`, `voz`, `outro`;
- tempos: segundos, com `0 <= start < end`;
- áudio: caminho dentro da raiz do dataset.

## Treino, avaliação e inferência

```bash
uv run python scripts/train.py \
  --features artifacts/features_streams.npz \
  --output artifacts/model.joblib

uv run python scripts/evaluate.py \
  --features artifacts/features_streams.npz \
  --model artifacts/model.joblib \
  --split test

uv run python scripts/infer.py audio.wav --model artifacts/model.joblib
```
