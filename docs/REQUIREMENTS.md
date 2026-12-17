# Requisitos — Market Outlook Intelligence

## 1. Requisitos funcionais

### FR-01 — Cadastro de fontes
O sistema deve permitir cadastrar, editar, ativar e desativar fontes, incluindo instituição, nome da fonte, categoria, URL/canal, identificador externo, periodicidade de monitoramento e observações.

### FR-02 — Tipos de fonte
O modelo deve suportar pelo menos:
- `committee_transcript`
- `institutional_outlook`
- `high_conviction_views`
- `asset_class_positioning`
- `research_report`
- `market_commentary`

O MVP prioriza conteúdo do GAAC, sem impedir a evolução para os demais tipos.

### FR-03 — Descoberta de conteúdo
O sistema deve consultar as fontes conforme agenda configurável e identificar novos itens por identificador externo e/ou URL canônica, evitando duplicidade.

### FR-04 — Ingestão
Para cada item descoberto, armazenar metadados disponíveis: título, instituição, fonte, data de publicação, URL, autores/participantes quando identificados, duração/formato e status de processamento.

### FR-05 — Transcrição e extração de texto
Para vídeos, tentar obter legendas/transcrição disponíveis. Para documentos, extrair texto e estrutura. Se o conteúdo não estiver disponível, registrar status e motivo; não simular transcrição.

### FR-06 — Análise por IA
A análise deve gerar uma estrutura padronizada com cenário, variáveis macro, classes de ativos, posicionamento, riscos, horizontes, convicção, indicadores e evidências.

### FR-07 — Evidências
Cada visão material deve estar associada a trecho textual e, quando possível, timestamp, página ou seção da fonte original.

### FR-08 — Classificação epistemológica
Cada informação deve ser classificada como fato/dado, expectativa de mercado, opinião individual, consenso do comitê, decisão formal, recomendação ou inferência analítica do sistema.

### FR-09 — Comparação temporal
O sistema deve comparar a análise atual com a publicação ou reunião anterior da mesma fonte, identificando mudanças e preservando o contexto.

### FR-10 — Comparação entre fontes
O sistema deve permitir comparar visões sobre o mesmo tema entre diferentes instituições, respeitando data e horizonte.

### FR-11 — Revisão humana
Usuários autorizados devem poder revisar, corrigir, aprovar ou rejeitar análises. A versão original gerada por IA deve permanecer preservada.

### FR-12 — Relatórios
O sistema deve gerar:
- resumo por conteúdo;
- relatório por fonte;
- comparação histórica;
- comparação entre instituições;
- consolidação mensal.

### FR-13 — Pesquisa e filtros
Deve ser possível pesquisar por instituição, fonte, data, tema, classe de ativo, direção, horizonte, convicção e status de aprovação.

### FR-14 — Histórico e versionamento
Toda nova ingestão, transcrição ou análise deve ser versionada. Uma análise aprovada não pode ser sobrescrita silenciosamente.

## 2. Requisitos não funcionais

- **Rastreabilidade:** origem e evidência acessíveis para toda conclusão material.
- **Auditabilidade:** registro de data, versão do modelo, prompt, execução e revisor.
- **Confiabilidade:** idempotência na descoberta e ingestão; controle de falhas e retries.
- **Segurança:** segredos fora do código; acesso autenticado e baseado em papéis antes de produção.
- **Privacidade:** armazenar apenas dados necessários; não inserir dados de clientes no MVP de inteligência de fontes.
- **Manutenibilidade:** conectores desacoplados por tipo de fonte.
- **Escalabilidade:** suportar aumento de instituições e documentos sem redesenho do domínio.
- **Observabilidade:** logs estruturados, métricas, status e alertas de falha.
- **Portabilidade:** separar lógica de negócio de fornecedor específico de IA, transcrição ou banco.
- **Reprodutibilidade:** guardar versões de prompt, modelo e parâmetros utilizados em cada análise.

## 3. Regras de negócio

1. A fonte original é a referência primária; a IA não pode substituir o conteúdo original.
2. Informação ausente deve ser representada como ausente/desconhecida, nunca como neutra.
3. Uma visão só pode ser atribuída ao comitê quando a fonte sustentar que é consenso ou decisão colegiada.
4. Opinião de participante deve permanecer atribuída ao participante, se identificável.
5. Uma recomendação não deve ser confundida com uma decisão formal.
6. Comparações devem explicitar datas e horizontes.
7. O nível de convicção só deve ser extraído quando explícito ou claramente classificável, com método e indicação de inferência.
8. O sistema deve registrar limitações de áudio, legenda, OCR ou qualidade do documento.
9. Nenhum output gerado automaticamente constitui, por si só, direcionamento oficial da Asset.
10. A consolidação mensal deve indicar data de corte e fontes efetivamente processadas.

## 4. Critérios de aceite do MVP

- GAAC cadastrado como fonte ativa.
- Novos conteúdos identificados sem duplicação.
- Metadados e conteúdo original preservados.
- Transcrição capturada quando disponível e falhas explicitadas.
- Análise estruturada gerada com evidências.
- Classificação de fatos, opiniões, consenso e decisões.
- Revisão humana registrada.
- Histórico consultável e comparação com item anterior.
- Relatório de fonte exportável.
- Logs e status de processamento disponíveis.

## 5. Fora de escopo do MVP

- Recomendação automática de pesos de asset allocation.
- Otimização ou rebalanceamento de carteiras individuais.
- Execução de ordens ou integração transacional com corretoras.
- Inclusão de posições ou dados pessoais de clientes.
- Cobertura irrestrita de notícias ou da internet.
- Classificação automática como consenso sem evidência textual suficiente.



## 5. Requisitos adicionais — padronização e inteligência histórica

### FR-15 — Classificação normalizada de views
Cada view deverá preservar a expressão/classificação original da fonte e oferecer, em campos separados, uma classificação normalizada:
- Direção: very_negative, negative, neutral, positive, very_positive.
- Convicção: low, moderate, high.
- Horizonte: short_term, medium_term, long_term.

A normalização deverá registrar método, justificativa e status (explícita, normalizada ou inferida). Valores não sustentados pela fonte devem permanecer como não informados. A confiança da extração não deve ser confundida com convicção da instituição.

### FR-16 — Histórico institucional
O sistema deverá permitir consultar a evolução das views de uma mesma instituição ao longo do tempo, por tema, classe de ativo, região, direção, convicção e horizonte, com evidências e datas.

### FR-17 — Comparação cross-institutional
O sistema deverá comparar views equivalentes de instituições distintas, exibindo atribuição, data, horizonte, terminologia original, classificação normalizada e ressalvas de comparabilidade.

### FR-18 — Registro de eventos de mudança
O sistema deverá registrar mudanças detectadas entre versões de uma view, incluindo dimensão alterada (direção, convicção, horizonte, premissa ou justificativa), estado anterior, estado atual, data e evidências de ambas as versões. Ausência de menção não deverá ser interpretada como manutenção ou mudança de posição.

### FR-19 — Relatórios em três níveis
A plataforma deverá suportar Source Reports, Comparative Intelligence e Consolidated Market Outlook. O consolidado deverá ser visualmente amigável, identificar a instituição responsável por cada opinião e permitir rastrear as conclusões até as análises e evidências originais. A síntese da IA não poderá ser apresentada como recomendação própria ou consenso sem suporte.
