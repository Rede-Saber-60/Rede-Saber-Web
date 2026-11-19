# Rede Saber 60+ — Entrega 3: Arquitetura de Dados (Brasil, somente Web)

**Data de revisão:** 18/11/2026  
**Abrangência:** Brasil inteiro (27 UFs), com filtros por UF e município na interface.  
**Canal definido pelo grupo:** exclusivamente **página web**, construída em React; sem aplicativo mobile.  
**Natureza da entrega:** projeto técnico e contrato da API; **não equivale a software já implementado**.

> **Divergência a validar:** o enunciado do professor exige aplicativo **e** página web utilizando a mesma API. O grupo optou por apenas uma aplicação web. Essa decisão precisa ser validada com o professor, pois **não cumpre literalmente o requisito dos dois canais**. A documentação reflete fielmente a decisão atual do grupo.

## 1. Objetivo e ligação com as Entregas 1 e 2

A Rede Saber 60+ aproxima idosos interessados em transmitir conhecimentos de escolas, CRAS e bibliotecas que atendem crianças, sempre mediante triagem, autorizações e supervisão institucional. A solução continua contendo **dois produtos na mesma aplicação web**:

- **Observatório público** (`/obs`): reúne dados abertos do Brasil inteiro, com indicadores por município e filtros por UF, sem identificação de pessoas.
- **Plataforma de Encontros restrita** (`/plat`): cadastro de idosos e responsáveis, triagem, pedidos, sugestões de pareamento, aprovação, presença e consentimentos; usa dados inteiramente sintéticos no MVP.

A **Entrega 1** reúne dados e fontes nacionais. A **Entrega 2** descreve o modelo estrela/constelação no esquema `obs` e o modelo relacional no esquema `plat`, bem como regras de permissão, consentimento e auditoria. Esta Entrega 3 desenha como essas estruturas serão alimentadas e consultadas.

### 1.1. Abrangência nacional e filtragem por UF

Os dados públicos serão ingeridos e tratados **sem filtrar uma UF específica**. A estrutura da dimensão `obs.dim_territorio` contém `cod_ibge`, `municipio`, `uf`, `regiao` e `faixa_porte`, permitindo selecionar a UF **na consulta** ou no painel.

Exemplo: `GET /obs/municipios?uf=MG` retorna municípios mineiros, enquanto `GET /obs/municipios?uf=SP` consulta os paulistas **usando a mesma base**. Sem parâmetro `uf`, a API permite paginação nacional. Um município é identificado por **código IBGE de sete caracteres**; a UF não é inferida de grafias de nomes.

**Decisão técnica:** manter todas as UFs na Bronze, Silver e Gold evita rodar 27 pipelines independentes, simplifica a atualização das fontes e permite comparações nacionais. Para o integrante responsável por MG, a visualização e as consultas poderão ser configuradas com `uf=MG`, sem restringir a arquitetura do grupo a Minas Gerais.

## 2. Diagrama de arquitetura próprio

![Diagrama: pipeline público nacional, página web React, API REST e banco restrito](../diagramas/rede_saber_60_brasil_web_arquitetura.png)

Formatos editáveis disponíveis no repositório: `diagramas/rede_saber_60_brasil_web_arquitetura.mmd` (Mermaid) e `.dot` (Graphviz). O `.svg` preserva qualidade ao ampliar.

