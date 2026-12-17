# AI Extraction Framework

## 1. Objetivo

Converter conteúdo original em inteligência de investimentos estruturada, mantendo fidelidade à fonte, atribuição correta e evidência verificável.

A IA deve organizar o que foi dito ou publicado; não deve completar lacunas com conhecimento externo nem apresentar inferências como declarações da instituição.

## 2. Categorias de informação

Cada item material deve receber uma classificação:

- `FACT_OR_OBSERVATION`: dado ou fato apresentado como observado.
- `MARKET_EXPECTATION`: expectativa precificada ou consenso de mercado mencionado.
- `INDIVIDUAL_OPINION`: opinião atribuível a participante ou autor.
- `COMMITTEE_CONSENSUS`: visão apresentada explicitamente como consenso do comitê.
- `FORMAL_DECISION`: decisão formal do comitê.
- `RECOMMENDATION`: recomendação explícita.
- `SYSTEM_INFERENCE`: inferência analítica do sistema, separada das declarações da fonte.

Não elevar uma opinião individual a consenso sem evidência explícita.

## 3. Dimensões de extração

### Identificação
- instituição e fonte;
- nome do comitê/publicação;
- data da reunião e/ou publicação;
- horizonte de investimento;
- autores e participantes, quando identificados.

### Macroeconomia
- crescimento e atividade;
- inflação;
- emprego;
- política fiscal;
- condições financeiras;
- diferenças regionais.

### Política monetária e juros
- bancos centrais;
- trajetória esperada de juros;
- juros nominais e reais;
- curva de juros e inclinação;
- riscos e catalisadores.

### Renda fixa e crédito
- soberanos e crédito corporativo;
- qualidade de crédito;
- spreads;
- duration e sensibilidade a juros;
- preferência por segmentos, regiões e prazos.

### Ações
- regiões e países;
- setores;
- estilos e fatores;
- valuation, lucros e fundamentos quando discutidos;
- preferência relativa e riscos.

### Moedas e commodities
- direção e drivers cambiais;
- moedas relevantes;
- commodities e fatores de oferta/demanda.

### Cenários e riscos
- cenário base, otimista, pessimista e caudas;
- premissas;
- gatilhos;
- eventos que invalidariam a tese;
- probabilidade somente quando explicitada.

### Posicionamento e decisão
- exposição preferida ou evitada;
- direção da visão;
- convicção;
- horizonte;
- decisão formal versus recomendação ou comentário.

### Temas estruturais
- tecnologia e inteligência artificial;
- geopolítica;
- demografia;
- transição energética;
- mudanças regulatórias ou estruturais relevantes.

### Implicações para asset allocation
Extrair implicações qualitativas, por exemplo preferência relativa entre classes, regiões ou fatores. Não gerar pesos percentuais ou uma carteira-modelo se a fonte não os fornecer explicitamente.

## 4. Evidência e localização

Toda visão material deve conter:
- trecho original curto ou referência textual;
- timestamp inicial/final para áudio/vídeo, quando disponível;
- página/seção para documentos, quando disponível;
- URL da fonte;
- identificação da versão de transcrição/documento.

Se a localização exata não estiver disponível, registrar essa limitação. Não inventar timestamps, páginas ou citações.

## 5. Horizonte e convicção

Horizonte deve preservar a linguagem original sempre que possível e também pode ser normalizado em categorias, desde que o valor original seja mantido.

Convicção:
- registrar nível explícito quando houver;
- não inferir convicção apenas pela força retórica;
- se houver classificação assistida, marcar como inferida, explicar critério e atribuir confiança da extração separadamente da convicção do investidor.

## 6. Comparação temporal

Comparar com a reunião/publicação anterior da mesma fonte:
- o que mudou;
- o que permaneceu;
- novas teses;
- teses abandonadas;
- mudanças de direção;
- mudanças de horizonte;
- mudanças de convicção;
- novas condições ou riscos.

