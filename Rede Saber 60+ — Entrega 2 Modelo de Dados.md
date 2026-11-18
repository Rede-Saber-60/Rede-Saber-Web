# Rede Saber 60+ — Entrega 2: Modelo de Dados

*Escopo: Brasil · Entrega de 11/11/2026 · Peso 20% · Conteúdo: fronteira público × restrito, modelo lógico (MER/DER) da Plataforma de Encontros, modelo estrela do Observatório e dicionário de dados*

## 1. Princípio de projeto: a fronteira público × restrito

O projeto tem **dois bancos lógicos** (dois esquemas, idealmente duas instâncias) sobre a mesma API:

|  | Observatório (público) | Plataforma de Encontros (restrita) |
| --- | --- | --- |
| Esquema | `obs` (modelo estrela) | `plat` (modelo relacional) |
| Dados | Abertos e agregados por município | Pessoais, sensíveis e de crianças (sintéticos no projeto) |
| Consumo | API pública de leitura (`/obs/...`) | API autenticada (`/plat/...`) com perfis |
| Acesso | Qualquer pessoa | gov.br + perfil (idoso, responsável, escola, coordenação) |

**Regras da fronteira:**

1. Não existe chave estrangeira entre `obs` e `plat`. A única tabela compartilhada é `municipio` (referência pública, código IBGE).
2. O fluxo é de mão única: dados abertos alimentam `obs`; `plat` nunca escreve em `obs` linha a linha.
3. Quando `plat` gera indicadores para o painel (por exemplo, "idosos cadastrados por município"), isso passa por uma **view de agregação** que só publica células com pelo menos 10 pessoas e nunca traz nome, CPF, endereço, data de nascimento nem saúde.
4. A API pública usa um usuário de banco com permissão apenas sobre `obs`.

## 2. Modelo lógico da Plataforma de Encontros (MER)

### 2.1 Entidades e atributos principais

| Entidade | Chave | Atributos principais | Observações |
| --- | --- | --- | --- |
| `usuario` | `id_usuario` | `id_govbr`, `cpf_hash`, `nome`, `email`, `telefone`, `perfil` | Quem acessa o sistema: idoso, familiar, cuidador, profissional do CRAS, coordenação, pais |
| `idoso` | `id_idoso` | `cpf_hash`, `nome`, `data_nascimento`, `cod_municipio`, `status_cadastro`, `autonomia_declarada`, `id_usuario_titular` | Pode existir sem conta própria (cadastrado por responsável) |
| `vinculo_responsavel` | `id_vinculo` | `id_idoso`, `id_usuario`, `tipo_vinculo`, `status`, `data_inicio`, `data_revogacao`, `revogado_por` | Modela filho, neto, cuidador, profissional do CRAS; o idoso lúcido revoga quando quiser |
| `saber` | `id_saber` | `nome`, `categoria` | Catálogo (histórias, culinária, música, ofícios, leitura, matemática...) |
| `idoso_saber` | `id_idoso`, `id_saber` | `nivel`, `descricao_livre` | Relação N:N |
| `disponibilidade` | `id_disp` | `id_idoso`, `dia_semana`, `hora_inicio`, `hora_fim`, `raio_km` | Horarios e distância que o idoso consegue percorrer |
| `triagem_saude` | `id_triagem` | `id_idoso`, `escore_ivcf20`, `data_avaliacao`, `origem`, `id_consentimento` | **Sensível** (art. 11); vem de CADSUS/e-SUS APS (mock) |
| `certidao_antecedentes` | `id_certidao` | `id_idoso`, `status`, `data_emissao`, `data_validade`, `hash_documento` | Obrigatória antes de qualquer contato com crianças; guarda o status, não o conteúdo |
| `instituicao` | `id_instituicao` | `tipo` (escola, CRAS, biblioteca), `codigo_inep`, `nome`, `cod_municipio`, `endereco`, `tempo_integral` | Local único permitido para encontros |
| `membro_instituicao` | `id_usuario`, `id_instituicao` | `papel` (coordenação, professor, técnico CRAS) | Define quem aprova pareamentos |
| `turma` | `id_turma` | `id_instituicao`, `etapa`, `serie`, `turno`, `qtd_alunos` | Unidade de atendimento; o programa trabalha com turmas, não com listas nominais de crianças |
| `crianca` | `id_crianca` | `id_turma`, `apelido`, `ano_nascimento`, `id_responsavel_legal` | **Dado de criança** (art. 14); mínimo necessário, sem CPF |
| `autorizacao_responsavel` | `id_autorizacao` | `id_crianca`, `id_responsavel_legal`, `escopo`, `data`, `status`, `id_consentimento` | Autorização dos pais para a participação da criança |
| `pedido_escola` | `id_pedido` | `id_instituicao`, `id_turma`, `id_saber`, `descricao`, `janela_horaria`, `status`, `data_publicacao` | O que a escola precisa |
| `pareamento` | `id_pareamento` | `id_pedido`, `id_idoso`, `escore_compatibilidade`, `status`, `aprovado_por`, `data_aprovacao` | Plataforma sugere; **coordenação da escola aprova** |
| `encontro` | `id_encontro` | `id_pareamento`, `id_instituicao`, `data_hora`, `status` | Sempre em espaço institucional |
| `presenca` | `id_presenca` | `id_encontro`, `id_idoso`, `presente`, `registrado_por`, `hora_registro` | Registro de presença exigido na avaliação |
| `predicao_continuidade` | `id_predicao` | `id_pareamento`, `probabilidade`, `versao_modelo`, `fatores_json`, `data_calculo` | Saída do modelo explicável (probabilidade de o par continuar ativo) |
| `consentimento` | `id_consentimento` | `id_titular`, `tipo_titular`, `finalidade`, `base_legal`, `versao_termo`, `data_concessao`, `data_revogacao`, `canal` | Concessão e revogação rastreáveis |
| `auditoria_campo` | `id_log` | `tabela`, `id_registro`, `campo`, `id_usuario_autor`, `canal` (app ou web), `data_hora` | Registra quem preencheu cada campo e por qual canal |
| `municipio` | `cod_ibge` | `nome`, `uf`, `regiao` | Referência pública compartilhada com `obs` |

