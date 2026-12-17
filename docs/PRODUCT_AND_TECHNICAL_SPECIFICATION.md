# Market Outlook Intelligence — Especificação Funcional e Técnica

**Versão:** 1.0  
**Status:** Documento-base para implementação do MVP  
**Produto:** Market Outlook Intelligence  
**Repositório:** Valor-Sandbox/Market-Outlook-Intelligence-MVP

---

## 1. Resumo executivo

O Market Outlook Intelligence é uma plataforma institucional de inteligência de investimentos destinada a monitorar as principais instituições financeiras e casas de mercado, estruturar suas visões macroeconômicas e de alocação, acompanhar mudanças de sentimento e convicção e consolidar essas informações em inteligência comparável e rastreável.

O resultado esperado é permitir que a equipe de investimentos e o Comitê Internacional compreendam, de forma rápida e fundamentada:

1. O que cada instituição está pensando sobre o cenário global.
2. Qual é o sentimento predominante por tema, região e classe de ativo.
3. Quais opiniões mudaram e com que intensidade.
4. Onde há convergência, divergência ou ausência de cobertura.
5. Quais evidências externas sustentam ou desafiam a tese macro interna.

A plataforma é uma ferramenta de apoio à decisão. Não substitui o julgamento do Comitê, não determina automaticamente pesos de alocação e não executa operações.

## 2. Objetivos e resultados esperados

### 2.1 Objetivos do produto

- Automatizar a descoberta e captura de publicações de fontes selecionadas.
- Converter conteúdo não estruturado em opiniões e evidências estruturadas.
- Preservar a opinião original, sua atribuição e seu contexto.
- Padronizar dimensões para permitir comparação entre instituições.
- Construir histórico institucional e identificar mudanças de visão.
- Exibir sentimento, convicção, convergências e divergências.
- Produzir relatórios individuais, comparativos e consolidados.
- Criar uma base externa de inteligência para apoiar a construção e o acompanhamento da tese macro interna.

### 2.2 Indicadores de sucesso do produto

- Percentual de conteúdos identificados e ingeridos corretamente.
- Percentual de análises com evidências verificáveis.
- Taxa de duplicidade de conteúdo.
- Tempo entre publicação e disponibilidade para revisão.
- Taxa de aprovação e correção das extrações.
- Cobertura por instituição, tema, região e classe de ativo.
- Capacidade de identificar mudanças relevantes com evidências anterior e atual.
- Tempo necessário para preparar a leitura institucional para uma reunião do Comitê.

Não utilizar volume de resumos produzidos como métrica isolada de sucesso.

## 3. Princípios de produto e regras invioláveis

1. **Source-first:** a fonte original é a referência primária.
2. **Evidence-linked:** toda afirmação material deve apontar para trecho, página, seção ou timestamp quando disponível.
3. **Attribution:** opinião individual não pode ser atribuída ao comitê ou à instituição como consenso sem evidência explícita.
4. **No fabrication:** a IA não pode inventar opiniões, números, previsões, autores, datas ou recomendações.
5. **Missing is not neutral:** ausência de informação deve ser registrada como `not_mentioned`, nunca como neutralidade.
6. **Original plus normalized:** a linguagem original deve ser preservada junto à classificação normalizada.
7. **Human approval:** conteúdo não aprovado não alimenta relatórios oficiais nem a tese interna.
8. **Versioned history:** análises e relatórios aprovados não podem ser sobrescritos silenciosamente.
9. **Comparability:** comparar somente opiniões suficientemente equivalentes em tema, região, horizonte e contexto.
10. **Decision separation:** inteligência externa, análise da IA e decisão interna do Comitê devem permanecer em camadas distintas.

## 4. Usuários, papéis e permissões

### 4.1 Perfis

| Perfil | Permissões principais |
|---|---|
| Administrator | Gerenciar usuários, fontes, integrações, configurações e permissões; publicar relatórios aprovados |
| Reviewer | Revisar, corrigir, aprovar ou rejeitar análises e relatórios |
| Committee Member | Consultar dashboards, análises e relatórios publicados |

