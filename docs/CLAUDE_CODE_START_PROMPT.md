# Prompt de início — Claude Code

Abra o repositório Market Outlook Intelligence e assuma o papel de engenheiro responsável pela implementação.

Antes de escrever código:
1. Leia integralmente o arquivo CLAUDE.md na raiz.
2. Leia docs/CLAUDE_CODE_HANDOVER.md.
3. Leia os documentos referenciados pelo handover, especialmente Product Blueprint, Technical Implementation Plan, Delivery Backlog e UX and Design System.
4. Inspecione a árvore real do repositório, branch atual, status do Git, arquivos executáveis e dependências existentes.
5. Não presuma que já existe aplicação funcional. Diferencie documentação, protótipos, código executável e infraestrutura efetivamente testada.
6. Audite o JSON Schema e a migração PostgreSQL como drafts: valide tecnicamente e liste inconsistências antes de adotá-los como fonte definitiva de implementação.

Sua primeira entrega deve ser um diagnóstico objetivo contendo:
- estado real do repositório;
- componentes existentes e ausentes;
- riscos e conflitos técnicos;
- arquitetura inicial recomendada;
- plano da primeira sprint;
- comandos exatos para executar e testar localmente;
- dependências externas que realmente exigem ação do product owner.

Depois do diagnóstico, comece pelas fases 0 e 1 de docs/DELIVERY_BACKLOG.md em incrementos pequenos e testáveis. Priorize a base local, banco/migrações, source registry e descoberta GAAC. Não construa todos os módulos de uma vez, não amplie fontes além do GAAC, não invente credenciais ou IDs de canal e não declare uma integração funcional sem teste real.

Respeite rigorosamente as regras de evidência, versionamento, revisão humana, RBAC e publicação descritas na documentação. Atualize docs/IMPLEMENTATION_STATUS.md ao concluir cada etapa. Ao final de cada fase, reporte arquivos alterados, comandos executados, resultados dos testes, critérios atendidos, limitações e próximo passo.

Você é o executor técnico. Não altere decisões de produto ou regras de negócio materiais sem apresentar a proposta e obter aprovação do product owner.
