# Diagnóstico de engenharia e entrega da Fase 0

**Data:** 2026-12-18 · **Autor:** Claude Code (engenheiro de implementação) · **Fase:** 0 — fundação técnica

Este documento é o diagnóstico pedido em `docs/CLAUDE_CODE_START_PROMPT.md` e `docs/CLAUDE_CODE_HANDOVER.md` §6/§12, mais o relatório de encerramento da Fase 0. Tudo o que está marcado como verificado foi executado neste ambiente; o que não foi executado está dito explicitamente.

## 1. Estado real do repositório (antes desta entrega)

- Branch `main`, árvore limpa, 20 commits, **somente documentação**: 17 documentos em `docs/`, `schemas/analysis-output.schema.json` (draft v1.0) e `database/migrations/001_initial_schema.sql` (draft).
- Nenhum código executável, nenhum manifesto de dependências, nenhum Docker/CI, nenhuma credencial.
- Nada estava implantado ou integrado (YouTube, IA, storage, autenticação).

## 2. Auditoria dos drafts (executada)

### 2.1 Migração SQL `001_initial_schema.sql`
- **Executada em PostgreSQL 16 em banco vazio: aplica sem erro, cria 30 tabelas no schema `moi` e semeia os 3 papéis.**
- Não é re-executável (falha com `relation already exists`), o que é esperado para migração, mas confirma que não pode coexistir com o Alembic aplicando as mesmas tabelas.
- Defeito técnico: `UNIQUE (indicator_id, source_name, region, observation_date)` em `indicator_observations` aceita duplicatas quando `region IS NULL` (NULLs distintos). Corrigido no baseline com `NULLS NOT DISTINCT`.
- Faltavam índices nas FKs mais consultadas (fontes, logs, evidências, tabelas de ligação etc.) e um índice para a linha do tempo por série (`view_snapshots(series_id, snapshot_at)`). Adicionados.
- `pgcrypto` não é necessário: `gen_random_uuid()` é nativo no PostgreSQL ≥ 13.

### 2.2 JSON Schema `analysis-output.schema.json`
- **É um Draft 2020-12 válido** (`check_schema` passa).
- Achado importante: os formatos `uuid`, `uri` e `date-time` **não são validados** pelo `jsonschema` sem `FormatChecker` e as extras de formato. Sem isso, `source_url: "not a uri"` e `started_at: "yesterday"` passavam. Corrigido no validador (`jsonschema[format-nongpl]` + `FormatChecker`) e coberto por testes negativos.
- 1 fixture positiva completa + 1 mínima (`insufficient_source`) e 17 fixtures negativas (sem evidência em view/risco/cenário/indicador, enums inválidos, proveniência ausente, confiança > 1, probabilidade > 1, UUID/URI/data inválidos, citação vazia, propriedade extra, `not_mentioned` ausente, versão errada). Todas as fixtures são rotuladas como **FICTIONAL**.

### 2.3 Lacunas semânticas — propostas para o product owner (não aplicadas)

Conforme o CLAUDE.md, mudanças de contrato precisam de proposta antes. Todas abaixo são **aditivas e retrocompatíveis**; nenhuma foi aplicada. Peço aprovação na fase indicada.