O cadastro, alteração, ativação e desativação de fontes é exclusivo do Administrator. Revisores podem ser membros do Comitê com permissão atribuída.

### 4.2 Governança de acesso

- Autenticação obrigatória antes de uso institucional.
- RBAC no backend, não apenas ocultação de elementos no frontend.
- Registro de ações relevantes em trilha de auditoria.
- Credenciais e API keys fora do código-fonte.
- Segregação entre ambientes de desenvolvimento, homologação e produção.
- O MVP não deve armazenar dados pessoais ou posições de clientes.

## 5. Escopo funcional e módulos

### 5.1 Navegação principal

1. Executive Dashboard
2. Institutions & Sources
3. Source Reports
4. Comparative Intelligence
5. Historical Intelligence
6. Consolidated Outlook
7. Review Center
8. Settings

O módulo Internal Macro Thesis é uma evolução planejada, descrita na seção 13.

### 5.2 Executive Dashboard

Objetivo: apresentar em poucos minutos uma leitura do estado atual da inteligência institucional.

Seções:

**A. Market Overview**
- Dados quantitativos observados e opiniões institucionais devem ser visualmente separados.
- Dimensões: Growth, Inflation, Monetary Policy e Liquidity.
- Regiões: United States, Europe, China e Emerging Markets.
- Indicadores podem incluir PIB, PMI, CPI, Core CPI, PCE, expectativas de inflação, taxas de política monetária, balanços de bancos centrais e condições financeiras.
- Cada indicador deve mostrar fonte, data de referência, atualização, frequência e eventual defasagem.

**B. Global Asset Allocation**
- Classes: Equities, Fixed Income, Commodities, Real Estate, Cash & Liquidity e Alternatives.
- Subclasses, quando sustentadas pela fonte:
  - Equities: Large Cap, Small Cap, Growth, Value, Quality.
  - Fixed Income: Government Bonds, Investment Grade, High Yield, Emerging Market Debt, Inflation-Linked.
  - Commodities: Energy, Industrial Metals, Precious Metals, Agriculture.
  - Real Estate: REITs, Listed Real Estate.
  - Cash & Liquidity: USD Cash, EUR Cash, Other Currencies.
  - Alternatives: Hedge Funds, Private Equity, Private Credit.
- Exibir direção, convicção, horizonte, instituição, data e evidência.
- Não inferir subclassificação a partir de uma opinião genérica sobre a classe.

**C. Institutional Conviction Map**
- Visão consolidada com possibilidade de drill-down por instituição.
- Conviction Heatmap, Institutional Comparison e Consensus & Divergence.
- Não utilizar média simples como substituto de consenso.
- Exibir cobertura e número de instituições que efetivamente comentaram o tema.

**D. Changes in View**
- Recent Changes, Conviction Upgrades/Downgrades, New Views, Reversed Views e Historical Timeline.
- Exibir estado anterior e atual, datas e evidências de ambas as publicações.
- Ausência de menção não significa manutenção de posição.

**E. Risks & Opportunities**
- Macro Risks, Market Risks, Investment Opportunities e Emerging Themes.
- Probabilidade e impacto somente quando explicitamente sustentados.
- Exibir atribuição, horizonte, evidência e evolução.

**F. Latest Intelligence**
- Instituição, fonte, tipo de conteúdo, data de publicação e captura, status, URL original e necessidade de revisão.
- Status do pipeline: Captured → Processing → Pending Review → Approved → Published.
- Conteúdo não aprovado não alimenta relatórios oficiais.

### 5.3 Institutions & Sources

Cadastro exclusivo de Administrator, incluindo:
- nome da instituição;
- categoria e país;
- website;
- canais e URLs monitoradas;
- tipo de conteúdo;
- escopo/filtros de monitoramento;
- frequência;
- status;
- última sincronização;
- observações sobre acesso, direitos e limitações.

