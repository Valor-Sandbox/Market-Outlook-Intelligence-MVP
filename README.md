# Market Outlook Intelligence

Plataforma institucional de inteligência de investimentos para coletar, estruturar, comparar e consolidar visões macroeconômicas e de alocação de ativos de fontes selecionadas.

## Objetivo

Transformar conteúdos não estruturados — reuniões de comitês, vídeos, outlooks institucionais, relatórios de research e visões de alta convicção — em inteligência rastreável, comparável e historicamente organizada para apoiar o Comitê Internacional de Investimentos.

O sistema é uma ferramenta de apoio à decisão. Não substitui o comitê, não determina automaticamente pesos de alocação e não executa operações.

## Escopo inicial

O MVP prioriza o **GAAC (Global Asset Allocation Committee) da XP**. A arquitetura deve permitir adicionar outras fontes posteriormente, sem redesenho estrutural.

## Handover para Claude Code

O arquivo [CLAUDE.md](CLAUDE.md) contém as instruções obrigatórias do agente de implementação. Para iniciar a execução, siga o [handover completo](docs/CLAUDE_CODE_HANDOVER.md).

Documentos principais:
- [Product Blueprint](docs/PRODUCT_BLUEPRINT.md) — produto, módulos, usuários e regras de negócio.
- [Plano técnico](docs/TECHNICAL_IMPLEMENTATION_PLAN.md) — arquitetura, stack, dados, APIs, IA e segurança.
- [Backlog e critérios de aceite](docs/DELIVERY_BACKLOG.md) — fases e sequência de desenvolvimento.
- [UX e Design System](docs/UX_AND_DESIGN_SYSTEM.md) — experiência, telas e identidade visual.
- [Status de implementação](docs/IMPLEMENTATION_STATUS.md) — o que foi efetivamente implementado e o que ainda não foi verificado.

## Documentação

- [Visão e descrição do produto](docs/PRODUCT_OVERVIEW.md)
- [Requisitos funcionais e não funcionais](docs/REQUIREMENTS.md)
- [Arquitetura proposta](docs/ARCHITECTURE.md)
- [Modelo de dados conceitual](docs/DATA_MODEL.md)
- [Framework de extração por IA](docs/AI_EXTRACTION_FRAMEWORK.md)
- [Roadmap](docs/ROADMAP.md)
- [Especificação funcional e técnica consolidada](docs/PRODUCT_AND_TECHNICAL_SPECIFICATION.md)
- [Pipeline inicial do GAAC da XP](docs/GAAC_PIPELINE.md)
- [Contrato JSON de saída do motor de IA](schemas/analysis-output.schema.json)
- [Migração inicial do PostgreSQL (draft histórico — não aplicar; ver Alembic)](database/migrations/001_initial_schema.sql)
- [Diagnóstico e entrega da Fase 0](docs/PHASE0_ASSESSMENT.md)
- [ADR 0001 — layout e cadeia de migrações](docs/adr/0001-repository-layout-and-migrations.md)
- [Fase 1 — decisões, regras e limitações](docs/PHASE1_NOTES.md)
- [Investigação do canal oficial da XP (D1)](docs/sources/XP_GAAC_CHANNEL_INVESTIGATION.md)

## Princípios

1. Rastreabilidade até a fonte original.
2. Separação entre fatos, expectativas, opiniões e decisões formais.
3. Nenhuma inferência apresentada como informação explícita da fonte.
4. Ausência de informação não significa neutralidade.
5. Revisão humana antes de qualquer utilização como posicionamento oficial.
6. Histórico preservado; análises aprovadas não devem ser sobrescritas.

## Rodando localmente

Pré-requisitos: Docker com Compose **ou** Python 3.12+, [uv](https://docs.astral.sh/uv/), PostgreSQL ≥ 13 e Redis.

```bash
cp .env.example .env                 # placeholders apenas; nunca commitar .env
docker compose up -d --build         # postgres, redis, migrate (alembic), api, worker
curl -s localhost:8000/api/v1/ready  # {"status":"ok", ...}
# OpenAPI: http://localhost:8000/api/v1/docs
```

Sem Docker (a partir de `services/api/`):

```bash
uv sync --frozen
uv run alembic upgrade head          # usa DATABASE_URL
uv run uvicorn app.main:app --reload
uv run celery -A app.workers.celery_app worker --loglevel=INFO
```

Testes e verificações (o mesmo que o CI roda). O banco de `TEST_DATABASE_URL` precisa existir e o schema `moi` dele é recriado a cada execução:

```bash
cd services/api
uv run ruff format --check . && uv run ruff check . && uv run mypy app tests
uv run alembic check                 # ORM e migrações sem divergência
uv run pytest
```

Atalhos equivalentes estão no `Makefile` (`make up`, `make test`, `make check`).

### Fase 1 — caminho de demonstração (API)

> **Tokens são credenciais de alto privilégio.** Uso apenas local/interno; nunca em logs, URLs ou armazenamento do navegador; guarde em cofre de senhas e revogue quando não precisar mais. A API não tem rate limiting e **não está pronta para exposição pública**. Detalhes: [PHASE1_NOTES.md](docs/PHASE1_NOTES.md#operational-security-of-tokens-mandatory-while-this-mechanism-is-in-use).

```bash
# 1. Criar um administrador local (o token é exibido uma única vez)
docker compose exec api python -m app.cli create-user --email admin@example.invalid --name "Admin" --role administrator
export H="Authorization: Bearer <token>"

# 2. Cadastrar a instituição e a fonte (sem alterar código). Channel ID confirmado pelo PO: ver docs/sources/XP_GAAC_CHANNEL_INVESTIGATION.md
curl -s -H "$H" -H 'Content-Type: application/json' localhost:8000/api/v1/institutions -d '{"name":"XP Investimentos","country":"BR"}'
curl -s -H "$H" -H 'Content-Type: application/json' localhost:8000/api/v1/sources -d '{
  "institution_id":"<id>","name":"XP GAAC (YouTube)","source_type":"youtube",
  "source_url":"https://www.youtube.com/@XP_Oficial","external_source_id":"UCf15n72n6pV0RK6-GOi1s1Q",
  "content_types":["committee_transcript"],"is_active":true}'

# 3. Sincronizar manualmente e inspecionar
curl -s -X POST -H "$H" localhost:8000/api/v1/sources/<source id>/sync
curl -s -H "$H" "localhost:8000/api/v1/sync-runs?source_id=<source id>"
curl -s -H "$H" "localhost:8000/api/v1/content-items?relevance_status=relevant"
curl -s -H "$H" localhost:8000/api/v1/triage
```

A descoberta usa o feed público do canal (sem chave e sem custo) e só enxerga os ~15 vídeos mais recentes. Regras e limitações: [PHASE1_NOTES.md](docs/PHASE1_NOTES.md).

## Status

Fase 0 (fundação técnica) implementada e testada. Fase 1 (registro de fontes e descoberta GAAC) implementada em PR próprio, em revisão. Fases 2+ não iniciadas. Detalhes em [IMPLEMENTATION_STATUS](docs/IMPLEMENTATION_STATUS.md).
