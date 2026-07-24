# Experimentos

Cada experiência deve possuir um JSON imutável contendo:

- identificador e data;
- hipótese/objetivo;
- dataset, manifestos, splits e seed;
- pipeline e dimensões tensoriais;
- hiperparâmetros e thresholds;
- métricas de validação/teste;
- caminhos dos artefatos;
- decisão tomada e limitações.

Se um experimento for repetido com qualquer mudança, crie um novo ID em vez
de sobrescrever o JSON. Artefatos grandes permanecem em `artifacts/`; o JSON
é o índice reproduzível. Resultados inválidos ou negativos também devem ser
mantidos e marcados no campo `status`.

Baselines convencionais usam `scripts/prepare_conventional.py` e
`scripts/train_conventional.py`. Eles devem receber os mesmos manifestos e
receitas do experimento cortical comparado.

Representações disponíveis:

```bash
# Baseline do artigo
--representation signed_rate

# Ablação histórica
--representation separate_direction
```