O modelo deve ser multifuente desde o início. O MVP operacional começa com o GAAC da XP. A identificação de conteúdos GAAC não deve depender exclusivamente da palavra “GAAC” no título: considerar título, descrição, termos como “Global Asset Allocation Committee” e “Comitê de Alocação Global”, contexto e participantes identificáveis.

### 5.4 Source Reports

Um relatório por conteúdo relevante:
- identificação e metadados;
- resumo executivo;
- cenário macro;
- opiniões por região e classe;
- riscos e oportunidades;
- cenários e premissas;
- indicadores a monitorar;
- mudanças em relação à publicação anterior;
- evidências e limitações;
- metadados da execução de IA.

A linguagem original e a classificação normalizada devem coexistir.

### 5.5 Comparative Intelligence

- Comparação de opiniões entre instituições.
- Comparação histórica dentro de cada instituição.
- Filtros por tema, região, classe, subclasse, direção, convicção, horizonte e período.
- Convergências, divergências e cobertura insuficiente.
- Toda comparação deve exibir instituições, datas, horizontes e critérios de equivalência.
- Não converter falta de cobertura em divergência.

### 5.6 Historical Intelligence

- Linha do tempo por instituição e tema.
- Histórico de direção, convicção, horizonte, premissas e justificativas.
- Snapshots preservados por publicação.
- Registro de ViewChange com evidências anterior e atual.
- Consulta por período, com visão padrão de mês atual, mês anterior e janela de 12 meses.

### 5.7 Consolidated Outlook

Relatório executivo mensal, gerado automaticamente após o fechamento do período e disponibilizado como rascunho para revisão.

Estrutura:
1. Executive Summary
2. Global Macro Outlook
3. Global Asset Allocation
4. Regional Outlook
5. Institutional Consensus & Divergence
6. Changes in Conviction & Sentiment
7. Key Risks & Opportunities
8. Indicators to Monitor
9. Sources & Evidence

Regras:
- Considerar somente análises aprovadas até a data de corte.
- Exibir data de corte, cobertura e fontes processadas.
- Preservar atribuição de cada opinião.
- Separar síntese analítica do sistema de opinião institucional.
- Gerar PDF e manter dashboard interativo.
- Idiomas: português e inglês.
- PowerPoint e distribuição automatizada por e-mail ficam para fase posterior.
- Cada versão publicada deve ser preservada; correções geram nova versão com responsável, data e justificativa.

### 5.8 Review Center

Fila de revisão com:
- conteúdo e análise original;
- evidências clicáveis;
- comparação entre texto da fonte e extração;
- edição de atribuição e classificação;
- aprovação, rejeição ou retorno para correção;
- comentário obrigatório quando houver correção/rejeição;
- histórico de revisões.

Fluxo: Captured → Processing → Pending Review → Approved → Published. Rejeitado/retornado para correção permanece fora das saídas oficiais.

## 6. Taxonomia e modelo de sentimento

### 6.1 Tipo epistemológico da informação

- `FACT_OR_OBSERVATION`
- `MARKET_EXPECTATION`
- `INDIVIDUAL_OPINION`
- `COMMITTEE_CONSENSUS`
- `FORMAL_DECISION`
- `RECOMMENDATION`
- `SYSTEM_INFERENCE`

### 6.2 Direção normalizada

- `very_negative`
- `negative`
- `neutral`
- `positive`
- `very_positive`

A direção representa a opinião sobre o objeto identificado, não o sentimento geral da instituição. Uma casa pode ser positiva sobre ouro e negativa sobre ações americanas na mesma publicação.

### 6.3 Convicção e horizonte

Convicção:
- `low`
- `moderate`
- `high`

Horizonte:
- `short_term`
- `medium_term`
- `long_term`

### 6.4 Proveniência da classificação

Cada campo normalizado deverá registrar:
- valor original;
- valor normalizado;
- status: `explicit`, `normalized`, `inferred` ou `not_available`;
- justificativa/método;
- confiança técnica da extração.

A confiança da IA é independente da convicção institucional. Não inferir convicção apenas pela força retórica. Se a evidência for insuficiente, manter nulo/não informado.

### 6.5 Sentiment Monitor e índice agregado

