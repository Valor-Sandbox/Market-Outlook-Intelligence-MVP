# GAAC da XP — Pipeline inicial de captura e inteligência

**Versão:** 1.0  
**Status:** Especificação de implementação do primeiro conector  
**Fonte inicial:** canal oficial da XP no YouTube, com escopo restrito a conteúdos do Global Asset Allocation Committee (GAAC).

## 1. Objetivo e limites

Implementar o primeiro fluxo operacional de ponta a ponta: descobrir conteúdos potencialmente relacionados ao GAAC, classificar sua relevância, capturar metadados e transcrição quando disponível, executar a extração estruturada, validar o contrato JSON e encaminhar o resultado para revisão humana.

O conector não deve monitorar indiscriminadamente todos os vídeos de investimentos da XP. A arquitetura deverá permitir novos conectores sem alterar o contrato de análise.

Vídeo de referência inicial informado para o projeto: https://www.youtube.com/watch?v=cl-REGQonsU

## 2. Componentes do fluxo

1. Scheduler: inicia sincronização diária da fonte ativa.
2. YouTube Discovery Adapter: consulta canal/listagens e coleta metadados públicos disponíveis.
3. GAAC Relevance Classifier: decide relevant, irrelevant ou uncertain.
4. Deduplication & Ingestion: identifica o vídeo por video_id, URL canônica e hash quando houver conteúdo capturado.
5. Transcript Adapter: tenta obter legendas/transcrição e preserva timestamps e idioma.
6. Segmentation: cria segmentos com IDs estáveis, texto e timestamps.
7. AI Analysis Adapter: executa prompts versionados e solicita saída compatível com analysis-output-1.0.schema.json.
8. Schema Validation: valida a resposta antes de persistir opiniões e evidências.
9. Review Queue: encaminha análise válida para pending_review.
10. Publication Gate: somente análises aprovadas podem alimentar dashboards oficiais e relatórios.

## 3. Identificação de conteúdo GAAC

A identificação não pode depender exclusivamente da palavra GAAC no título.

### 3.1 Sinais fortes
- Título ou descrição contém GAAC.
- Título ou descrição contém Global Asset Allocation Committee.
- Título ou descrição contém Comitê de Alocação Global.
- A publicação identifica explicitamente uma reunião, apresentação ou atualização do comitê.

### 3.2 Sinais complementares
- Participantes identificados como membros/representantes do comitê.
- Contexto e descrição compatíveis com reunião de alocação global.
- Referência a uma edição ou reunião periódica do GAAC.

### 3.3 Decisão do classificador
- relevant: pelo menos um sinal forte ou combinação consistente de sinais complementares.
- uncertain: evidência insuficiente ou ambígua; encaminhar para triagem, sem análise automática como GAAC confirmado.
- irrelevant: conteúdo claramente fora do escopo.

O classificador deve armazenar classification_reason, sinais encontrados e versão da regra/modelo. Não inferir que um vídeo pertence ao GAAC apenas por discutir macroeconomia ou alocação global.

## 4. Captura e deduplicação

Metadados mínimos:
- video_id como external_id;
- título e descrição originais;
- URL canônica;
- data de publicação;
- duração, quando disponível;
- canal e identificador externo do canal;
- idioma, quando disponível;
- participantes/hosts, somente quando identificados pela fonte;
- data/hora da captura;
- payload original de metadados para auditoria.

Chaves de idempotência:
1. source_id + external_id;
2. URL canônica normalizada;
3. hash de transcrição/conteúdo, quando disponível.

Uma nova sincronização do mesmo vídeo atualiza metadados operacionais, mas não apaga a captura original nem uma análise anterior. Mudança material no conteúdo deve gerar nova versão de transcrição e nova analysis_run.

## 5. Transcrição e segmentação

Ordem de preferência:
1. Legendas/transcrição disponibilizadas pelo próprio YouTube, quando acessíveis e permitidas.
2. Transcrição fornecida manualmente por usuário autorizado.
3. Serviço de speech-to-text aprovado pela instituição, em fase posterior e sujeito a revisão de direitos/custos.

Se a transcrição não estiver disponível:
- marcar transcription_status = unavailable;
- registrar motivo e tentativa;
- não inventar transcrição;
- permitir upload manual autorizado ou nova tentativa futura.

