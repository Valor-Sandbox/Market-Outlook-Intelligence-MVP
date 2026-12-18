# Market Outlook Intelligence

Plataforma institucional de inteligência de investimentos para coletar, estruturar, comparar e consolidar visões macroeconômicas e de alocação de ativos de fontes selecionadas.

## Objetivo

Transformar conteúdos não estruturados — reuniões de comitês, vídeos, outlooks institucionais, relatórios de research e visões de alta convicção — em inteligência rastreável, comparável e historicamente organizada para apoiar o Comitê Internacional de Investimentos.

O sistema é uma ferramenta de apoio à decisão. Não substitui o comitê, não determina automaticamente pesos de alocação e não executa operações.

## Escopo inicial

O MVP prioriza o **GAAC (Global Asset Allocation Committee) da XP**. A arquitetura deve permitir adicionar outras fontes posteriormente, sem redesenho estrutural.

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
- [Migração inicial do PostgreSQL](database/migrations/001_initial_schema.sql)

## Princípios

1. Rastreabilidade até a fonte original.
2. Separação entre fatos, expectativas, opiniões e decisões formais.
3. Nenhuma inferência apresentada como informação explícita da fonte.
4. Ausência de informação não significa neutralidade.
5. Revisão humana antes de qualquer utilização como posicionamento oficial.
6. Histórico preservado; análises aprovadas não devem ser sobrescritas.

## Status

Documentação funcional e técnica inicial, contrato JSON v1.0, migração PostgreSQL v1 e especificação do pipeline GAAC. A migração ainda deve ser executada e validada em ambiente PostgreSQL de desenvolvimento antes de homologação/produção.