O produto deverá permitir um indicador direcional normalizado por tema, região e classe, conceitualmente em escala de -1 a +1, desde que acompanhado de:
- distribuição das opiniões;
- quantidade de instituições com cobertura;
- convicção declarada;
- horizonte;
- datas;
- critérios de ponderação;
- ressalvas de comparabilidade.

O indicador agregado é uma síntese descritiva, não uma previsão de retorno, recomendação de investimento ou decisão de alocação. Não utilizar média simples ou votação sem contexto. A primeira versão pode priorizar distribuição categórica e cobertura, deixando qualquer score agregado para validação posterior.

## 7. Pipeline de ingestão e processamento

1. **Source Discovery:** consultar fontes em frequência configurada.
2. **Deduplication:** identificar conteúdo por identificador externo, URL canônica e hash.
3. **Ingestion:** capturar metadados e material original disponível.
4. **Transcription / Extraction:** obter legendas/transcrição, extrair PDF/HTML e preservar timestamps/páginas quando disponíveis.
5. **Content Understanding:** identificar tipo, idioma, instituição, tema e contexto.
6. **Macro Extraction:** extrair crescimento, inflação, política monetária e liquidez.
7. **Asset Allocation Extraction:** extrair views por classe, subclasse, região e instrumento.
8. **Risk & Opportunity Extraction:** extrair riscos, oportunidades, cenários e gatilhos.
9. **Sentiment & Conviction Classification:** preservar declaração original e gerar classificação estruturada.
10. **Historical Comparison:** comparar com publicações anteriores relevantes.
11. **Validation:** validar schema, evidências, atribuição e campos obrigatórios.
12. **Human Review:** encaminhar para revisão.
13. **Publication:** atualizar dashboards e relatórios somente após aprovação.

Falhas de legenda, transcrição, OCR ou captura devem ser registradas com motivo. Não simular texto ausente. O pipeline deve ser idempotente, permitir retries e registrar erros.

## 8. Modelo de dados conceitual

Entidades principais:

| Entidade | Responsabilidade |
|---|---|
| Institution | Instituição publicadora |
| Source | Canal, comitê, site ou fluxo monitorado |
| ContentItem | Vídeo, reunião, relatório ou publicação |
| OriginalAsset | Arquivo original e metadados de armazenamento |
| Transcript / ExtractedDocument | Texto extraído e suas versões |
| ContentSegment | Trecho, falante, timestamp, página ou seção |
| AnalysisRun | Execução versionada do motor de IA |
| InvestmentView | Opinião estruturada atribuída à fonte |
| Evidence | Trecho que sustenta uma view ou conclusão |
| Scenario | Cenário, premissas, gatilhos e horizonte |
| Risk / Opportunity | Risco ou oportunidade identificada |
| IndicatorObservation | Observação quantitativa com fonte e data |
| ViewSnapshot | Estado da view em determinada publicação |
| ViewChange | Mudança entre snapshots |
| CrossInstitutionalComparison | Comparação entre views equivalentes |
| Review | Revisão humana e decisão |
| Report / ReportVersion | Relatório e suas versões |
| User / Role / AuditEvent | Acesso, permissões e trilha de auditoria |

Relações e constraints:
- Institution 1:N Source.
- Source 1:N ContentItem.
- ContentItem 1:N OriginalAsset, Transcript e AnalysisRun.
- AnalysisRun 1:N InvestmentView, Scenario, Risk e Indicator.
- InvestmentView 1:N Evidence e ViewSnapshot.
- ViewChange referencia snapshot anterior e atual.
- ReportVersion referencia exatamente as análises aprovadas utilizadas.
- Review referencia uma versão específica de análise.
- Hashes e identificadores externos devem apoiar deduplicação.
- Conteúdo original e análises anteriores nunca devem ser apagados por uma nova execução.

O schema físico, constraints, índices e particionamento serão detalhados na implementação, mantendo migrações versionadas.

## 9. Dados quantitativos

