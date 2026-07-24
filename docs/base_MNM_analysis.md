# Análise da base MNM para o cenário de TV

## 1. Origem

Descrição fornecida pelo cliente: [base_MNM.md](base_MNM.md).

```text
Áudio:   /Users/dirceusilva/Documents/BancoDados/MNM/MNM/audios
Rótulos: /Users/dirceusilva/Documents/BancoDados/MNM/MNM/labels_completos
```

A análise foi executada em 22 de julho de 2026 e repetida após as correções
manuais informadas pelo responsável pela base. Na mesma data, os arquivos TXT
foram normalizados; os OGG não foram alterados.

## 2. Inventário

| Item | Quantidade |
|---|---:|
| Áudios OGG | 119 |
| Arquivos TXT de marcação | 117 |
| Pares exatos áudio/rótulo | 117 |
| Áudios sem rótulo | 2 |
| Rótulos sem áudio | 0 |
| Duração total dos áudios | 123,313 h |
| Duração dos 117 áudios pareados | 120,647 h |
| Segmentos anotados | 22.075 |

Todos os áudios foram lidos sem erro:

- codec Vorbis/OGG;
- mono;
- 103 arquivos a 16 kHz;
- 16 arquivos a 11.025 Hz.

Os dois áudios sem arquivo de rótulo são:

```text
1886692_20241008222028.ogg
tarefa_hoje_em_dia_+_108_12022016000000 (cópia).ogg
```

O segundo parece uma cópia de um arquivo já existente e deve ser verificado
por hash/acústica antes de qualquer uso.

## 3. Formato das marcações

Cada linha contém:

```text
inicio_em_segundos<TAB>fim_em_segundos<TAB>rotulo
```

Os tempos originalmente usavam vírgula decimal. Após a normalização de 22 de
julho de 2026, usam ponto decimal:

```text
57.684241    59.398633    MUR
59.398633    60.911331    MIM
60.911331    61.718104    MUS
```

As marcações são intervalos exclusivos: as combinações aparecem como um único
código. Para o projeto, esses códigos devem ser expandidos para três bits
independentes.

## 4. Mapeamento dos rótulos

| MNM | Significado | `musica` | `voz` | `outro` |
|---|---|---:|---:|---:|
| `MUS` | música pura | 1 | 0 | 0 |
| `VOZ` | voz pura | 0 | 1 | 0 |
| `RUI` | ruído/outro | 0 | 0 | 1 |
| `MIM` | música + voz | 1 | 1 | 0 |
| `MUR` | música + ruído | 1 | 0 | 1 |
| `VOR` | voz + ruído | 0 | 1 | 1 |
| `SIL` | silêncio | 0 | 0 | 0 |

`SIL` não estava documentado em `base_MNM.md`, mas aparece 1.476 vezes. Ele
deve significar ausência das três classes, não `outro`.

Não existe um código documentado para música + voz + ruído. É necessário
confirmar com o cliente se:

- essa combinação não foi marcada;
- `MIM` pode conter ruído incidental;
- ou falta um rótulo triplo na ontologia original.

Também é necessário confirmar que `RUI` corresponde semanticamente ao
`outro` desejado pelo produto, incluindo efeitos, aplausos e sons não musicais,
e não apenas ruído técnico.

## 5. Distribuição observada

| Código | Segmentos | Horas aproximadas |
|---|---:|---:|
| `MUS` | 6.606 | 57,930 |
| `VOZ` | 1.910 | 14,123 |
| `RUI` | 1.729 | 2,537 |
| `MIM` | 6.739 | 33,688 |
| `MUR` | 2.033 | 4,171 |
| `VOR` | 1.582 | 6,834 |
| `SIL` | 1.476 | 1,362 |

Após expansão multilabel, a cobertura aproximada é:

| Saída | Horas positivas |
|---|---:|
| `musica` | 95,789 |
| `voz` | 54,645 |
| `outro` | 13,542 |

Há forte desbalanceamento contra `outro`. Métricas globais devem ser
acompanhadas de resultados por label, por código MNM e por família de programa.

## 6. Normalização realizada

Antes da alteração foi criado o backup:

```text
artifacts/backups/mnm_labels_completos_before_normalization_20260722.tar.gz
SHA-256: d7d01181dd8cf71ad7fd6dc459cf95ac030dc1a1a00b37f62bcaba011ed16968
```

Mapeamentos confirmados e aplicados:

```text
MIX  -> MIM  (8)
MUIM -> MIM  (1)
MMIM -> MIM  (1)
MIIM -> MIM  (1)
MIN  -> MIM  (1)
M    -> MUS  (1)
,I,  -> MIM  (1)
```