```mermaid
flowchart TB
  IBGE[IBGE / SIDRA] --> ETL[Python: ingestão nacional]
  INEP[INEP / Censo Escolar] --> ETL
  MDS[MDS / CadÚnico agregado] -.-> ETL
  CNES[DATASUS / CNES] -.-> ETL

  subgraph DADOS[Pipeline público — Brasil inteiro]
    ETL --> BR[Bronze: dados brutos nacionais]
    BR --> SI[Silver: limpeza, padronização e códigos IBGE]
    SI --> GOLD[Gold: fatos e dimensões nacionais]
    GOLD --> OBS[(PostgreSQL: esquema obs)]
  end

  subgraph PLATAFORMA[Domínio restrito — registros sintéticos]
    MOCK[Mocks de gov.br, CPF, certidão e saúde] -.-> RULES[Spring Boot: cadastro, triagem, consentimento e encontros]
    RULES --> PLAT[(PostgreSQL: esquema plat)]
    RULES --> ML[Modelo preditivo explicável / dados sintéticos]
    PLAT --> AGG[Agregação e controle de publicação]
  end

  WEB[Portal React: Observatório público + gestão restrita] <--> API[API Spring Boot: /obs público; /plat com autenticação]
  API --> OBS
  API --> RULES
  AGG -. apenas agregados aprovados .-> OBS
  WEB --> FILTRO[Seleção da UF na consulta: MG, SP, RJ... ou Brasil]

  classDef fonte fill:#e7f3fa,stroke:#3683b0,color:#133651
  classDef dado fill:#e9f8f2,stroke:#31916b,color:#164b38
  classDef privado fill:#fff2df,stroke:#bd862c,color:#654214
  classDef interface fill:#eeeeff,stroke:#7771b8,color:#2b2768
  class IBGE,INEP,MDS,CNES fonte
  class ETL,BR,SI,GOLD,OBS dado
  class RULES,PLAT,MOCK,ML,AGG privado
  class WEB,API,FILTRO interface
```

### 2.1. Fluxo público (Observatório)

1. **IBGE/SIDRA e INEP** serão as duas primeiras fontes reais processadas no MVP; **MDS** (CadÚnico agregado/Censo SUAS) e **DATASUS/CNES** compõem a expansão da ingestão pública, para atender ao catálogo mínimo de quatro fontes. INSS e Atlas Brasil permanecem documentados como fontes futuras.
2. **Python (`requests`, `pandas`)** executa extração e validação com registro de URL, data da coleta, arquivo, período de referência e erros.
3. **Bronze:** preserva os arquivos nacionais brutos (CSV/JSON) com metadados para reprocessamento.
4. **Silver:** limpa tipos, padroniza códigos municipais, trata ausentes, valida chaves, fontes e anos; **não descarta UFs**.
5. **Gold:** organiza dimensões e fatos nacionais segundo o modelo da Entrega 2 (`fato_populacao`, `fato_escola` etc.), derivando indicadores publicados com metodologia identificada.
6. **PostgreSQL `obs`:** hospeda somente dados públicos e agregados publicáveis, acessados pela API em modo leitura.
7. **React (área pública):** exibe o painel e envia filtros por UF/município à API, por exemplo `GET /obs/resumo?uf=MG`.

### 2.2. Fluxo restrito (Plataforma de Encontros)

1. **A mesma página web React** possui telas protegidas para idosos, responsáveis e instituições. A separação é **lógica e por autorização**; não existe aplicativo mobile.
2. **API Spring Boot** recebe requisições autenticadas `/plat`, autentica (mock no MVP), valida perfis, vínculos, regras de triagem e registra a autoria em `auditoria_campo` com origem `web`.
3. **PostgreSQL `plat`** guarda cadastros sintéticos, vínculos, consentimentos, pedidos, sugestões, encontros e auditoria. Dados de saúde ficam separados com acesso reforçado.
4. **Mocks** simulam gov.br, validação de CPF, certidão de antecedentes e CADSUS/e-SUS APS; nenhuma integração real restrita é presumida ou realizada.
5. **Modelo preditivo explicável** (regressão logística com dados sintéticos) estima a chance de continuidade de um par. Sua previsão **não autoriza contato com crianças** nem substitui triagem e aprovação pela coordenação.
6. **Publicação de indicadores operacionais:** eventuais contagens provenientes de `plat` passam por agregação, supressão de células pequenas e revisão contra reidentificação **antes** de qualquer publicação em `obs`; não há exposição linha a linha.

**Fronteira de segurança:** não existem chaves estrangeiras de pessoa entre `obs` e `plat`. O uso de `cod_ibge` como referência territorial não abre acesso a registros individuais. No protótipo, podem existir dois *schemas* no mesmo PostgreSQL, com roles distintas. Em produção, é preferível considerar isolamento em instâncias distintas.

