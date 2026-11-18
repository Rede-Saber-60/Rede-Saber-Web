# Rede Saber 60+ — Entrega 1: Diagnóstico (Brasil)

*Escopo: Brasil inteiro (27 UFs e 5.570 municípios) · Entrega de 11/11/2026 · Peso 10%*

## 1. O problema em números

O Brasil envelhece rápido, e isso cria uma oportunidade: há uma população idosa grande, com tempo e saberes, e uma rede de escolas, CRAS e bibliotecas que precisa de adultos para ensinar e inspirar crianças. Os números abaixo sustentam essa tese.

### 1.1 Envelhecimento (Censo 2022, IBGE)

| Indicador | Valor | Comparação |
| --- | --- | --- |
| População total | 203.080.756 | — |
| Pessoas com 60 anos ou mais | 32.113.490 (15,8%) | +56,0% em relação a 2010 |
| Pessoas com 65 anos ou mais | 22.169.101 (10,9%) | 14.081.477 (7,4%) em 2010; +57,4% |
| Crianças de 0 a 14 anos | 40.129.261 (19,8%) | 45.932.294 (24,1%) em 2010 |
| Índice de envelhecimento (65+) | 55,2 | 30,7 em 2010 |
| Índice de envelhecimento (60+) | 80,0 | 44,8 em 2010 |
| Idade mediana | 35 anos | 29 anos em 2010 |

**Desigualdade regional.** O índice de envelhecimento do Sudeste (67,8) é o mais alto do país e o do Norte (27,6) é o mais baixo. A proporção de 65+ é de 12,2% no Sudeste, 12,1% no Sul e 7,0% no Norte. Entre os estados, RS, RJ (13,1%) e MG (12,4%) têm a maior parcela de idosos. Nos municípios, o índice vai de 277,14 (Coqueiro Baixo, RS) a 5,40 (Uiramutã, RR). Essa dispersão é o argumento central para um Observatório: a pergunta "onde procurar idosos?" tem respostas muito diferentes por território.

### 1.2 Idosos que moram sozinhos

- Entre os responsáveis por domicílios com 60+ anos, 28,7% vivem em domicílios unipessoais (IBGE, Composição domiciliar, Censo 2022). É a maior proporção entre as faixas etárias.
- Reportagens com base no Censo falam em cerca de 5,7 milhões de idosos morando sozinhos. Este número é secundário e deve ser recalculado na tabela SIDRA correspondente antes de aparecer no painel.
- Leitura para o projeto: esses idosos têm mais tempo disponível, mas também maior risco de isolamento. O programa pode ser, ao mesmo tempo, vínculo social para o idoso e apoio pedagógico para a escola.

### 1.3 Escolas e crianças (Censo Escolar 2025, INEP)

| Indicador | Valor |
| --- | --- |
| Escolas de educação básica (públicas e privadas) | 178,76 mil |
| Matrículas na educação básica | 46.018.380 (queda de 2,29% frente a 2024) |
| Matrículas em tempo integral | 10,1 milhões |
| Tempo integral na rede pública | 25,8% das matrículas (15,1% em 2021), ou 8,8 milhões de estudantes |
| Ensino fundamental | 25,8 milhões de matrículas |

Escolas em tempo integral são o ambiente mais natural para encontros com idosos, porque têm horário e atividades complementares onde a contação de histórias e oficinas cabem.

### 1.4 Vulnerabilidade e rede socioassistencial (MDS)

| Indicador | Valor |
| --- | --- |
| Famílias no Cadastro Único | mais de 41,1 milhões |
| Pessoas no Cadastro Único | 94,6 milhões (cerca de 43% da população) |
| CRAS no país | cerca de 8,5 mil (estimativa; ver nota abaixo) |

*Nota sobre os CRAS:* o Censo SUAS 2023 aponta que o Nordeste concentra 31,7% dos CRAS, cerca de 2,7 mil unidades; extrapolando, o total nacional fica perto de 8,5 mil. Esse total deve ser confirmado diretamente na base do Censo SUAS antes da entrega final.

## 2. O que os números significam para o projeto

1. **Oferta grande e crescente.** São 32 milhões de pessoas com 60+ anos, e o grupo cresce cerca de 1 milhão por ano.
2. **Demanda concentrada em territórios específicos.** Crianças vulneráveis (CadÚnico) e escolas em tempo integral não estão distribuídas como os idosos. O Observatório existe para cruzar essas camadas por município.
3. **Lacuna de informação.** Nenhuma das fontes abertas cruza idoso, escola e vulnerabilidade na mesma visão. Esse cruzamento é o produto público do projeto.
4. **Risco de escala.** Com 5.570 municípios, a plataforma precisa nascer com identificadores padronizados (código IBGE de município, código INEP de escola) para que as bases conversem.

## 3. Fontes de dados

### 3.1 Fontes abertas (alimentam o Observatório)

