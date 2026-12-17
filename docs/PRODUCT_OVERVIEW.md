# Market Outlook Intelligence — Product Overview

## 1. Visão do produto

O **Market Outlook Intelligence** é uma plataforma institucional de inteligência de investimentos concebida para monitorar, coletar, processar, analisar e consolidar informações macroeconômicas e de mercado publicadas ou apresentadas por instituições financeiras e gestores globais.

A plataforma transforma fontes heterogêneas — vídeos, transcrições de comitês, relatórios institucionais, pesquisas e comentários de mercado — em dados estruturados, análises rastreáveis e relatórios comparáveis ao longo do tempo.

O produto apoiará o trabalho do Comitê Internacional de Investimentos da Asset, oferecendo uma visão organizada do que instituições selecionadas estão discutindo, esperando e recomendando.

## 2. Problema que o produto resolve

A análise institucional de mercado depende de conteúdos dispersos em diferentes canais e formatos. A coleta manual, leitura, transcrição, síntese e comparação histórica consomem tempo e dificultam identificar mudanças de convicção, divergências e convergências entre instituições.

O sistema busca:
- reduzir o esforço operacional de pesquisa e consolidação;
- padronizar a leitura de fontes distintas;
- preservar evidências e contexto das afirmações;
- comparar visões atuais com publicações anteriores;
- produzir uma base histórica de inteligência institucional;
- preparar insumos objetivos para a discussão do comitê próprio.

## 3. Objetivos de negócio

1. Automatizar a descoberta de novos conteúdos nas fontes selecionadas.
2. Capturar documentos, vídeos e transcrições disponíveis.
3. Extrair visões macroeconômicas e de investimento em formato padronizado.
4. Identificar cenários, riscos, gatilhos e indicadores a monitorar.
5. Distinguir consenso institucional de opiniões individuais.
6. Detectar mudanças de posicionamento e divergências entre fontes.
7. Gerar consolidações mensais para o Comitê Internacional.
8. Manter histórico pesquisável, versionado e auditável.

## 4. Usuários e uso pretendido

**Usuários primários:** equipe de investimentos internacionais, analistas e membros do Comitê Internacional.

**Uso principal:** preparar reuniões e decisões do comitê próprio, oferecendo uma leitura estruturada das fontes externas.

**Fora do mandato do produto:** substituir o julgamento do comitê, emitir ordens, gerir carteiras automaticamente ou transformar opiniões externas em alocações obrigatórias.

## 5. Escopo e priorização das fontes

### MVP

A primeira fonte prioritária é o **GAAC — Global Asset Allocation Committee da XP**. O primeiro ciclo deve validar o pipeline completo com essa fonte antes de ampliar o universo.

O MVP deve:
- cadastrar a fonte e seus canais oficiais;
- monitorar novos conteúdos;
- identificar vídeos/publicações ainda não processados;
- obter transcrição ou texto de origem quando disponível;
- analisar o conteúdo com IA;
- armazenar conteúdo, extração, evidências e versões;
- permitir revisão humana;
- gerar síntese estruturada e relatório.

### Expansão planejada

A arquitetura deverá aceitar:
- outros comitês e canais de vídeo;
- outlooks institucionais;
- High Conviction Views;
- relatórios de research;
- comentários e posicionamentos de mercado.

BlackRock, High Convictions e Mensaia foram citados como possíveis fontes futuras ou referências. A seleção definitiva, URLs, canais e prioridade de cada uma ainda deve ser confirmada. Duas fontes adicionais de YouTube também foram mencionadas, mas seus nomes/links não estão especificados neste documento.

A diretriz é começar com aproximadamente três ou quatro fontes prioritárias, evitando excesso de conteúdo de baixo valor.

## 6. Pipeline operacional

1. **Source Registry:** cadastro das instituições, canais, páginas, tipos de fonte e parâmetros de monitoramento.
2. **Discovery:** monitoramento periódico para detectar novos vídeos, relatórios ou publicações.
3. **Ingestion:** captura dos metadados e do conteúdo disponível.
4. **Transcription / Text Extraction:** obtenção de transcrições, legendas ou texto de documentos; quando indisponível, registrar a limitação e avaliar processamento por speech-to-text/OCR.
5. **AI Analysis:** extração estruturada das visões, decisões, cenários, riscos e evidências.
6. **Validation:** revisão humana, correção e aprovação.
7. **Historical Storage:** armazenamento versionado para consulta e comparação.
8. **Cross-Source Intelligence:** comparação entre instituições e identificação de convergências/divergências.
9. **Monthly Consolidation:** geração do Market Outlook mensal para o comitê.

## 7. Framework de inteligência

Cada análise deve cobrir, quando houver informação explícita na fonte:

- cenário macroeconômico global e regional;
- crescimento, atividade, inflação e emprego;
- política monetária, bancos centrais e curvas de juros;
- renda fixa, duration, qualidade de crédito e spreads;
- ações, regiões, setores e estilos;
- moedas e commodities;
- cenários base, otimista, pessimista e riscos de cauda;
- gatilhos e eventos que poderiam alterar o cenário;
- posicionamento e decisões formais do comitê;
- temas estruturais, como tecnologia/IA, geopolítica e demografia;
- implicações qualitativas para asset allocation;
- indicadores e eventos a monitorar;
- horizonte temporal e nível de convicção;
- mudanças em relação à reunião ou publicação anterior.

O sistema não deve produzir pesos de alocação automaticamente nesta etapa. A tradução das visões em direcionamento macro e asset allocation é responsabilidade do comitê próprio.

## 8. Comparação institucional e inteligência histórica

A plataforma deverá comparar visões equivalentes entre fontes e ao longo do tempo, identificando:
- consenso ou convergência;
- divergências relevantes;
- mudanças de direção ou convicção;
- novas teses e temas emergentes;
- revisões de premissas macroeconômicas;
- riscos que ganharam ou perderam relevância.

Comparações devem considerar diferenças de data, horizonte, definição e contexto. Não se deve classificar duas opiniões como divergentes sem verificar se tratam do mesmo horizonte e da mesma variável.

## 9. Entregáveis

- ficha estruturada por vídeo, reunião ou publicação;
- resumo executivo por fonte;
- extração temática detalhada;
- registro de posicionamentos e decisões;
- matriz de cenários e riscos;
- comparação com análises anteriores;
- comparação entre instituições;
- relatório consolidado mensal para o Comitê Internacional;
- histórico pesquisável com evidências e versões.

## 10. Princípios de qualidade e governança

- Toda afirmação material deve apontar para uma evidência da fonte.
- Em vídeos, preservar timestamp quando disponível.
- Em documentos, preservar página, seção ou referência equivalente.
- Distinguir fatos observados, dados citados, expectativas de mercado, opinião individual, consenso do comitê, decisão formal e recomendação.
- Não inventar números, autores, participantes, datas, timestamps ou recomendações.
- Não interpretar ausência de comentário como posição neutra.
- Registrar confiança/limitações da extração.
- Manter o material original e as versões da análise.
- Exigir validação humana antes de tratar uma extração como visão institucional aprovada.

## 11. Relação com o Investment Intelligence Engine

O Market Outlook Intelligence é a camada de inteligência externa e preparação do comitê. Em uma etapa posterior, as decisões aprovadas pelo Comitê Internacional poderão alimentar o direcionamento macro e de asset allocation de um Investment Intelligence Engine mais amplo.

Nesse fluxo futuro:
1. fontes externas são coletadas e analisadas;
2. o comitê próprio debate e aprova suas visões;
3. o direcionamento macro e de alocação é formalizado;
4. esse direcionamento pode servir como restrição ou referência para análises de carteiras individuais.

Essa integração futura não altera o escopo do MVP descrito aqui.



## 12. Padronização de views e inteligência histórica

A plataforma deverá manter duas dimensões históricas complementares:

1. **Institutional History:** evolução das visões de cada instituição ao longo do tempo, incluindo mudanças de direção, convicção, horizonte, premissas e justificativas.
2. **Cross-Institutional Comparison:** comparação entre instituições em temas equivalentes, identificando convergências, divergências e mudanças recentes.

Cada view deverá preservar a terminologia e a classificação originais da fonte e, em paralelo, receber uma classificação normalizada para comparação:

- **Direção:** muito negativa, negativa, neutra, positiva ou muito positiva.
- **Convicção:** baixa, moderada ou alta.
- **Horizonte:** curto, médio ou longo prazo.

A classificação normalizada não substitui nem altera a declaração original. Quando a fonte não explicitar uma dimensão e não houver base suficiente para normalização, o campo deverá permanecer como não informado. Inferências permitidas deverão ser identificadas como tais, com justificativa e confiança da extração separada da convicção atribuída à view.

## 13. Modelo de relatórios e apresentação consolidada

O GAAC é a primeira fonte e um relatório-base, não o relatório final do produto. A arquitetura deverá suportar novas fontes sem alterar a estrutura central.

Os entregáveis serão organizados em três níveis:
- **Source Reports:** análises individuais por reunião, publicação ou instituição, mantendo atribuição e evidências.
- **Comparative Intelligence:** comparação histórica dentro de cada instituição e entre instituições.
- **Consolidated Market Outlook:** relatório integrado, visualmente amigável e executivo, com dashboards, matrizes, gráficos, linha do tempo, convergências, divergências e riscos.

O relatório consolidado deverá identificar claramente quais instituições sustentam cada opinião. A síntese da IA não deverá ser apresentada como recomendação própria nem como consenso quando não houver evidência suficiente. O formato visual deverá priorizar leitura rápida e navegação, preservando links para análises de origem e evidências.