## 3. Tecnologias escolhidas e justificativas

| Componente | Tecnologia proposta | Por que usar? | Entrega prevista |
|---|---|---|---|
| Extração | Python + `requests` + `pandas` | Familiar ao grupo; permite REST, CSV e testes reproduzíveis | MVP: IBGE e INEP |
| Agendamento | Script com logs (Prefect opcional depois) | Menos infraestrutura para o protótipo | MVP |
| Bronze | CSV/JSON em pastas por fonte e data | Preserva rastreabilidade e dados originais | MVP |
| Silver | Python/pandas | Padroniza códigos IBGE, datas, ausentes e granularidade | MVP nacional |
| Gold | PostgreSQL e consultas SQL | Materializa fatos, dimensões e indicadores | MVP nacional |
| Armazenamento | PostgreSQL com schemas `obs` e `plat` e roles separados | Integridade relacional e isolamento lógico | MVP |
| Backend | Java + Spring Boot (monólito modular) | Centraliza regras e controla acesso sem complexidade de microserviços | Contrato na Entrega 3; implementação no MVP |
| Comunicação | REST/JSON + OpenAPI 3.1.1 | Contrato claro, documentável e testável | Entrega 3 |
| Interface | **React web responsivo** | Um único projeto web para painel público e telas restritas | MVP: painel e cadastro |
| Visualização | React + biblioteca de mapas/gráficos | Filtro dinâmico por UF e comparações municipais | MVP |
| Autenticação | Token de teste + permissões por papel; gov.br mock | Demonstra autorização sem acessar serviço externo real | MVP com dados sintéticos |
| Integrações restritas | Serviços mock | Exigência de segurança, sem uso de dados reais | MVP |
| Modelo preditivo | Python/scikit-learn, regressão logística | Simplicidade e interpretabilidade | MVP, dados sintéticos |

**Por que monólito modular?** O backend pode ter módulos internos de Observatório, Cadastro, Triagem, Encontros e Autorização sem exigir múltiplos serviços e autenticação distribuída. Para o prazo acadêmico, reduz manutenção e complexidade.

## 4. Fontes, modelo de dados e qualidade

A definição do catálogo público é reaproveitada da Entrega 1 e a estrutura lógica da Entrega 2.

| Fonte | Abrangência de coleta | Destino no modelo estrela | Papel no MVP |
|---|---|---|---|
| IBGE / Censo 2022 / SIDRA | Brasil, por município e grupo etário | `fato_populacao`, `dim_territorio`, `dim_faixa_etaria` | Processar dados reais |
| INEP / Censo Escolar | Brasil, por município/escola | `fato_escola`, `dim_etapa_ensino` | Processar dados reais |
| MDS / CadÚnico agregado / Censo SUAS | Brasil, agregados territoriais | `fato_vulnerabilidade` | Fonte aberta prevista, a integrar |
| DATASUS / CNES | Brasil, estabelecimentos | `fato_saude_estrutura` | Fonte aberta prevista, a integrar |
| INSS / Boletim | Brasil | `fato_previdencia` | Expansão |
| Atlas Brasil | Brasil | `fato_idhm` | Expansão |

**Importante:** o enunciado requer **pelo menos quatro fontes abertas no Observatório**, mas a Entrega 4 pede pipeline com **duas fontes reais**. O relatório não afirma que MDS e CNES já foram integrados: são fontes planejadas e sua inclusão deverá ser comprovada quando executada.

**Testes mínimos de qualidade:**

- Validar `cod_ibge` como **texto de 7 dígitos**; confirmar cada valor na dimensão territorial.
- Validar unicidade no **grão de cada fato** (ex.: município × ano × faixa etária × sexo), não somente por município.
- Garantir contagens não negativas e tratar códigos de ausência separadamente de zeros válidos.
- Registrar fonte, data de extração, competência/ano e versão de arquivo, sem tratar Censo 2022 e Censo Escolar 2025 como medições do mesmo período.
- Garantir que `obs` não armazene nomes, CPF, endereço residencial ou informações de saúde individualizadas.
- Validar que filtro `uf=MG` só altere o **resultado da consulta**, e nunca reduza o número de UFs armazenadas.

