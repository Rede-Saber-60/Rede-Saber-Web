# Publicação integrada — Rede Saber 60+

O FastAPI serve todas as páginas e a API no mesmo domínio. Não é necessário Vercel nem CORS. As rotas são absolutas em relação ao domínio, sem endereço localhost fixo no JavaScript.

| Rota | Finalidade |
| --- | --- |
| `/` | Início, contexto, arquitetura e fontes |
| `/observatorio` | Observatório público |
| `/observatorio.html` | Redirecionamento compatível |
| `/cadastro/` | Interface de cadastro |
| `/obs/municipios` | Lista territorial pública |
| `/plat/...` | API cadastral, com token |
| `/data/gold/municipios.csv` | CSV público já processado |
| `/geo/BR.geojson`, `/geo/MG.geojson` etc. | Malhas públicas preparadas no build |
| `/health` | Verificação de disponibilidade da Gold |
| `/docs` | Swagger do FastAPI |

## Antes de publicar

1. Copie os arquivos deste ZIP para o repositório do grupo (sem substituir a pasta `.git` e sem apagar arquivos não relacionados). A raiz do serviço precisa conter `app.py`, `inicio.html`, `render.yaml` e `requirements-web.txt`.
2. Confira que `data/gold/municipios.csv` e `data/gold/metadata.json` foram incluídos no commit. A regra de `.gitignore` foi ajustada. Se necessário: `git add -f data/gold/municipios.csv data/gold/metadata.json`.
3. Não envie `.env`, banco SQLite ou cadastros reais. O arquivo `resultados_rede_saber_60.zip` original pode continuar no projeto, mas não é necessário para executar a aplicação.
4. Suba uma branch de revisão, teste e combine o merge com o grupo.

## Render (Web Service Python)

Acesse https://dashboard.render.com/ e conecte o repositório GitHub. Escolha **New > Web Service**, selecione a branch a publicar e configure:

- Runtime: Python.
- Root Directory: deixe em branco se `app.py` está na raiz do repo; caso contrário, indique a subpasta que contém `app.py`.
- Build Command: `pip install -r requirements-web.txt && python scripts/baixar_malhas.py`
- Start Command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Instance Type: Free para demonstração.
- Environment: crie `REDE_TOKEN` com valor secreto forte; compartilhe somente com os apresentadores. Não use `demo-local-60` no serviço público.
- Health Check Path: `/health`.

Alternativamente, use **New > Blueprint** com o `render.yaml` na raiz do repositório. O Blueprint configura o serviço Free e gera o token automaticamente; consulte o valor na aba Environment do serviço.

O build baixa as malhas das fontes geográficas já usadas no Observatório. Se o download falhar, o build é interrompido em vez de publicar um serviço com mapas incompletos. Consulte os logs e tente novamente; não se deve inventar malhas. O notebook não roda no deploy: a Gold já está pronta. O mapa prioriza arquivos do próprio servidor e mantém o fallback da versão anterior para uso local.

## Teste de apresentação

Abra a URL `onrender.com` fornecida pelo Render. Teste o Início, Observatório, filtros BR/MG, retorno ao Início, cadastro e login com o token do ambiente. Faça um cadastro fictício, consulte proximidade, triagem e revogação. Confira `/health` e `/docs` se houver problema. Teste a partir da rede da faculdade antecipadamente: ela pode bloquear também o domínio de hospedagem.

## Plano B local

Em uma rede que permita downloads, execute `python scripts/baixar_malhas.py` antes de ir à faculdade. Os arquivos ficam em `data/geo/` (não são versionados por padrão). Para apenas Brasil e Minas Gerais, use `python scripts/baixar_malhas.py BR MG`. Leve a pasta com as malhas, a Gold e o ambiente Python com as dependências já instaladas. Rode `python app.py` e abra `http://127.0.0.1:8002`. Token local padrão: `demo-local-60`. Os links para fontes externas são referências e podem continuar bloqueados; não são necessários para a execução do sistema.

## Limites do ambiente hospedado

O plano Free pode hibernar por inatividade e o SQLite local pode ser perdido em reinícios/redeploys. Para persistência real, use um disco persistente de plano pago com `REDE_DB` apontando para o disco ou migre para PostgreSQL. O token compartilhado e o cadastro fictício não são autenticação de produção. Não use informações reais de pessoas. O serviço não foi publicado nesta entrega.

Documentação oficial: https://render.com/docs/deploy-fastapi e https://render.com/docs/free.