### 2.2 Relacionamentos e cardinalidades

| Relacionamento | Cardinalidade | Regra de negócio |
| --- | --- | --- |
| `idoso` — `vinculo_responsavel` — `usuario` | 1:N e N:1 | Um idoso pode ter vários responsáveis; um usuário pode responder por vários idosos. O vínculo é ativo ou revogado, nunca apagado. |
| `idoso` — `idoso_saber` — `saber` | N:N | Saberes declarados na triagem |
| `idoso` — `disponibilidade` | 1:N | Várias janelas por semana |
| `idoso` — `triagem_saude` | 1:N | Histórico de avaliações; exige consentimento |
| `idoso` — `certidao_antecedentes` | 1:N | Só é elegível a pareamento com certidão regular e dentro da validade |
| `instituicao` — `turma` | 1:N |  |
| `turma` — `crianca` | 1:N |  |
| `crianca` — `autorizacao_responsavel` | 1:N | Sem autorização ativa, a criança não participa |
| `instituicao` — `pedido_escola` | 1:N |  |
| `pedido_escola` — `pareamento` — `idoso` | N:N (resolvida pela tabela `pareamento`) | Um pedido recebe várias sugestões; um idoso pode atender vários pedidos |
| `pareamento` — `encontro` | 1:N | Um par gera encontros recorrentes |
| `encontro` — `presenca` | 1:N |  |
| `pareamento` — `predicao_continuidade` | 1:N | Uma predição por versão de modelo |
| `consentimento` — (`triagem_saude`, `autorizacao_responsavel`, `vinculo_responsavel`) | 1:N | Cada tratamento sensível aponta para o consentimento que o legitima |
| `idoso`, `instituicao` — `municipio` | N:1 | Única ligação com o mundo público |

### 2.3 Regras de integridade importantes

- **Elegibilidade:** `pareamento` só pode ser criado se o idoso tem certidão regular e válida e vínculo de consentimento ativo.
- **Aprovação:** `pareamento.status` só vira "aprovado" por usuário com papel de coordenação em `membro_instituicao` da escola do pedido.
- **Local do encontro:** `encontro.id_instituicao` é obrigatório e do tipo escola, CRAS ou biblioteca.
- **Revogação:** quando `vinculo_responsavel.status` vira "revogado", o responsável perde acesso imediatamente, mas o histórico em `auditoria_campo` permanece.
- **Mesmo comportamento nos dois canais:** app e web gravam `canal` em `auditoria_campo`, mas as regras vivem na API, não no cliente.

## 3. Modelo estrela do Observatório

O Observatório usa uma **constelação de fatos** que compartilham dimensões conformadas (principalmente município e tempo). Todas as medidas vêm de fontes abertas e agregadas.

### 3.1 Tabelas fato