Fontes abertas prioritárias:
- FRED;
- IMF;
- World Bank;
- Eurostat;
- OECD;
- CBOE, sujeito à validação de disponibilidade e licença.

Cada observação quantitativa deverá registrar:
- série/indicador;
- região;
- valor e unidade;
- período de referência;
- data de publicação/atualização;
- frequência;
- fonte e URL;
- metodologia;
- defasagem e notas de licença.

Dados públicos não devem ser tratados automaticamente como dados em tempo real. Cotações em tempo real ficam fora do MVP.

## 10. Arquitetura técnica

### 10.1 Arquitetura lógica

Monólito modular com processamento assíncrono independente.

Componentes:
- Frontend: Next.js + TypeScript.
- Backend: Python + FastAPI.
- Banco: PostgreSQL.
- Filas e workers: Celery + Redis.
- Arquivos: Object Storage compatível com S3.
- IA: camada independente de provedores e modelos.
- Infraestrutura de referência: AWS.
- Repositório e versionamento: GitHub.

### 10.2 Módulos de backend

- Sources
- Ingestion
- Transcription / Extraction
- AI Analysis
- Intelligence / Views
- Historical Comparison
- Reporting
- Review & Governance
- Users & Permissions
- Indicators
- Audit & Observability

### 10.3 Princípios técnicos

- Separar arquivos originais do banco relacional.
- APIs versionadas e contratos validados por schema.
- Workers assíncronos para tarefas demoradas.
- Retentativas com backoff e fila de falhas.
- Logs estruturados, métricas e alertas.
- Segredos em secret manager/variáveis seguras.
- Migrações de banco versionadas.
- Testes automatizados de domínio, API e pipeline.
- Ambiente local reproduzível e ambientes separados para homologação/produção.

## 11. Segurança, governança e auditoria

- RBAC aplicado no servidor.
- Autenticação e gestão segura de sessão.
- Proteção de credenciais e tokens.
- Registro de login, alterações de fonte, revisões, aprovações, publicações e exportações relevantes.
- Versionamento de prompts, modelos e parâmetros de IA.
- Registro de quem aprovou cada análise e relatório.
- Controle de acesso aos documentos e links originais conforme direitos de acesso.
- Revisão dos termos de uso e permissões de captura de cada fonte antes da ativação.

## 12. Relatórios e experiência

- Interface executiva em tema escuro, com hierarquia visual clara.
- Cores semânticas consistentes: verde para positivo, vermelho para negativo, cinza para neutro e azul/ciano para informação.
- Dashboard interativo como principal experiência de consulta.
- PDF como formato de relatório mensal no MVP.
- Português e inglês.
- Filtros globais por data, instituição, região, classe, tema, horizonte e status.
- Drill-down de qualquer síntese para a view, evidência e fonte original.
- Mostrar cobertura e data de atualização em cada seção relevante.

## 13. Evolução planejada — Internal Macro Thesis

Após estabilizar a inteligência externa, adicionar módulo próprio para registrar a tese macro interna do Comitê.

A tese interna deverá ser independente das opiniões externas e conter:
- versão atual da tese;
- views próprias por tema, região e classe;
- cenário base e alternativos;
- premissas e argumentos favoráveis/contrários;
- riscos e gatilhos de revisão;
- horizonte e convicção interna;
- responsável e data de revisão;
- evidências externas relacionadas;
- histórico de alterações e decisões aprovadas.

A IA poderá apontar divergências entre a tese interna e as fontes externas, sugerir perguntas e identificar mudanças relevantes. Não poderá modificar ou aprovar a tese interna automaticamente.

## 14. Roadmap de implementação

### Fase 1 — Foundation & GAAC Ingestion
- Estrutura da aplicação e ambientes.
- Source Registry para GAAC.
- Descoberta, deduplicação e captura de metadados.
- Armazenamento de originais.
- Transcrição/extração e registro de falhas.
- Primeira análise estruturada.
- API e interface inicial de consulta.

**Critério de aceite:** conteúdo GAAC é descoberto, armazenado e processado sem duplicidade, com falhas explicitadas.