Toda comparação deve citar as duas versões e suas respectivas datas.

## 7. Comparação entre instituições

Comparar apenas temas suficientemente equivalentes. Exibir:
- fonte e data;
- horizonte;
- tipo de informação;
- direção;
- convicção explícita, se houver;
- evidências;
- convergência/divergência;
- ressalvas de comparabilidade.

Não transformar falta de cobertura de um tema em discordância.

## 8. Formato de saída recomendado

Cada análise deve produzir:
1. metadados da fonte;
2. resumo executivo;
3. cenário macro;
4. views por classe de ativo;
5. cenários e riscos;
6. posicionamentos e decisões;
7. temas estruturais;
8. indicadores a monitorar;
9. mudanças versus análise anterior;
10. evidências;
11. limitações e itens não informados;
12. metadados de execução (modelo, prompt, data, versão).

A saída estruturada deve ser JSON validável por schema e acompanhada de relatório legível em Markdown.

## 9. Regras negativas obrigatórias

- Não inventar informação, número, data, participante, previsão ou recomendação.
- Não completar conteúdo ausente com conhecimento geral.
- Não atribuir ao comitê uma opinião individual.
- Não converter expectativa de mercado em decisão institucional.
- Não confundir cenário condicional com previsão central.
- Não omitir divergências relevantes.
- Não tratar ausência como neutralidade.
- Não gerar alocação percentual sem base explícita.
- Não ocultar falhas de transcrição ou baixa qualidade da fonte.

## 10. Revisão humana

O analista deve poder:
- conferir evidências;
- corrigir atribuições;
- editar a síntese;
- marcar extração incorreta;
- aprovar ou rejeitar a versão;
- registrar comentários.

A versão gerada por IA e a versão revisada devem permanecer disponíveis para auditoria.



## 11. Taxonomia normalizada para comparação

A extração deverá preservar integralmente a expressão original da fonte e, em campos separados, atribuir uma categoria normalizada quando houver evidência suficiente.

### Direção
- very_negative
- negative
- neutral
- positive
- very_positive

### Convicção
- low
- moderate
- high

### Horizonte
- short_term
- medium_term
- long_term

Para cada classificação normalizada, registrar:
- valor original e trecho que o sustenta;
- valor normalizado;
- status: explícito, normalizado, inferido ou não disponível;
- justificativa/método de normalização;
- confiança da extração, em campo separado.

Não inferir convicção a partir de linguagem enfática isolada. Se a instituição não declarar convicção, manter o campo como não informado, salvo quando houver critério de normalização documentado e claramente sustentado. A confiança do modelo não é medida da convicção da instituição.

## 12. Comparação histórica e eventos de mudança

Executar duas análises complementares:

1. **Dentro da instituição:** comparar cada nova publicação com a publicação anterior relevante da mesma instituição, acompanhando direção, convicção, horizonte, premissas e justificativas.
2. **Entre instituições:** comparar views equivalentes de fontes diferentes, respeitando data, horizonte, região, definição e contexto.

Cada mudança identificada deverá apontar para a evidência da versão anterior e da versão atual. Distinguir mudança explícita, mudança normalizada e possível mudança inferida. Ausência de comentário não representa manutenção, neutralidade ou reversão.

As saídas comparativas deverão apresentar atribuição institucional, data, horizonte, expressão original, classificação normalizada e ressalvas de comparabilidade. Não criar consenso agregado por simples média ou votação de views.

## 13. Saídas para relatórios consolidados

A IA deverá fornecer dados estruturados que permitam produzir:
- relatório individual por fonte;
- painel histórico por instituição;
- matriz comparativa entre instituições;
- relatório consolidado mensal, visualmente amigável.

Toda síntese integrada deve manter a atribuição das opiniões e links para as evidências. A síntese do sistema deve ser identificada como síntese analítica, nunca como recomendação da instituição ou recomendação própria da IA.
