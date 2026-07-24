# Plano da base controlada de treino e avaliação

## 1. Objetivo

A base deve suportar duas aplicações distintas:

1. deteção de música e voz em streaming com ruído ambiente elevado, comum em
   casas de show, carros de som, carnaval, restaurantes e ruas;
2. deteção de música e voz em áudio de televisão, normalmente mais controlado
   e com a voz acima da música de fundo.

As saídas são independentes:

```text
musica
voz
outro
```

Quando música e voz coexistirem, devem existir dois segmentos temporalmente
sobrepostos. Não existe o rótulo combinado `voz+musica`.

## 2. Organização proposta

É necessário separar rigorosamente:

1. fontes isoladas usadas no treino;
2. fontes isoladas reservadas para construir streams de validação;
3. fontes isoladas reservadas para construir streams de teste;
4. receitas e anotações temporais dos streams.

```text
NSL_Dataset/
  isolated_train/
    music/
    speech/
    other/
    noise/
      white/
      babble/
      crowd/
      traffic/
      restaurant/
      vehicle/
      pa_system/
    rir/
      venues/
      vehicles/
      restaurants/
      tv_rooms/

  stream_sources_validation/
    music/
    speech/
    other/
    noise/
    rir/

  stream_sources_test/
    music/
    speech/
    other/
    noise/
    rir/

  streams/
    validation/
      live_noisy/
      tv/
    test/
      live_noisy/
      tv/

  manifests/
    isolated_train.jsonl
    validation_sources.jsonl
    test_sources.jsonl
    validation_streams.jsonl
    test_streams.jsonl
```

Nenhuma gravação, locutor, música, ruído ambiente real ou resposta ao impulso
deve atravessar essas divisões.

## 3. Conjunto isolado para treino

O conjunto isolado deve ensinar os padrões básicos de cada saída.

### 3.1 Voz

Incluir:

- fala masculina e feminina;
- diferentes idiomas e sotaques;
- fala normal, gritada, distante e sussurrada;
- locução, apresentação e conversa;
- canto;
- microfone próximo e distante;
- voz limpa e voz reproduzida por PA;
- fala com reverberação;
- fala comprimida ou levemente saturada.

Para os cenários de shows e TV, canto deve ativar `voz`. Música com vocal deve
ativar simultaneamente `musica=1` e `voz=1`.

### 3.2 Música

Incluir:

- instrumental;
- música com vocal;
- gêneros de carnaval;
- música eletrônica e percussiva;
- música acústica;
- música reproduzida por alto-falantes;
- música distante;
- música com clipping e compressão;
- música captada em espaços reverberantes.

Para treinar a classe isolada `musica`, deve-se começar com música
instrumental. Música com vocal entra posteriormente como exemplo multilabel.

### 3.3 Outro

Incluir eventos que não devem ser classificados como música ou voz:

- aplausos;
- buzinas;
- motores;
- sirenes;
- pratos e talheres;
- portas;
- chuva;
- vento no microfone;
- animais;
- efeitos de TV;
- ruído de público sem fala inteligível;
- silêncio e ruído de sistema.

### 3.4 Ruídos prioritários

1. ruído branco;
2. babble;
3. multidão;
4. restaurante;
5. trânsito;
6. motor e interior de veículo;
7. caixas de som e PA;
8. vento;
9. chuva;
10. ruído elétrico.

Assume-se que “bubble” se refere a ruído de fala múltipla do tipo `babble`.

### 3.5 Babble controlado

O babble deve ser gerado com 6, 8, 12 ou 20 locutores simultâneos, sempre
diferentes do locutor-alvo.

Registrar:

```text
número de locutores
idiomas
sexo
ganho de cada locutor
RMS final
seed
```

Babble não deve ativar `voz` quando usado como ruído de fundo. Nesse contexto,
`voz` representa a fala-alvo inteligível ou de interesse. Essa convenção deve
ser preservada nos manifestos porque babble contém fala acusticamente.

## 4. Aplicação 1 — streams com ruído elevado

Este conjunto representa shows, carnaval, carros de som, restaurantes e
ambientes externos.