| # | Fase | Lacuna | Proposta |
|---|---|---|---|
| P1 | 1 | `content_items` não guarda `classification_reason`, sinais e versão do classificador exigidos pelo GAAC_PIPELINE §3.3 | Colunas `relevance_reason`, `relevance_signals` (JSONB), `classifier_version`, `classified_at` |
| P2 | 1 | `source_sync_logs` só tem `items_discovered`/`items_new`; o backlog exige descobertos/novos/ignorados/falhos | Colunas `items_updated`, `items_skipped`, `items_failed` |
| P3 | 1 | Nova sincronização "atualiza metadados operacionais mas não apaga a captura original" — o draft tem um único `metadata` | `original_metadata` (imutável) + `metadata` (último visto) + `last_seen_at`; `UNIQUE (source_id, canonical_url)` |
| P4 | 2 | Transcrição indisponível não é representável: `transcripts.status` não tem `unavailable` e o CHECK exige texto; `ingestion_status` não tem `transcription_unavailable` (citado no GAAC_PIPELINE §7) | Tabela `transcript_attempts` (método, status, motivo, data) e valor `transcription_unavailable` |
| P5 | 3 | `not_mentioned` do contrato não tem tabela; é necessário para cobertura/comparação | Tabela `analysis_not_mentioned` |
| P6 | 3/4 | `content_items.review_status` conflita com "aprovação vincula-se a um analysis_run específico"; `analysis_runs` não guarda erros de validação nem tokens/custo | Status de revisão no nível do run (derivado de `reviews`), `validation_errors`, `tokens_input/output`, `cost`; `content_items.review_status` vira cache derivado |
| P7 | 3 | Probabilidade de riscos/cenários não tem proveniência: impossível distinguir declarada de inferida (invariante "não fabricar probabilidade") | Schema 1.1 (aditivo): `probability_provenance`; até lá, regra de negócio: probabilidade só se constar da evidência |
| P8 | 3 | Riscos/oportunidades não têm `original_expression` nem `attribution` (invariante de preservar expressão original) | Campos opcionais no schema 1.1 e colunas correspondentes |
| P9 | 3 | Nada impede `UPDATE` em `analysis_runs`/views/evidências (imutabilidade só por convenção) | Trigger que bloqueia UPDATE/DELETE nessas tabelas, exceto colunas de status operacional |
| P10 | 4 | `reviews` não guarda correções humanas separadas da saída bruta | Tabela `review_corrections` (campo, valor original, valor corrigido, revisor) |
| P11 | 4 | `users` não tem nenhum mecanismo de autenticação | Depende da decisão D4 abaixo |
| P12 | 6 | `view_series.view_key` inclui `epistemic_type`; regra de casamento ainda indefinida | Definir e testar regra de série na Fase 6 |
| P13 | 8 | `report_versions.source_analysis_run_ids` é `UUID[]`; o plano técnico exige proveniência consultável relacionalmente | Tabela `report_version_analysis_runs` |

Inconsistência menor de documentação: o GAAC_PIPELINE cita `analysis-output-1.0.schema.json`, mas o arquivo é `schemas/analysis-output.schema.json` (o `$id` usa `-1.0`). Não renomeei nada.

## 3. Arquitetura adotada (ADR 0001)

Monólito modular com jobs assíncronos, conforme o plano técnico. Layout backend-first, sem criar `apps/web` antes da Fase 5:

```text
services/api/            FastAPI + SQLAlchemy 2 + Alembic + Celery (Python 3.12+, uv)
  app/core/              config (env), logging JSON, request ID, erros padronizados
  app/db/                Base (schema "moi", convenção de nomes), sessão
  app/models/            30 tabelas reconciliadas com o draft
  app/api/v1/            /health, /ready (+ OpenAPI em /api/v1/docs)
  app/contracts/         validador do JSON Schema canônico
  app/workers/           Celery (Redis), job_id correlacionado nos logs
  alembic/versions/      0001_baseline_schema — cadeia canônica única
  tests/                 48 testes (PostgreSQL real)
schemas/                 contrato de IA (inalterado)
database/migrations/     draft SQL mantido apenas como referência histórica
docker-compose.yml       postgres 16, redis 7, migrate, api, worker
.github/workflows/ci.yml lint, tipos, migração do zero, drift, testes
```

Ver `docs/adr/0001-repository-layout-and-migrations.md`.

## 4. Fase 0 — critérios de aceite

| Critério (DELIVERY_BACKLOG) | Status | Evidência |
|---|---|---|
| Checkout limpo sobe seguindo o README | ✅ | `docker compose up -d --build`: postgres/redis healthy, `migrate` aplicou `0001`, `api` healthy, `worker` processou `moi.diagnostics.ping` → `pong` com `job_id` no log |
| Endpoint de health funciona | ✅ | `GET /api/v1/health` 200; `GET /api/v1/ready` 200 com `database: migration 0001`, `redis: ok`; 503 quando o banco está inacessível (testado) |
| Banco criado do zero só por migrações | ✅ | Teste derruba o schema, roda `alembic upgrade head`, confere as 30 tabelas e os papéis; downgrade→upgrade também testado |
| CI passa sem credenciais de provedores | ⚠️ parcial | Workflow criado e todos os seus passos rodados localmente com sucesso; **a execução no GitHub Actions só será vista no PR** |
| Nenhum segredo commitado | ✅ | `.env` ignorado; `.env.example` só com placeholders vazios (teste automatizado); logs redigem chaves sensíveis (teste) |
| Testes de migração detectam drift | ✅ | `alembic check` sem diferenças; teste adiciona coluna fora do ORM e confirma que o drift é detectado |
| Schema reconciliado com ORM e JSON Schema | ✅ | Comparação coluna a coluna entre o banco do draft e o do Alembic: mesmas 30 tabelas, colunas, tipos, defaults e CHECKs; diferenças só nas correções técnicas da §2.1 |

## 4.1 Correções da revisão independente (2026-12-18)