Cada segmento deve preservar texto original, segment_index, timestamp inicial/final se disponível, falante somente se identificado e versão da transcrição. A segmentação deve manter contexto suficiente para que a evidência não seja retirada de uma frase isolada.

## 6. Execução da IA

A análise recebe metadados do vídeo, transcrição e segmentos, identificação da instituição/fonte, taxonomia vigente, versão do prompt e versão do JSON Schema.

A IA deve:
- identificar fatos, expectativas, opiniões individuais, consenso explícito, decisões e recomendações;
- separar visão macro de posicionamento por classe de ativo;
- preservar expressões originais;
- normalizar somente quando houver evidência suficiente;
- registrar evidência para cada view, risco, oportunidade, cenário e indicador;
- preencher not_mentioned para dimensões relevantes verificadas e não cobertas;
- deixar probabilidades, convicção e horizonte como não disponíveis quando não declarados;
- distinguir confiança de extração da convicção da instituição.

A saída deve ser validada contra schemas/analysis-output.schema.json. Resposta inválida não pode ser parcialmente publicada: salvar a resposta bruta, marcar invalid_output, registrar erros e permitir retry/correção.

## 7. Estados do pipeline

### Content / ingestion
discovered → captured → transcription_pending → transcribed → processing → processed

Estados de exceção: failed, transcription_unavailable, irrelevant, uncertain.

### Review / publication
pending_review → approved → published

Alternativas: rejected, changes_requested.

A análise aprovada deve referenciar um analysis_run_id específico. Uma nova execução não herda aprovação anterior. A publicação requer aprovação humana explícita.

## 8. Retries, observabilidade e custos

- Cada etapa registra início, fim, duração, tentativas e erro.
- Retry com backoff para falhas transitórias de API/rede.
- Não repetir automaticamente erros permanentes (vídeo removido, sem permissão, credencial inválida) sem intervenção.
- Limitar concorrência e chamadas à API.
- Registrar tokens/custo do provedor de IA quando disponíveis.
- Uma falha de um vídeo não deve interromper os demais itens da sincronização.
- A sincronização deve ser idempotente.

## 9. Revisão humana

A fila deve exibir título, instituição, data e URL; transcrição e timestamps; resumo da IA; views e classificações; evidências clicáveis; limitações e confiança de extração; modelo e versão do prompt.

O revisor pode aprovar, rejeitar ou solicitar correção. Toda alteração humana deve ser registrada sem apagar a saída original da IA.

## 10. Critérios de aceite do primeiro fluxo

1. A fonte GAAC pode ser cadastrada sem alteração de código.
2. A sincronização diária descobre vídeos novos e não duplica itens.
3. A regra de relevância distingue GAAC de outros vídeos da XP.
4. Conteúdo ambíguo fica em triagem e não é tratado como GAAC confirmado.
5. O sistema armazena metadados e URL original.
6. A indisponibilidade de transcrição fica registrada e não gera conteúdo inventado.
7. Segmentos preservam timestamps quando disponíveis.
8. A análise gera JSON compatível com o schema versionado.
9. Toda view material contém ao menos uma evidência.
10. Saída inválida não entra na fila de aprovação como análise concluída.
11. Análises não aprovadas não alimentam relatórios oficiais.
12. Uma nova execução preserva a análise anterior e cria novo histórico.

## 11. Variáveis de ambiente esperadas

- YOUTUBE_API_KEY
- DATABASE_URL
- OBJECT_STORAGE_BUCKET
- OBJECT_STORAGE_ENDPOINT
- AI_PROVIDER
- AI_API_KEY
- AI_MODEL
- AI_PROMPT_VERSION
- ANALYSIS_SCHEMA_VERSION

Segredos devem permanecer em secret manager ou ambiente seguro e nunca ser commitados no repositório.

## 12. Pendências de implementação e conformidade

- Confirmar o canal oficial e seu identificador estável do YouTube.
- Validar disponibilidade, permissões e termos de uso para transcrições.
- Definir provedor de speech-to-text caso legendas não estejam disponíveis.
- Implementar worker e scheduler (Celery/Redis ou alternativa aprovada).
- Implementar autenticação, RBAC e interface de revisão antes de uso institucional amplo.
- Validar custos, retenção e direitos de armazenamento de vídeos/transcrições.