## 5. Regras da Plataforma de Encontros

### 5.1. Cadastro realizado pelo próprio idoso ou por responsável

O usuário acessa a **página web** e envia o formulário. O backend identifica quem fez o preenchimento pelo token, não por um campo livre do formulário, e escreve `auditoria_campo` com origem `web`. O cadastro cria/atualiza `idoso` e, quando necessário, `vinculo_responsavel` com situação verificável. Um titular apto a decidir pode revogar o acesso do familiar; a autorização deve ter registro de data e finalidade.

### 5.2. Triagem, sugestão e aprovação de encontros

A escola/CRAS/biblioteca cria `pedido_escola`, indicando turma, saber e horário. O backend sugere idosos cuja habilidade, disponibilidade e distância sejam compatíveis **e que cumpram requisitos de triagem e certidão regular/válida** (simulada no MVP). A coordenação institucional aprova o pareamento. Os encontros ocorrem apenas em local institucional, com supervisão, autorização dos responsáveis legais pelas crianças e registro de presença.

### 5.3. Modelo preditivo

A regressão logística recebe variáveis sintéticas como distância, compatibilidade de agenda, coincidência de saber e histórico de presença. Ela retorna probabilidade de continuidade e fatores explicativos. Métricas (precisão, recall, ROC-AUC) serão calculadas em amostra sintética e **não** representam validação com pessoas reais. A decisão humana e os requisitos de segurança prevalecem.

## 6. Contrato da API — OpenAPI

O contrato completo fica em **`api/rede_saber_60_brasil_web_openapi.yaml`**. O YAML descreve as rotas, os esquemas JSON, os parâmetros, códigos HTTP, autenticação e papéis; não implementa endpoints.

### 6.1. Endpoints públicos e filtros

| Método | Endpoint | Uso |
|---|---|---|
| GET | `/obs/ufs` | Popular o filtro da página web com as UFs disponíveis |
| GET | `/obs/municipios?uf=MG&pagina=1&tamanho_pagina=100` | Listar municípios da UF, paginados; sem `uf`, lista nacional |
| GET | `/obs/resumo?uf=MG` | Indicadores agregados da UF; sem `uf`, resumo nacional |
| GET | `/obs/municipios/{cod_ibge}/indicadores` | Consultar indicadores de qualquer município brasileiro |
| GET | `/obs/prioridades?uf=MG&limite=20` | Ordenar oportunidades por município, com filtro opcional |

O filtro `uf` aceita qualquer sigla válida das 27 UFs; o exemplo `MG` atende ao trabalho de Minas Gerais sem limitar o armazenamento a esse estado. O contrato inclui paginação para o catálogo de municípios.

### 6.2. Endpoints restritos

Os recursos `/plat/idosos`, `/plat/idosos/{id_idoso}/vinculos`, `/plat/vinculos/{id_vinculo}/revogacao`, `/plat/consentimentos`, `/plat/criancas/{id_crianca}/autorizacoes`, `/plat/idosos/{id_idoso}/saberes`, `/plat/idosos/{id_idoso}/disponibilidades`, `/plat/idosos/{id_idoso}/certidoes/validacao-mock`, `/plat/pedidos`, `/plat/pedidos/{id_pedido}/sugestoes`, `/plat/pareamentos/{id_pareamento}/aprovacao`, `/plat/pareamentos/{id_pareamento}/encontros`, `/plat/encontros/{id_encontro}/presencas` e `/plat/pareamentos/{id_pareamento}/predicao` permanecem definidos no YAML.

Todos exigem token Bearer e verificação de **papel + vínculo com o registro** na API. O frontend React esconde telas conforme o perfil, mas **isso não substitui segurança no servidor**. O `canal` registrado pelo formulário é exclusivamente `web`.

## 7. LGPD e segurança