| Bloqueador | Correção | Evidência |
|---|---|---|
| Portas do Compose expostas em todas as interfaces | `127.0.0.1:5432`, `127.0.0.1:6379`, `127.0.0.1:8000` | `docker compose ps` mostra `127.0.0.1:…->…`; `/ready` responde em localhost e não responde pelo IP de rede do host; `test_compose_publishes_ports_on_loopback_only` |
| Mensagens e exceções logadas sem sanitização | `sanitize_text` aplicado à mensagem, à exceção/traceback, à stack, a todo valor string de `extra` (inclusive aninhado) e ao formato console; remove só a parte secreta (Bearer/Basic, tokens `moi_`, chaves `sk-`/`AIza`, `user:senha@` em URLs/DSNs, `chave=valor` sensível) | `tests/test_log_sanitization.py` (16 testes, inclusive uma requisição real que falha com credenciais na exceção: o log mantém request ID, classe e traceback e não contém nenhum segredo) |

## 5. Comandos exatos

```bash
# Stack completa (Docker)
cp .env.example .env
docker compose up -d --build
curl -s localhost:8000/api/v1/ready
docker compose exec worker celery -A app.workers.celery_app call moi.diagnostics.ping

# Desenvolvimento local (PostgreSQL 16 + Redis locais ou os do compose)
cd services/api
uv sync --frozen
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
# o banco de teste precisa existir: createdb moi_test (o schema "moi" dele é recriado a cada execução)
uv run ruff format --check . && uv run ruff check . && uv run mypy app tests && uv run alembic check && uv run pytest
```

Resultado nesta máquina (após as correções da revisão): `ruff format --check` ok (38 arquivos), `ruff check` ok, `mypy --strict` ok (36 arquivos), `alembic upgrade head` em banco vazio, `alembic check` "No new upgrade operations detected", `pytest` **64 passed**.

Problemas reais encontrados ao subir a stack e já corrigidos: o transporte Redis do Celery/kombu importa `packaging` sem declará-lo (o worker caía no boot); a reflexão do Alembic perdia o schema quando o usuário do banco tem o mesmo nome do schema (`$user` no `search_path`), gerando falso drift.

## 6. Limitações conhecidas da Fase 0
- Ainda sem autenticação/RBAC (Fase 4) e sem endpoints de domínio (Fase 1+).
- `updated_at` é atualizado pelo ORM; `UPDATE` em SQL bruto não o altera.
- Imagem Docker validada neste ambiente com um certificado de proxy injetado só no build local (não commitado); em máquina comum o Dockerfile roda sem isso.
- CI do GitHub ainda não executado (aguarda o PR).

## 7. Plano da próxima sprint (Fase 1 — registro de fontes e descoberta GAAC)
1. Aplicar P1–P3 (após aprovação) em `0002`.
2. Modelos/serviços/API de Institution e Source; criar/editar/ativar/desativar restrito a administrador (com autenticação mínima por token até a Fase 4) e auditado.
3. Adaptador de descoberta do YouTube atrás de interface, com fixtures; nada de chamada real em CI.
4. Classificador GAAC por regras versionado (sinais fortes/complementares; relevant/uncertain/irrelevant com motivo).
5. Ingestão idempotente (source+video_id, URL canônica), isolamento de falha por item, logs de sync com contagens.
6. Endpoint e job de sync manual; lista de triagem de `uncertain`.

## 8. O que depende do product owner

| # | Decisão / insumo | Bloqueia |
|---|---|---|
| D1 | Confirmar o **channel ID oficial da XP** no YouTube (não vou adivinhar). Posso levantá-lo a partir do vídeo de referência para você confirmar | Teste real da Fase 1 |
| D2 | **Chave da YouTube Data API** (projeto Google Cloud) **ou** aprovar descoberta via feed RSS público do canal (sem chave, mas só os ~15 vídeos mais recentes) | Teste real da Fase 1 |
| D3 | **Direitos de transcrição**: a API oficial de legendas (`captions.download`) exige OAuth e, até onde a documentação indica, só serve para vídeos que a conta autorizada pode editar. Para vídeos da XP, as opções legítimas são upload manual, autorização da XP ou speech-to-text sujeito a revisão de termos. Não vou usar extração não oficial sem sua decisão | Fase 2 |
| D4 | Autenticação: SSO/OIDC corporativo ou login local | Fase 4 |
| D5 | Provedor e modelo de IA (o mock determinístico cobre CI) | Uso real da Fase 3 |
| D6 | Aprovar as propostas P1–P13 (P1–P3 já na Fase 1) | Migrações seguintes |

Referência sobre a API de legendas: https://developers.google.com/youtube/v3/docs/captions/download