Os dois campos de tempo de todas as linhas foram convertidos de vírgula para
ponto decimal. A auditoria pós-alteração confirmou:

```text
117 arquivos alterados
22.198 linhas normalizadas
0 campos de tempo com vírgula
0 rótulos desconhecidos
```

Distribuição após a normalização:

| Código | Segmentos |
|---|---:|
| `MIM` | 6.739 |
| `MUS` | 6.606 |
| `VOZ` | 1.910 |
| `RUI` | 1.729 |
| `MUR` | 2.033 |
| `VOR` | 1.582 |
| `SIL` | 1.476 |

## 7. Reauditoria após as correções

### 7.1 Linhas sem rótulo — resolvido

Foram preenchidas as quatro linhas anteriormente incompletas:

```text
tarefa_domingo_espetacular_+_108_06032016095125.txt:1567 -> MIM
tarefa_domingo_espetacular_+_108_14022016000000.txt:359 -> MUS
tarefa_edc_brasil_2_edicao_+_1_06112015093127.txt:134 -> MIM
tarefa_encontro_+122_17082016085800.txt:106 -> MIM
```

A reauditoria encontrou zero linhas malformadas e zero rótulos desconhecidos.

### 7.2 Segmentos inválidos — resolvido

O arquivo `tarefa_clipe_e_letra_+_1_25112015080031.txt` foi corrigido. A
reauditoria encontrou zero segmentos de duração nula ou negativa.

### 7.3 Continuidade temporal — avisos residuais

Ainda existem 182 fronteiras que não são numericamente idênticas, distribuídas
por 19 arquivos. Entretanto, após as correções:

- a maior lacuna é de 0,437 s;
- a maior sobreposição é de 0,125 s;
- nenhuma diferença absoluta supera 0,5 s.

Essas ocorrências devem ser registradas como avisos de precisão/alinhamento,
mas não justificam excluir arquivos do benchmark. No carregamento, fronteiras
com diferença de até 0,5 s devem ser conciliadas no ponto médio, preservando a
ordem dos rótulos e sem criar uma nova classe.

### 7.4 Divergência entre anotação e áudio — resolvido

Os cinco arquivos com divergência próxima de 300 segundos foram corrigidos:

```text
tarefa_eu_que_mando_twitter_ii_+_1_21102015093005
tarefa_terapia_do_amor_+_1_15102015133032
tarefa_clipe_e_letra_2_+_1_14122015210009
tarefa_eu_q_mando_twitter_+_1_21102015040020
tarefa_eu_q_mando_twitter_+_1_22102015040018
```

A reauditoria confirmou que nenhum dos 117 pares apresenta diferença absoluta
superior a 0,5 s entre o final anotado e a duração do áudio.

## 8. Subconjunto inicial confiável

Aplicando os critérios atualizados:

- somente códigos conhecidos;
- três campos por linha;
- duração positiva;
- tolerância de até 0,5 s nas fronteiras temporais;
- diferença entre fim anotado e áudio menor ou igual a 0,5 s;

Após as correções e a reauditoria, resultam:

```text
117 arquivos aprovados
0 arquivos pareados em quarentena
120,647 horas aprovadas
```

Os 117 arquivos pareados podem ser usados no primeiro benchmark de TV. Os dois
áudios sem rótulo continuam fora da avaliação até receberem marcação; a cópia
também deve ser verificada por hash ou comparação acústica.

## 9. Divisão para desenvolvimento, validação e teste

Os arquivos representam episódios de aproximadamente 68 famílias de
programas. Episódios do mesmo programa possuem identidade acústica, vinhetas,
locutores e padrões editoriais semelhantes. Portanto, não se deve dividir por
arquivo ou janela aleatoriamente.

Dividir por família de programa:

```text
50% das famílias -> development/domain adaptation
20% das famílias -> validation/thresholds
30% das famílias -> test bloqueado
```

Regras:

1. todos os episódios de uma família ficam no mesmo split;
2. todas as janelas de um episódio ficam no mesmo split;
3. thresholds são ajustados somente em validation;
4. test não participa de seleção de pipeline ou hiperparâmetros;
5. a distribuição dos sete códigos deve ser auditada após a divisão;
6. programas de música, jornalismo, novelas e auditório devem estar
   representados em validação e teste quando possível.

O conjunto `development` pode ser usado para adaptação ao domínio de TV. Para
medir generalização pura a partir de MUSAN/NSL, executar também uma avaliação
zero-shot antes de qualquer ajuste com MNM.