| Fato | Grão | Medidas | Fonte |
| --- | --- | --- | --- |
| `fato_populacao` | município × ano × faixa etária × sexo | `populacao`, `domicilios_unipessoais_idosos` | IBGE, Censo 2022 (SIDRA) |
| `fato_escola` | município × ano × dependência × etapa | `qtd_escolas`, `matriculas`, `matriculas_tempo_integral`, `ideb` | INEP |
| `fato_vulnerabilidade` | município × mês | `familias_cadunico`, `pessoas_cadunico`, `qtd_cras` | MDS (CadÚnico agregado e Censo SUAS) |
| `fato_previdencia` | município × mês | `qtd_aposentadorias`, `valor_medio_beneficio` | INSS |
| `fato_saude_estrutura` | município × mês | `qtd_ubs`, `qtd_equipes_saude` | DATASUS (CNES) |
| `fato_idhm` | município × ano | `idhm`, `idhm_educacao`, `idhm_longevidade`, `idhm_renda` | Atlas Brasil |

### 3.2 Dimensões

| Dimensão | Atributos | Hierarquia |
| --- | --- | --- |
| `dim_territorio` | `sk_territorio`, `cod_ibge`, `municipio`, `uf`, `regiao`, `faixa_porte` | município → UF → região → país |
| `dim_tempo` | `sk_tempo`, `data`, `mes`, `trimestre`, `ano` | mês → trimestre → ano |
| `dim_faixa_etaria` | `sk_faixa`, `faixa`, `eh_60_mais`, `eh_65_mais` | faixa → grupo (criança, adulto, idoso) |
| `dim_sexo` | `sk_sexo`, `descricao` | — |
| `dim_dependencia` | `sk_dependencia`, `descricao` (federal, estadual, municipal, privada) | — |
| `dim_etapa_ensino` | `sk_etapa`, `descricao` (infantil, fundamental, médio...) | etapa → nível |

### 3.3 Indicadores derivados (camada de consumo)

A view `vw_indicador_municipio` junta os fatos por município e calcula, por exemplo:

- **Índice de envelhecimento** = população 65+ ÷ população 0 a 14 × 100.
- **Proporção de idosos que moram sozinhos** = domicílios unipessoais de 60+ ÷ população 60+.
- **Cobertura de tempo integral** = matrículas em tempo integral ÷ matrículas totais.
- **Pressão sobre o CRAS** = famílias no CadÚnico ÷ CRAS.
- **Índice de oportunidade** (a ser calibrado): combina muitos idosos, muitas crianças vulneráveis e escolas com tempo integral, para indicar onde começar a busca.

Esses indicadores são consumidos pelo painel via API pública, sem nenhuma informação individual.

## 4. Dicionário de dados

**Legenda de classificação:** *Público* (dado aberto ou agregado); *Pessoal* (identifica pessoa natural, LGPD art. 5º, I); *Sensível* (LGPD art. 11, aqui dados de saúde); *Criança* (LGPD art. 14, tratamento no melhor interesse da criança); *Técnico* (controle do sistema, sem informação de pessoa).

### 4.1 Plataforma de Encontros (`plat`)