- **Público/restrito:** schemas separados, controle de permissões por papel e sem acesso SQL público ao esquema `plat`.
- **Autorização:** registrar consentimento/autorização, finalidade, versão de termo, autor da ação e data; revogar acesso efetivamente.
- **Crianças e dados de saúde:** dados sintéticos, minimização e acesso específico conforme os arts. 11 e 14 da LGPD. Na Entrega 5, o grupo deve justificar formalmente a base legal de cada tratamento.
- **CPF:** armazenar apenas identificadores derivados quando necessários para evitar duplicidade, com estratégia de hash determinístico seguro e segredo protegido; nunca versionar CPF real ou credenciais.
- **Aggregados de origem restrita:** o limiar de supressão preliminar de contagens inferiores a 10, definido na Entrega 2, **não garante sozinho anonimização**. Analisar cruzamentos que permitam reidentificação.
- **GitHub:** excluir `.env`, credenciais, tokens, documentos reais e dados individuais. A Entrega 3 não precisa de registros pessoais reais.

## 8. Testes e critérios de aceitação previstos

| Teste | Resultado esperado |
|---|---|
| `GET /obs/ufs` | Lista de UFs para seleção web |
| `GET /obs/municipios?uf=MG` | Só municípios de MG, por filtro, sem afetar o conteúdo nacional da Gold |
| `GET /obs/municipios?uf=SP` | Municípios de SP da mesma base nacional |
| `GET /obs/municipios` | Consulta nacional paginada |
| `GET /obs/resumo?uf=MG` | Indicadores de MG com fontes e anos de referência |
| `GET /obs/resumo` | Panorama do Brasil inteiro |
| `POST /plat/idosos` sem token | Resposta `401` |
| Coordenação sem vínculo tenta aprovar pareamento | Resposta `403` |
| Certidão mock irregular ou vencida | Pareamento bloqueado |
| Revogação de vínculo de responsável | Acesso cessado, auditoria preservada |
| Cadastro por formulário web | Grava autoria e `canal = web` |
| Publicação de agregado pequeno | Supressão e revisão de risco de identificação |
| Predição de continuidade | Métricas declaradas como **sintéticas** |

## 9. Planejamento para o MVP de 25/11

1. Identificar tabelas exatas do **SIDRA**, seus períodos, dimensões e parâmetros; baixar dados nacionais.
2. Identificar pacote **INEP**, ano de referência e dicionário; baixar e carregar dados nacionais.
3. Implementar pipeline **Bronze → Silver → Gold** sem filtragem destrutiva de UF.
4. Materializar `obs.dim_territorio`, `obs.dim_tempo`, `obs.fato_populacao` e `obs.fato_escola` e registrar qualidade/proveniência.
5. Implementar consultas da API públicas para `uf` opcional, municípios, resumo e prioridades; ligar ao **Observatório React**.
6. Construir na **mesma web** o formulário de cadastro por responsável e alguns fluxos restritos com dados inteiramente sintéticos, incluindo auditoria.
7. Simular as integrações restritas; implementar regras de triagem, aprovação e presença.
8. Treinar e avaliar o modelo explicável com amostra sintética; exibir saída identificada como simulação.
9. Revisar a divergência sobre ausência de aplicativo mobile com o professor, antes da avaliação.

## 10. Referências e limites

**Bases do grupo:** Entrega 1 — Diagnóstico (Brasil); Entrega 2 — Modelo de Dados; enunciado oficial `Atividade Rede Saber 60+`; HTML `Rede Saber 60+` fornecido como **exemplo**, não solução a copiar.

**Links de referência das fontes:**

- IBGE/SIDRA: https://apisidra.ibge.gov.br/ — https://sidra.ibge.gov.br/
- Códigos IBGE de municípios: https://www.ibge.gov.br/explica/codigos-dos-municipios.php
- INEP, Censo Escolar: https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-escolar
- MDS: https://aplicacoes.mds.gov.br/sagi/vis/data3/
- DATASUS: https://datasus.saude.gov.br/
- Especificação OpenAPI: https://spec.openapis.org/oas/v3.1.1.html
- LGPD: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm

**Estado real do trabalho:** diagramas, relatório e contrato documentados. A extração, transformação, API, bancos, telas e modelo preditivo são componentes propostos para desenvolvimento nas entregas seguintes; **não foram executados neste pacote**.
