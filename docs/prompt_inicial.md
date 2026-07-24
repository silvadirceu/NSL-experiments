# Requisito incial: 
1) Tendo por base o artigo "artigos/Discrimination of Speech From Nonspeech Based on Multiscale Spectr-Temporal Modulations.pdf" o prompt abaixo deve ser avaliado segundo as técnicas descritas no artigo e nos outros associados
2) Os códigos disponibilizados em Matlab na pasta software implementam as técnicas descritas
3) o objetivo base é de traduzir a lógica dos artigos e códigos MATLAB para uma implementação robusta em Python para detecção de música e voz em condições extremas de ruído.
4) qualquer dúvida, reveja os artigos e cóigos em matlab disponibilizados incialmente. 
5) crie primeiro uma especificação e plano de trabalho paa essa pesquisa
6) caso precise, busque informações na web
---

# **Prompt de Desenvolvimento: Sistema de Detecção de Áudio em Baixa SNR (Python)**

**Objetivo:**
Como  pequisador em Processamento digital de sinais de áudio, o objetivo é desenvolver um pipeline em Python para a detecção e discriminação de voz e música em streams de áudio de baixa relação sinal-ruído (SNR), utilizando como base o **Modelo Auditivo Espectrotemporal Multiescala** (Mesgarani et al.) e técnicas de decomposição tensorial (HOSVD).

**Contexto Técnico (Baseado nas Fontes):**
1.  **Modelo Auditivo:** O sistema deve processar o áudio em dois estágios: um estágio coclear (geração do espectrograma auditivo) e um estágio cortical (análise de modulações espectrotemporais via transformada Wavelet 2D afim com filtros Gabor/STRFs).
2.  **Representação de Características:** Extração de taxas (Rates \\(\omega\\)) de 1 a 32 Hz e escalas (Scales \\(\Omega\\)) de 0,5 a 8 ciclos/oitava.
3.  **Redução de Dimensionalidade:** Implementação de **Higher Order SVD (HOSVD)** para converter o tensor quadridimensional (tempo, frequência, taxa, escala) em um vetor de características compacto e discriminativo.
4.  **Robustez ao Ruído:** Aplicação de filtragem no domínio de modulação, onde padrões de voz e música são separados de ruídos estocásticos (branco, rosa, industrial) através de suas assinaturas espectrotemporais distintas.

**Requisitos da Implementação em Python:**

1.  **Processamento de Sinal e Espectrogramas:**
    *   Utilizar bibliotecas como `Librosa` ou `SciPy` para a front-end acústica.
    *   Implementar o banco de filtros cocleares (Constant-Q) conforme descrito nas equações de integração temporal e retificação (LIN).

2.  **Transformada Wavelet Espectrotemporal:**
    *   Traduzir a lógica das STRFs (Spectro-Temporal Receptive Fields) do MATLAB para Python.
    *   Considerar o uso de `PyWavelets` ou camadas de convolução customizadas em `PyTorch/TensorFlow` que mimetizem o comportamento das MWCNN (Multi-level Wavelet CNN) para preservar informações de alta frequência sem perda por pooling.

3.  **Álgebra Tensorial (HOSVD):**
    *   Utilizar a biblioteca `Tensorly` ou `NumPy/SciPy` para realizar a decomposição de valores singulares de alta ordem.
    *   Implementar a redução de dimensionalidade por truncamento de valores singulares (TSVD) para otimizar o processamento em streaming.

4.  **Classificação e Fusão:**
    *   Implementar um classificador (SVM com kernel RBF ou uma rede neural leve).
    *   Opcional: Integrar uma arquitetura de **Multistream Fusion**, pesando diferentes fluxos de modulação para aumentar a precisão em ambientes ruidosos.

**Instruções de Tradução (MATLAB para Python):**
*   Substituir as funções do `MATLAB Tensor Toolbox` por operações equivalentes no `Tensorly`.
*   Converter os filtros de Gabor espectrotemporais definidos como respostas ao impulso (STRFs) em kernels de convolução 2D.
*   Garantir que a normalização e a preservação da fase (via transformada de Hilbert) sejam mantidas para permitir a reconstrução/denoising se necessário.

**Entregáveis Esperados:**
1.  Módulo de extração de características espectrotemporais.
2.  Algoritmo de redução HOSVD aplicado ao espectrograma cortical.
3.  Script de inferência para streaming de áudio com buffer circular para detecção em tempo real.

--- 

**Dica para o Desenvolvedor:** Foque na "seletividade direcional" dos filtros STRFs (upward e downward), pois essa característica é crucial para diferenciar o ritmo da música da cadência da fala em ambientes com muito ruído.