| Tabela | Campo | Tipo | Classificação |
| --- | --- | --- | --- |
| `usuario` | `id_usuario` | UUID | Técnico |
| `usuario` | `id_govbr` | texto | Pessoal |
| `usuario` | `cpf_hash` | hash SHA-256 com sal | Pessoal |
| `usuario` | `nome` | texto | Pessoal |
| `usuario` | `email`, `telefone` | texto | Pessoal |
| `usuario` | `perfil` | enum | Técnico |
| `idoso` | `id_idoso` | UUID | Técnico |
| `idoso` | `cpf_hash` | hash | Pessoal |
| `idoso` | `nome` | texto | Pessoal |
| `idoso` | `data_nascimento` | data | Pessoal |
| `idoso` | `cod_municipio` | inteiro (IBGE) | Público (referência), mas associado a pessoa vira Pessoal |
| `idoso` | `autonomia_declarada` | enum (autônomo, apoiado) | Sensível (pode revelar condição de saúde) |
| `idoso` | `status_cadastro` | enum | Técnico |
| `vinculo_responsavel` | `tipo_vinculo` | enum | Pessoal |
| `vinculo_responsavel` | `status`, `data_inicio`, `data_revogacao` | enum, datas | Técnico |
| `vinculo_responsavel` | `revogado_por` | UUID | Técnico |
| `saber` | `nome`, `categoria` | texto | Público |
| `idoso_saber` | `nivel`, `descricao_livre` | enum, texto | Pessoal |
| `disponibilidade` | `dia_semana`, `hora_inicio`, `hora_fim`, `raio_km` | enum, hora, número | Pessoal |
| `triagem_saude` | `escore_ivcf20` | inteiro | Sensível |
| `triagem_saude` | `data_avaliacao`, `origem` | data, texto | Sensível |
| `certidao_antecedentes` | `status`, `data_emissao`, `data_validade` | enum, datas | Pessoal |
| `certidao_antecedentes` | `hash_documento` | hash | Pessoal |
| `instituicao` | `tipo`, `codigo_inep`, `nome`, `endereco`, `tempo_integral` | texto, bool | Público (instituição) |
| `membro_instituicao` | `papel` | enum | Técnico |
| `turma` | `etapa`, `serie`, `turno`, `qtd_alunos` | texto, inteiro | Público agregado |
| `crianca` | `apelido` | texto | Criança |
| `crianca` | `ano_nascimento` | inteiro | Criança |
| `crianca` | `id_responsavel_legal` | UUID | Criança |
| `autorizacao_responsavel` | `escopo`, `data`, `status` | texto, data, enum | Criança |
| `pedido_escola` | `descricao`, `janela_horaria`, `status` | texto, enum | Público interno (sem dado pessoal) |
| `pareamento` | `escore_compatibilidade`, `status`, `data_aprovacao` | decimal, enum, data | Pessoal |
| `pareamento` | `aprovado_por` | UUID | Técnico |
| `encontro` | `data_hora`, `status` | timestamp, enum | Pessoal (liga idoso a turma) |
| `presenca` | `presente`, `hora_registro`, `registrado_por` | bool, hora, UUID | Pessoal |
| `predicao_continuidade` | `probabilidade` | decimal 0 a 1 | Pessoal (inferência sobre o par) |
| `predicao_continuidade` | `fatores_json`, `versao_modelo` | JSON, texto | Técnico |
| `consentimento` | `finalidade`, `base_legal`, `versao_termo` | texto | Técnico |
| `consentimento` | `id_titular`, `data_concessao`, `data_revogacao`, `canal` | UUID, datas, enum | Pessoal |
| `auditoria_campo` | `tabela`, `campo`, `id_usuario_autor`, `canal`, `data_hora` | texto, UUID, enum, timestamp | Pessoal |
| `municipio` | `cod_ibge`, `nome`, `uf`, `regiao` | inteiro, texto | Público |

### 4.2 Observatório (`obs`)

Todos os campos das tabelas do modelo estrela são **Público**, pois vêm de dados abertos ou de agregações com supressão de células pequenas. Os principais campos e tipos:

| Tabela | Campo | Tipo | Classificação |
| --- | --- | --- | --- |
| `dim_territorio` | `cod_ibge`, `municipio`, `uf`, `regiao`, `faixa_porte` | inteiro, texto | Público |
| `dim_tempo` | `data`, `mes`, `trimestre`, `ano` | data, inteiro | Público |
| `dim_faixa_etaria` | `faixa`, `eh_60_mais`, `eh_65_mais` | texto, bool | Público |
| `fato_populacao` | `populacao`, `domicilios_unipessoais_idosos` | inteiro | Público |
| `fato_escola` | `qtd_escolas`, `matriculas`, `matriculas_tempo_integral` | inteiro | Público |
| `fato_escola` | `ideb` | decimal | Público |
| `fato_vulnerabilidade` | `familias_cadunico`, `pessoas_cadunico`, `qtd_cras` | inteiro | Público |
| `fato_previdencia` | `qtd_aposentadorias`, `valor_medio_beneficio` | inteiro, decimal | Público |
| `fato_saude_estrutura` | `qtd_ubs`, `qtd_equipes_saude` | inteiro | Público |
| `fato_idhm` | `idhm`, `idhm_educacao`, `idhm_longevidade`, `idhm_renda` | decimal | Público |

## 5. Decisões de modelagem justificadas

1. **CPF só como hash.** O CPF serve para evitar duplicidade; guardar apenas o hash com sal reduz o dano em vazamento.
2. **Turma em vez de lista nominal de crianças.** O programa atende turmas; `crianca` guarda o mínimo (apelido, ano de nascimento e responsável legal) apenas para registrar a autorização dos pais.
3. **Vínculo como entidade com estado.** Revogar acesso do familiar é mudar o status do vínculo, o que preserva o histórico para auditoria.
4. **Auditoria por campo.** Atende ao critério "registro de quem preencheu cada campo" e prova que app e web seguem as mesmas regras.
5. **Saúde separada.** `triagem_saude` fica em tabela própria, com consentimento obrigatório e acesso mais restrito, para facilitar o tratamento de dado sensível (art. 11).
6. **Estrela com dimensões conformadas.** Município e tempo são comuns a todos os fatos, o que permite cruzar idosos, escolas e vulnerabilidade na mesma consulta.