### 4.1 Grade de SNR

Como a SNR observada é predominantemente menor ou igual a 0 dB, usar:

```text
-20, -15, -10, -5 e 0 dB
```

Adicionar uma pequena faixa de controle em `+5 dB`.

| SNR | Proporção sugerida |
|---:|---:|
| -20 dB | 10% |
| -15 dB | 20% |
| -10 dB | 25% |
| -5 dB | 25% |
| 0 dB | 15% |
| +5 dB | 5% |

O benchmark principal deve reportar separadamente:

```text
SNR <= -10 dB
-10 < SNR <= 0 dB
SNR > 0 dB
```

### 4.2 Cálculo de SNR e SIR

Usar RMS ativo, evitando que silêncios alterem artificialmente a potência:

```text
SNR = 10 log10(P_sinal_ativo / P_ruido)
```

Quando música e voz coexistirem, registrar duas relações:

- `foreground_snr_db`: foreground total versus ruído ambiente;
- `voice_to_music_sir_db`: voz versus música.

```json
{
  "foreground_snr_db": -10,
  "voice_to_music_sir_db": -5
}
```

### 4.3 Tipos de stream

Cada stream deve conter transições realistas:

- somente ruído;
- ruído + voz;
- ruído + música;
- ruído + música + voz;
- música entrando durante voz;
- voz entrando durante música;
- pausas curtas;
- fade-in e fade-out;
- cortes abruptos;
- eventos muito curtos;
- clipping;
- mudança de distância;
- mudança de SNR dentro do stream.

Exemplo:

```text
00:00–00:08  ruído
00:08–00:21  voz + ruído
00:21–00:34  música + ruído
00:29–00:42  voz + música + ruído
00:42–00:50  ruído
00:50–01:10  música + ruído
```

Entre `00:29` e `00:34`, os segmentos `voz` e `musica` se sobrepõem.

### 4.4 Processamento acústico

Variar:

- RT60 de 0,3 a 2,5 segundos;
- distância aparente;
- resposta de PA;
- clipping;
- compressão dinâmica;
- filtragem passa-banda;
- perda de graves ou agudos;
- eco;
- vento no microfone;
- áudio mono e estéreo convertido para mono;
- mudança gradual de ganho.

Quando representar propagação no local, aplicar reverberação à fonte antes de
misturá-la com o ruído ambiente.

## 5. Aplicação 2 — streams de TV

O cenário de TV deve ser avaliado separadamente porque possui outra
distribuição acústica.

### 5.1 Características

Normalmente há:

- voz mais forte que música;
- menor ruído ambiente;
- compressão dinâmica;
- cortes frequentes;
- música de fundo;
- aplausos e efeitos;
- fala simultânea;
- transições rápidas.

### 5.2 Relação voz/música

Usar SIR voz/música:

```text
0, +3, +6, +10 e +15 dB
```

| Voz sobre música | Proporção sugerida |
|---:|---:|
| 0 dB | 10% |
| +3 dB | 20% |
| +6 dB | 30% |
| +10 dB | 25% |
| +15 dB | 15% |

A voz deve dominar na maioria dos exemplos, mantendo uma parcela de casos
difíceis.

### 5.3 Tipos de conteúdo

- novela: diálogo com trilha;
- telejornal: fala quase limpa;
- programa de auditório: fala, música, público e aplausos;
- publicidade: voz, música e efeitos;
- show transmitido na TV;
- documentário: narração sobre música;
- entrevista;
- desenho ou animação com efeitos;
- transições e vinhetas.

### 5.4 TV direta e TV captada por microfone

Separar:

1. sinal de TV capturado diretamente;
2. TV captada por microfone dentro de uma sala.

No segundo caso, adicionar:

- reverberação da sala;
- ruído doméstico;
- ventilador;
- conversa ao fundo;
- distância da TV;
- resposta do microfone;
- variação do volume da televisão.

## 6. Separação das fontes

A divisão deve acontecer antes da criação dos streams:

| Conjunto | Uso |
|---|---|
| `isolated_train` | Ajuste HOSVD, SVM e augmentação |
| `stream_sources_validation` | Streams para thresholds e seleção |
| `stream_sources_test` | Avaliação final, nunca usada para decisões |

Proporção inicial:

```text
70% fontes de treino
15% fontes de validação
15% fontes de teste
```

Agrupar antes da divisão por:

- locutor;
- artista;
- faixa musical;
- local de gravação;
- arquivo de ruído;
- RIR;
- programa ou episódio de TV.

Janelas do mesmo arquivo nunca podem atravessar splits.

## 7. Tamanho sugerido

### 7.1 MVP controlado — fontes isoladas

- 20 horas de voz;
- 20 horas de música instrumental;
- 10 horas de outros eventos;
- 10 horas de ruídos;
- pelo menos 100 locutores;
- pelo menos 200 músicas;
- pelo menos 200 gravações ambientais.

### 7.2 Avaliação em streams

Para cada cenário:

```text
validação: 50 streams × 5 minutos = 4,2 horas
teste:     100 streams × 5 minutos = 8,3 horas
```

Total aproximado dos dois cenários: 25 horas de streams anotados.

Um piloto pode começar com 20 streams de 2 minutos por cenário.

## 8. Receita de stream

Cada stream deve possuir uma receita reproduzível:

```json
{
  "id": "live_test_0001",
  "scenario": "carnaval_street",
  "split": "test",
  "duration": 300.0,
  "seed": 4817,
  "acoustics": {
    "rir": "rir/venues/street_004.wav",
    "clipping_dbfs": -1.0
  },
  "sources": [
    {
      "label": "outro",
      "role": "background_noise",
      "audio": "noise/crowd_017.wav",
      "stream_start": 0.0,
      "source_offset": 18.3,
      "duration": 300.0
    },
    {
      "label": "musica",
      "audio": "music/song_203.wav",
      "stream_start": 35.0,
      "source_offset": 10.0,
      "duration": 80.0
    },
    {
      "label": "voz",
      "audio": "speech/speaker_091.wav",
      "stream_start": 62.0,
      "source_offset": 2.4,
      "duration": 25.0
    }
  ],
  "conditions": [
    {
      "start": 62.0,
      "end": 87.0,
      "foreground_snr_db": -10,
      "voice_to_music_sir_db": -5
    }
  ]
}
```

Ground truth derivado:

```json
[
  {"label": "musica", "start": 35.0, "end": 115.0},
  {"label": "voz", "start": 62.0, "end": 87.0},
  {"label": "outro", "start": 0.0, "end": 300.0}
]
```

## 9. Métricas

### 9.1 Por frame

- precision, recall e F1 por label;
- mAP;
- Hamming loss;
- exact-match;
- curvas por SNR e SIR.

### 9.2 Por evento

- event-F1;
- IoU temporal;
- erro de início;
- erro de fim;
- eventos perdidos;
- fragmentação;
- fusão indevida de eventos;
- falsos eventos por hora.

### 9.3 Streaming

- latência de início;
- latência de término;
- real-time factor;
- p95 de processamento;
- memória;
- comportamento em streams longos.

Tolerâncias iniciais:

```text
onset:  ±500 ms
offset: ±750 ms
```

Também reportar resultados com tolerância de 250 ms.

## 10. Matriz mínima de avaliação

| Pipeline | Ambiente ruidoso | TV |
|---|---|---|
| MFCC + SVM | por SNR/SIR | por SIR |
| Log-mel + SVM | por SNR/SIR | por SIR |
| Cortical-HOSVD + SVM | por SNR/SIR | por SIR |
| Direção separada | ablação | ablação |

A conclusão científica deve responder separadamente:

- qual representação é melhor abaixo de -10 dB;
- qual é melhor entre -10 e 0 dB;
- qual é melhor em TV;
- qual possui menor latência;
- qual produz menos falsos eventos por hora.

Os cenários `live_noisy` e `tv` devem permanecer como bases de avaliação
distintas. Uma média conjunta esconderia os comportamentos específicos que a
pesquisa precisa medir.

