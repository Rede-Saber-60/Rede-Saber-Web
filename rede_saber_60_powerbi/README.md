# Rede Saber 60+ — versão 0.7

Observatório com a Gold real e plataforma de cadastro fictício.

## Executar o sistema

Abra a pasta que contém `app.py` no terminal. Com Python 3.13 ou 3.14 instalado:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.\.venv\Scripts\python.exe app.py
```

Use `-3.14` caso seja sua versão instalada. Se o ambiente já existir com FastAPI e Uvicorn, execute apenas o último comando. Alternativamente, execute iniciar_back.bat.

Acesse **http://127.0.0.1:8002** (porta nova para evitar confusão com a versão anterior). Token local demonstrativo `demo-local-60` (em produção, configure REDE_TOKEN). Não utilize Live Server para o cadastro.

## Publicação

Consulte [DEPLOY.md](docs/DEPLOY.md). A aplicação serve início, Observatório, cadastro e API no mesmo domínio. Para mapas sem acesso externo pelo navegador, baixe as malhas antes de usar localmente: `python scripts/baixar_malhas.py` (ou `python scripts/baixar_malhas.py BR MG` para Brasil e Minas Gerais). No Render, a etapa de build baixa as malhas automaticamente.

## Demonstração

1. Entre no cadastro e clique em Preencher exemplo. Marque as duas confirmações fictícias e registre.
2. Repita: o segundo exemplo tem outro CPF, emitido pela API. Ou use Gerar CPF de teste ao preencher à mão.
3. Na lista de participantes, clique em Ver escolas próximas. Há três escolas fictícias em Belo Horizonte.
4. Na seção Escolas e proximidade, clique em Preencher escola de exemplo, registre e consulte novamente a proximidade.
5. Simule triagem e revogação. Não há autorização real de encontros nem pareamento por pedidos escolares.

## Arquitetura

- `notebooks/processamento_dados.ipynb`: coleta IBGE/INEP/MDS/CNES, Bronze/Silver/Gold e EDA. Rode no Colab somente se quiser regenerar os dados.
- `data/gold/municipios.csv`: Gold pública já preenchida; o HTML também contém uma cópia de reserva.
- `inicio.html`: contexto, arquitetura, fontes e navegação.
- `observatorio.html`: Observatório público, preservado da versão anterior.
- `app.py`: ponto de entrada simples do servidor local.
- `prototipo_cadastro/main.py`: API FastAPI, SQLite, validação de CPF, cadastro, consentimento e proximidade.
- `prototipo_cadastro/web/`: interface restrita.
- `prototipo_cadastro/restrito.sqlite3`: banco criado automaticamente na primeira execução, não incluído no ZIP. Não compartilhar.

## Limites

Somente dados fictícios, sem consulta à Receita e sem endereço residencial real. CPF armazenado como HMAC e dois dígitos finais; autenticação compartilhada demonstrativa. Coordenadas aproximadas; distâncias em linha reta, não rotas. As escolas iniciais são simuladas; novas coordenadas podem ser informadas manualmente. Sem busca automática de escolas reais. A contagem CNES necessita validação semântica. O modelo preditivo e o aplicativo móvel foram retirados do escopo definido pelo grupo; conferir com o professor.

Para manter cadastros anteriores, faça backup do banco SQLite antes de qualquer substituição e não copie bancos com dados reais. A versão nova pode começar com banco vazio.
