# Arquitetura — Market Outlook Intelligence

## 1. Princípios arquiteturais

- Arquitetura modular e orientada a conectores.
- Separação entre descoberta, ingestão, extração, análise, revisão e publicação.
- Fonte original preservada como registro de referência.
- Persistência de conteúdo bruto e resultados derivados.
- Componentes de IA substituíveis por adaptadores.
- Processamentos idempotentes, versionados e observáveis.

## 2. Componentes lógicos

### Source Registry
Cadastro de instituições, fontes, canais, URLs, tipos de conteúdo, parâmetros e status.

### Source Connectors
Adaptadores específicos para cada origem:
- YouTube Data API para descoberta de vídeos e metadados;
- adaptador de transcrição/legendas para vídeos;
- conectores HTTP ou integrações específicas para relatórios e páginas institucionais;
- futuro suporte a PDFs e outros documentos.

Cada conector deve implementar contrato comum para descoberta e ingestão, sem espalhar regras específicas da fonte pelo restante do sistema.

### Discovery Scheduler
Executa verificações periódicas, com frequência configurável por fonte. Deve evitar chamadas desnecessárias, respeitar limites das APIs e registrar a última verificação.

### Ingestion Service
Normaliza metadados, verifica duplicidade, armazena referências e conteúdo bruto quando permitido.

### Transcription / Document Extraction Service
Obtém legendas/transcrições disponíveis ou extrai texto de documentos. Quando necessário, poderá usar speech-to-text ou OCR. Deve preservar timestamps, páginas ou seções sempre que disponíveis.

### AI Analysis Service
Aplica prompts versionados e gera saídas estruturadas. Deve registrar modelo, versão do prompt, parâmetros, data e resultado bruto.

### Validation Workflow
Permite revisão humana, comentários, correções e aprovação. A aprovação deve apontar para uma versão específica da análise.

### Historical Intelligence Service
Compara a visão atual com versões anteriores da mesma fonte e tema.

### Cross-Source Comparison Service
Compara visões de instituições diferentes, normalizando temas, horizonte e direção sem apagar diferenças conceituais.

### Reporting Service
Produz fichas individuais, relatórios por fonte, comparativos e consolidação mensal.

## 3. Fluxo de dados

```text
Source Registry
      |
      v
Discovery Scheduler
      |
      v
Source Connectors
      |
      v
Ingestion & Deduplication
      |
      v
Original Content Store
      |
      v
Transcript / Document Extraction
      |
      v
AI Analysis (versioned prompts)
      |
      v
Structured Intelligence Database
      |
      +------> Human Review & Approval
      |
      +------> Historical Comparison
      |
      +------> Cross-Source Comparison
                      |
                      v
              Monthly Outlook Report
```

## 4. Stack tecnológica inicial

A stack inicialmente proposta:
- Python para lógica de aplicação e integrações.
- FastAPI para API backend.
- PostgreSQL como banco de dados de aplicação.
- Streamlit como interface inicial de operação e revisão.
- Claude API como provedor inicial de análise por IA, encapsulado por adaptador.
- YouTube Data API para descoberta de vídeos.
- Biblioteca/API de transcrição conforme disponibilidade e termos aplicáveis.
- Markdown e PDF para relatórios.

A stack é uma proposta inicial e pode ser ajustada após validação de infraestrutura, custos, segurança e disponibilidade de APIs.

## 5. Serviços e módulos sugeridos

- `source_registry`
- `discovery_service`
- `youtube_connector`
- `institutional_web_connector`
- `document_ingestion`
- `transcription_service`
- `ai_extraction_service`
- `evidence_service`
- `review_workflow`
- `historical_comparison`
- `cross_source_comparison`
- `reporting_service`

## 6. Persistência

Separar logicamente:
- metadados de fontes;
- itens descobertos;
- conteúdo original e localização;
- transcrições/textos extraídos;
- execuções de análise;
- visões e evidências estruturadas;
- revisões e aprovações;
- relatórios e consolidações.

O banco relacional mantém metadados, relações e estados. Conteúdos extensos e arquivos podem ser armazenados em object storage, mantendo no banco URI, hash, metadados e permissões.

## 7. Processamento assíncrono

Descoberta, transcrição e análise devem ser executadas por workers/filas quando o volume justificar. No protótipo, chamadas síncronas podem ser suficientes, mas o desenho deve permitir migração para Celery/RQ ou serviço equivalente.

Cada etapa deve ter status, tentativas, timestamps, erro resumido e mecanismo de retry. Falha em uma fonte não deve interromper o processamento das demais.

## 8. Segurança e operação

- Segredos em variáveis de ambiente ou secret manager.
- Não versionar chaves de API, tokens ou credenciais.
- Autenticação e controle de acesso antes de disponibilizar a interface em produção.
- Logs sem segredos ou dados sensíveis.
- Backups e política de retenção.
- Limites de uso e monitoramento de custos de APIs/modelos.
- Revisão dos termos de uso e direitos de armazenamento de cada fonte.

## 9. Integração futura com decisões de alocação

O Market Outlook Intelligence termina na produção de inteligência e relatórios para o comitê. Uma interface futura poderá exportar decisões formalmente aprovadas para um Investment Intelligence Engine. Essa integração deve consumir apenas decisões aprovadas e versionadas, não inferências não revisadas.
