# Roadmap — Market Outlook Intelligence

## Princípios de priorização

- Validar o fluxo ponta a ponta antes de ampliar o número de fontes.
- Começar com poucas fontes de alto valor (aproximadamente três ou quatro).
- Priorizar confiabilidade, evidência e revisão humana antes de análises comparativas sofisticadas.
- Não automatizar decisões de investimento no escopo deste produto.

## Phase 0 — Product & Source Definition
- Confirmar URL/canal oficial do GAAC e critérios de identificação de conteúdo.
- Definir usuários, papéis e fluxo de aprovação.
- Confirmar infraestrutura, hospedagem, banco e política de retenção.
- Validar termos de uso e permissões de coleta/transcrição.
- Definir formato final do relatório mensal.

**Deliverable:** especificação funcional e operacional aprovada.

## Phase 1 — GAAC MVP
- Source Registry para GAAC.
- Descoberta de novos vídeos/publicações.
- Deduplicação e captura de metadados.
- Captura de legendas/transcrições quando disponíveis.
- Registro explícito de falhas de transcrição.
- Análise estruturada por IA com prompt versionado.
- Evidências e timestamps.
- Persistência de conteúdo e análises.
- Tela/API de consulta e revisão.
- Exportação de relatório individual.

**Acceptance:** um conteúdo GAAC pode ser descoberto, processado, revisado e consultado de ponta a ponta.

## Phase 2 — Historical Intelligence
- Comparação com reunião/publicação anterior.
- Registro de mudanças de cenário e posicionamento.
- Pesquisa por tema, classe, direção e horizonte.
- Histórico de versões e trilha de auditoria.

**Acceptance:** analista consegue identificar o que mudou na visão da fonte ao longo do tempo, com evidências.

## Phase 3 — Monthly Committee Pack
- Consolidação mensal das análises aprovadas.
- Sumário macro e por classe de ativo.
- Cenários, riscos e indicadores.
- Principais mudanças e pontos para discussão.
- Data de corte e lista das fontes processadas.

**Acceptance:** geração de um pacote mensal reproduzível para o Comitê Internacional.

## Phase 4 — Additional Sources
- Selecionar e cadastrar até três ou quatro fontes prioritárias no conjunto inicial.
- Adicionar conectores e formatos adicionais.
- Avaliar fontes citadas: High Convictions, Mensaia e BlackRock, após confirmação de links e prioridade.
- Adicionar os demais canais de YouTube ainda a serem identificados.
- Comparar visões entre instituições.

**Acceptance:** novas fontes podem ser adicionadas via configuração/conector, sem refazer o pipeline central.

## Phase 5 — Advanced Cross-Source Intelligence
- Matriz de consenso e divergências.
- Evolução histórica de convicção.
- Identificação de temas emergentes.
- Alertas para mudanças materiais.
- Relatórios temáticos sob demanda.

**Acceptance:** o comitê consegue avaliar convergências, divergências e mudanças de posicionamento com contexto e evidência.

## Future Integration — Investment Intelligence Engine
Em etapa separada, decisões formalmente aprovadas pelo Comitê Internacional poderão ser exportadas como direcionamento macro e de asset allocation para um Investment Intelligence Engine.

Essa integração deverá:
- consumir somente decisões aprovadas e versionadas;
- preservar autoria, data, horizonte e evidências;
- distinguir visão do comitê de dados de mercado;
- não transformar automaticamente inteligência externa em ordem de investimento.



## Atualização de escopo — padronização, histórico e apresentação

As fases de Historical Intelligence, Monthly Committee Pack, Additional Sources e Advanced Cross-Source Intelligence deverão incorporar as seguintes capacidades:

- Preservar a terminologia original de cada instituição e manter classificação normalizada paralela para direção (cinco níveis), convicção (três níveis) e horizonte (curto, médio e longo).
- Registrar método e justificativa de normalização, mantendo valores não informados quando não houver evidência suficiente.
- Construir histórico individual por instituição e comparação cross-institutional.
- Registrar eventos de mudança com evidências da versão anterior e da atual.
- Produzir três níveis de entregáveis: Source Reports, Comparative Intelligence e Consolidated Market Outlook.
- Desenvolver o relatório consolidado com apresentação visual amigável, dashboards, matrizes comparativas, gráficos e linha do tempo, preservando atribuição e rastreabilidade.

O GAAC permanece como fonte inicial do MVP e relatório-base. A arquitetura e o modelo de relatórios devem ser multifuente desde o desenho, mas a inclusão operacional de novas instituições seguirá o roadmap e dependerá de seleção e validação próprias.