### Fase 2 — AI Intelligence & Review
- Schema estruturado e taxonomia.
- Extração macro, asset allocation, riscos e oportunidades.
- Evidências e atribuição.
- Classificação de sentimento, convicção e horizonte.
- Review Center e trilha de auditoria.

**Critério de aceite:** analista consegue revisar e aprovar uma análise com evidências verificáveis; somente aprovados ficam disponíveis como inteligência oficial.

### Fase 3 — Historical Intelligence
- ViewSnapshot e ViewChange.
- Comparação com publicações anteriores.
- Timeline e filtros.
- Histórico individual por instituição.

**Critério de aceite:** mudanças de visão são exibidas com evidências anterior e atual, sem interpretar ausência como manutenção.

### Fase 4 — Executive Dashboard & Reports
- Executive Dashboard.
- House Views e Institutional Sentiment Monitor.
- Consensus & Divergence.
- Source Reports e Comparative Intelligence.
- Consolidated Outlook mensal e PDF.

**Critério de aceite:** Comitê consulta uma leitura executiva com cobertura, atribuição e drill-down para evidências.

### Fase 5 — Multi-source Expansion & Automation
- Adição gradual de aproximadamente três ou quatro fontes prioritárias no conjunto inicial.
- Conectores adicionais.
- Indicadores quantitativos abertos.
- Alertas de mudanças materiais.
- Melhorias de observabilidade e escala.

**Critério de aceite:** nova instituição pode ser integrada sem redesenhar o domínio central.

### Fase 6 — Internal Macro Thesis
- Registro e versionamento da tese interna.
- Comparação entre tese interna e inteligência externa.
- Registro de decisões do Comitê e pontos de revisão.

**Critério de aceite:** Comitê acompanha a evolução da tese própria e suas evidências, mantendo autoria e aprovação humanas.

## 15. Critérios gerais de aceite do MVP

O MVP será considerado funcional quando:
1. GAAC estiver cadastrado e monitorado.
2. Novos conteúdos forem identificados e deduplicados.
3. Originais e metadados forem preservados.
4. Transcrições/extrações e falhas forem registradas.
5. IA gerar views estruturadas em schema validável.
6. Views materiais tiverem evidências e atribuição.
7. Direção, convicção e horizonte preservarem original e normalizado.
8. Revisão humana e aprovação forem obrigatórias.
9. Histórico e mudanças forem consultáveis.
10. Source Reports e consolidação mensal forem gerados a partir de análises aprovadas.
11. A interface mostrar cobertura, datas e origem.
12. Usuários e permissões forem aplicados no backend.
13. Logs, erros e versões de IA forem auditáveis.

## 16. Fora de escopo do MVP

- Recomendação automática de pesos de asset allocation.
- Execução, roteamento ou rebalanceamento de ordens.
- Otimização de carteiras individuais.
- Integração com dados de clientes ou contas de investimento.
- Cobertura irrestrita de notícias e da internet.
- Cotações em tempo real sem licença adequada.
- Publicação automática sem revisão humana.
- Tese interna alterada ou aprovada por IA.
- Score de sentimento usado isoladamente como sinal de investimento.

## 17. Premissas e decisões ainda sujeitas à validação técnica

- Confirmar URLs, canais e disponibilidade efetiva de conteúdo do GAAC.
- Validar termos de uso, direitos de captura e armazenamento por fonte.
- Confirmar provedores de transcrição e OCR e respectivos custos.
- Validar modelos de IA com amostra representativa e avaliação humana.
- Definir política de retenção, backup e recuperação.
- Definir limites operacionais e orçamento de infraestrutura.
- Validar a metodologia do índice agregado de sentimento antes de habilitá-lo em produção.
- Selecionar e priorizar as instituições adicionais após validar o primeiro fluxo.

---

**Nota de implementação:** esta especificação consolida decisões de produto e recomendações técnicas. Ela orienta a implementação, mas não significa que as funcionalidades estejam construídas, testadas ou implantadas. Cada fase deverá gerar entregáveis verificáveis e cumprir seus critérios de aceite antes da expansão.