| Fonte | O que traz | Acesso / link | Formato | Frequência |
| --- | --- | --- | --- | --- |
| IBGE, Censo 2022 (API SIDRA) | Idosos por idade, sexo e município; domicílios unipessoais | https://apisidra.ibge.gov.br · https://sidra.ibge.gov.br | API REST (JSON) | Decenal (Censo); atualizações por apuração |
| INEP, Censo Escolar e IDEB | Escolas, matrículas, tempo integral, desempenho | https://www.gov.br/inep (Dados abertos) | Microdados CSV e sinopses XLSX | Anual (Censo Escolar); bienal (IDEB) |
| MDS, CadÚnico (agregado) e Censo SUAS | Famílias vulneráveis por município; CRAS e serviços | https://aplicacoes.mds.gov.br/sagi/vis/data3/ (VIS DATA) · portal de dados abertos do MDS | CSV, API e painéis | Mensal (CadÚnico); anual (Censo SUAS) |
| INSS, Boletim Estatístico da Previdência | Aposentadorias e benefícios por município | https://www.gov.br/previdencia (Dados abertos) | CSV e XLS | Mensal (boletim); anual (AEPS) |
| DATASUS, CNES | UBS e equipes de saúde por município | https://datasus.saude.gov.br (transferência de arquivos); biblioteca PySUS | Arquivos .dbc (FTP), lidos via PySUS | Mensal |
| Atlas Brasil (PNUD/IPEA/FJP) | IDHM por município | https://www.atlasbrasil.org.br | CSV e XLSX | Segue o Censo (verificar a edição mais recente) |

*Observação:* os links acima são os portais oficiais de cada fonte. Os endereços exatos de cada conjunto de dados serão fixados na Entrega 4 (pipeline).

### 3.2 Fontes restritas (simuladas com mock)

| Fonte | O que traria | Como será simulada |
| --- | --- | --- |
| Login gov.br | Identidade de idosos, familiares e profissionais | Mock de OAuth2/OpenID Connect com usuários sintéticos |
| Validação de CPF | Evitar cadastro duplicado | Serviço mock que valida dígito verificador e devolve "já cadastrado" por hash |
| Certidão de antecedentes | Proteção da criança antes de qualquer contato | Mock que devolve status (regular, pendente, irregular) e validade |
| CADSUS e e-SUS APS | Saúde do idoso (IVCF-20), com consentimento | Mock com recursos HL7 FHIR (Patient, RelatedPerson, Consent) e dados sintéticos |

Todos os dados pessoais do projeto serão **sintéticos** (Faker ou SDV). Nenhum dado real de pessoa entra no repositório.

### 3.3 Proposta para o MVP (Entrega 4)

As duas fontes reais do pipeline podem ser **IBGE/SIDRA** (idosos por município) e **INEP** (escolas e tempo integral), porque ambas têm código de município ou escola padronizado e acesso por API ou CSV simples. As demais entram como dimensões adicionais do Observatório.

## 4. Pontos a confirmar antes da entrega final

- Total nacional de CRAS (Censo SUAS, edição mais recente).
- Número de idosos que moram sozinhos, calculado direto na tabela SIDRA, e não via reportagem.
- Edição vigente do IDHM no Atlas Brasil.
- Data de referência dos números do CadÚnico (o dado citado vem do Plano de Apoio Técnico do MDS para 2025-2026).

## 5. Fontes consultadas

- IBGE, Censo Demográfico 2022, "População por idade e sexo: pessoas de 60 anos ou mais" (https://biblioteca.ibge.gov.br/visualizacao/livros/liv102038.pdf).
- IBGE, Agência de Notícias, "Censo 2022: número de pessoas com 65 anos ou mais cresceu 57,4% em 12 anos" (agenciadenoticias.ibge.gov.br).
- IBGE, Composição domiciliar, Censo 2022, divulgada em out/2024 (via Agência Gov: https://agenciagov.ebc.com.br/noticias/202410/censo-2022-em-12-anos-proporcao-de-mulheres-responsaveis-por-domicilios-avanca-e-se-equipara-a-de-homens).
- INEP, Censo Escolar 2025 (via Agência Gov: https://agenciagov.ebc.com.br/noticias/202608/conheca-o-perfil-dos-46-milhoes-de-estudantes-da-educacao-basica-no-dia-do-estudante; nota técnica da Fundação Telefônica Vivo: https://www.fundacaotelefonicavivo.org.br/wp-content/uploads/2026/02/notatecnicacensoescolar2025-1.pdf).
- MDS, Plano de Apoio Técnico e Monitoramento da Gestão do Cadastro Único, biênio 2025-2026 (https://www.gov.br/mds/pt-br/acoes-e-programas/cadastro-unico/publicacoes/guias-e-manuais/planodeapoiotcnicoemonitoramentodagestodocadastronico.pdf).
- Censo SUAS 2023, distribuição de CRAS por região (via Brasil 61: https://brasil61.com/noticias/tag/assistencia-social).
