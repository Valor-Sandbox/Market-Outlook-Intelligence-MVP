# Modelo de Dados Conceitual

Este documento define entidades de domínio para o MVP. Os nomes são conceituais e não representam ainda um schema físico definitivo.

## 1. Entidades

### Institution
Representa a instituição responsável pela publicação ou reunião.

Campos sugeridos:
- `id`
- `name`
- `website_url`
- `country`
- `status`
- `created_at`

### Source
Representa um canal, página, comitê ou fluxo de publicação monitorado.

- `id`
- `institution_id`
- `name`
- `source_type`
- `source_url`
- `external_source_id`
- `monitoring_frequency`
- `priority`
- `is_active`
- `last_checked_at`

Tipos iniciais: `committee_transcript`, `institutional_outlook`, `high_conviction_views`, `asset_class_positioning`, `research_report`, `market_commentary`.

### ContentItem
Representa um vídeo, reunião, relatório ou publicação descoberta.

- `id`
- `source_id`
- `external_id`
- `canonical_url`
- `title`
- `published_at`
- `event_date`
- `authors_or_participants`
- `content_format`
- `duration_seconds`
- `ingestion_status`
- `content_hash`
- `created_at`

A combinação de fonte e identificador externo deve evitar duplicidade.

### OriginalAsset
Referência ao conteúdo original capturado ou armazenado.

- `id`
- `content_item_id`
- `asset_type`
- `storage_uri`
- `mime_type`
- `language`
- `content_hash`
- `captured_at`
- `rights_or_access_notes`

### Transcript / ExtractedDocument
Texto extraído do conteúdo original.

- `id`
- `content_item_id`
- `version`
- `text` ou `storage_uri`
- `extraction_method`
- `language`
- `status`
- `quality_notes`
- `created_at`

Segmentos podem armazenar `segment_id`, `start_timestamp`, `end_timestamp`, `page_number`, `section` e texto.

### AnalysisRun
Cada execução do motor de IA.

- `id`
- `content_item_id`
- `transcript_id`
- `model_provider`
- `model_name`
- `prompt_version`
- `parameters_json`
- `status`
- `raw_output`
- `structured_output`
- `started_at`
- `completed_at`
- `error_message`

### InvestmentView
Uma visão individual extraída da fonte.

- `id`
- `analysis_run_id`
- `topic`
- `asset_class`
- `geography`
- `instrument_or_market`
- `direction`
- `view_text`
- `information_type`
- `horizon`
- `conviction`
- `attribution`
- `is_explicit`
- `inference_notes`

### Evidence
Evidência que sustenta uma visão ou conclusão.

- `id`
- `investment_view_id`
- `quote_or_excerpt`
- `timestamp_start`
- `timestamp_end`
- `page_number`
- `section_reference`
- `source_url`

### Scenario
Cenário macroeconômico ou de mercado.

- `id`
- `analysis_run_id`
- `scenario_type` (base, upside, downside, tail)
- `description`
- `assumptions_json`
- `triggers_json`
- `probability` (somente se explicitamente fornecida)
- `horizon`

### Risk / Indicator
Riscos e indicadores a monitorar, sempre com evidência e contexto.

### Review
Revisão humana de uma execução ou versão de análise.

- `id`
- `analysis_run_id`
- `reviewer`
- `status`
- `comments`
- `reviewed_at`

### MonthlyOutlook
Consolidação mensal aprovada.

- `id`
- `period`
- `cutoff_at`
- `version`
- `content`
- `status`
- `approved_by`
- `approved_at`

## 2. Relações principais

- Uma Institution possui muitas Sources.
- Uma Source possui muitos ContentItems.
- Um ContentItem pode possuir vários OriginalAssets e versões de Transcript.
- Um ContentItem pode possuir várias AnalysisRuns.
- Uma AnalysisRun gera várias InvestmentViews, Scenarios, Risks e Indicators.
- Uma InvestmentView pode possuir várias Evidence records.
- Uma AnalysisRun pode possuir várias Reviews ao longo do fluxo.
- Um MonthlyOutlook consolida análises aprovadas de diversas fontes.

## 3. Regras de integridade

- Não apagar conteúdo original ao gerar nova transcrição.
- Não sobrescrever AnalysisRun; criar nova execução.
- Evidências devem apontar para a versão do conteúdo analisada.
- Aprovação deve referenciar uma versão específica.
- Campos não informados devem permanecer nulos/ausentes, e não ser preenchidos como neutralidade.
- Probabilidades e níveis de convicção não podem ser inventados.
- Manter hashes para detectar alteração de conteúdo e duplicidade.

## 4. Observação

O modelo físico, índices, constraints e estratégia de armazenamento serão definidos durante a implementação. O desenho deve evitar acoplamento a um único provedor de vídeo, IA ou armazenamento.



## 5. Extensões para padronização e histórico comparativo

### Campos adicionais sugeridos para InvestmentView

Preservar os campos originais e adicionar campos normalizados independentes:
- original_direction — expressão literal ou classificação usada pela fonte;
- normalized_direction — very_negative, negative, neutral, positive, very_positive;
- original_conviction — linguagem original, se houver;
- normalized_conviction — low, moderate, high ou nulo;
- original_horizon — horizonte conforme declarado;
- normalized_horizon — short_term, medium_term, long_term ou nulo;
- normalization_status — explicit, normalized, inferred, not_available;
- normalization_method e normalization_notes;
- extraction_confidence — confiança técnica da extração, separada da convicção da fonte.

Os campos atuais direction, horizon e conviction deverão ser clarificados durante a implementação para evitar mistura entre valores originais e normalizados.

### ViewSnapshot / ViewChange

Recomenda-se manter snapshots versionados de cada view por publicação/análise e uma entidade ViewChange para registrar diferenças entre snapshots:
- view/tema comparado e instituição;
- snapshot anterior e snapshot atual;
- dimensão alterada (direção, convicção, horizonte, premissas ou justificativa);
- valor anterior e atual;
- data das duas fontes;
- evidências vinculadas a ambas as versões;
- status da comparação e observações de comparabilidade.

Uma ausência de menção deve ser representada como not_mentioned/sem observação, nunca como neutralidade ou manutenção automática da view.

### CrossInstitutionalComparison

Entidade conceitual para uma comparação entre views de instituições diferentes, contendo tema normalizado, views incluídas, datas, horizontes, critérios de equivalência, convergências/divergências e ressalvas. A comparação não deve fundir nem substituir as views originais.

### Regras adicionais
- Manter texto e terminologia originais junto aos valores normalizados.
- Não normalizar quando a evidência for insuficiente; usar nulo/não informado.
- Registrar se a classificação é explícita, normalizada ou inferida.
- Não confundir confiança do modelo na extração com convicção atribuída pela instituição.
- Comparar somente views com tema, região, horizonte e contexto suficientemente equivalentes.