## 10. Protocolos de avaliação recomendados

### 10.1 MNM zero-shot

Usar os modelos treinados em MUSAN sem ajuste com MNM. Objetivo: medir mudança
de domínio para TV real.

### 10.2 MNM domain adaptation

Usar somente o split `development` para ajuste ou fine-tuning, `validation`
para thresholds e `test` para o resultado bloqueado dentro da MNM. Como os
rótulos são fracos, esse resultado caracteriza o domínio de TV, mas não
substitui o teste final em uma base forte.

### 10.3 Comparação pareada

Avaliar nos mesmos intervalos:

- cortical-HOSVD com taxa assinada;
- cortical com direção separada;
- log-mel;
- MFCC.

Reportar:

- frame-F1 e average precision por saída;
- métricas por código original (`MUS`, `VOZ`, `MIM`, etc.);
- exact-match e Hamming loss;
- event-F1, IoU, onset/offset e falsos eventos por hora;
- resultados por família de programa;
- matriz de erros nas transições entre códigos.

## 11. Conversão para janelas

Para uma janela `[t0, t1]`, expandir primeiro cada código MNM para os três bits.
Um label fica ativo quando sua sobreposição temporal satisfizer o limiar
definido. Recomenda-se:

- treino por janela: sobreposição mínima de 50%;
- avaliação frame a frame: usar o estado no timestamp central;
- avaliação por eventos: manter os intervalos originais, sem arredondamento;
- excluir ou marcar separadamente janelas que cruzam transições.

Para streaming com janela de 1 s e hop de 0,25 s, o timestamp da decisão deve
ser associado ao centro ou ao fim da janela de forma documentada e consistente.

## 12. Uso como referência de TV

A MNM é especialmente adequada porque contém TV real e uma grande quantidade
de música com voz (`MIM`), cenário central de novelas, auditório, videoclipes e
programas musicais.

As anotações da MNM devem ser tratadas como **rótulos fracos**. A marcação foi
realizada por diversas pessoas e, apesar das correções estruturais desta
auditoria, ainda pode conter:

- erros na escolha do rótulo;
- diferenças de interpretação entre anotadores;
- imprecisão nas bordas de início e fim dos eventos;
- inconsistências em transições e sobreposições.

A aprovação estrutural dos 117 pares significa que os arquivos podem ser
processados, e não que cada rótulo tenha sido validado perceptualmente. Por
isso, a MNM deve servir principalmente como referência dos tipos de programa e
das condições de TV encontrados na prática, além de permitir adaptação inicial
ao domínio e análise exploratória de erros.

Ela deve cumprir quatro papéis:

1. **Referência de domínio:** caracterizar a distribuição real de TV;
2. **Adaptação inicial:** fornecer exemplos fracos para pré-treino ou ajuste de
   domínio, com técnicas robustas a ruído de rótulo;
3. **Validação exploratória:** calibrar thresholds e decisões de streaming em
   famílias separadas, interpretando os resultados como estimativas;
4. **Teste de domínio:** medir generalização em programas não vistos, sem
   confundir esse resultado com a avaliação final de referência.

Não deve substituir a base controlada descrita em [dataset_plan.md](dataset_plan.md).
A base controlada permite variar SIR, SNR e condições acústicas; MNM fornece
realismo e marcação do cliente, mas não contém stems nem SNR/SIR conhecidos.

Para o **fine-tuning final** e para a avaliação conclusiva será necessária uma
base forte, anotada com protocolo único, ontologia inequívoca, revisão das
bordas e controle de qualidade — idealmente com dupla anotação e adjudicação
dos desacordos. Essa base forte deve permanecer separada da MNM e possuir um
conjunto de teste bloqueado que não participe do desenvolvimento.

## 13. Ações necessárias antes do primeiro benchmark

1. Implementar parser dos TXT normalizados com ponto decimal e validação estrita.
2. Gerar relatório máquina-legível de problemas por arquivo.
3. Manter os 117 pares no conjunto utilizável e registrar as 182 pequenas
   descontinuidades como avisos de alinhamento.
4. Confirmar com o cliente `RUI` e a ausência do rótulo triplo; `SIL` já foi confirmado.
5. Definir famílias de programas e congelar os splits.
6. Gerar manifesto JSONL canônico sem alterar os OGG/TXT originais.
7. Executar primeiro a avaliação zero-shot dos quatro pipelines.
8. Planejar e produzir a base forte para o fine-tuning e a avaliação finais,
   com dupla anotação, adjudicação e revisão de bordas.
9. Registrar o experimento e os artefatos no diário da pesquisa.
