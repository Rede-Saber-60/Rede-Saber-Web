from pathlib import Path
from contextlib import contextmanager
from functools import lru_cache
import csv, os, secrets, sqlite3, math, re, hmac, hashlib
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, ConfigDict

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.getenv('REDE_DB', str(ROOT/'prototipo_cadastro'/'restrito.sqlite3')))
TOKEN = os.getenv('REDE_TOKEN') or 'demo-local-60'
if os.getenv('RENDER') and TOKEN == 'demo-local-60':
    raise RuntimeError('Configure REDE_TOKEN no Render antes de iniciar.')
DB.parent.mkdir(parents=True, exist_ok=True)
PUBLIC_GOLD = ROOT/'data'/'gold'/'municipios.csv'
VERSAO = '0.7.0'
app = FastAPI(title='Rede Saber 60+ | Plataforma integrada', version=VERSAO)

@contextmanager
def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()

with db() as con:
    con.executescript('''
    CREATE TABLE IF NOT EXISTS idosos(
      id INTEGER PRIMARY KEY, nome TEXT NOT NULL, idade INTEGER NOT NULL,
      responsavel TEXT NOT NULL, vinculo TEXT NOT NULL, municipio TEXT NOT NULL,
      saber TEXT NOT NULL, horario TEXT NOT NULL, distancia REAL NOT NULL,
      consentimento INTEGER NOT NULL, certidao INTEGER DEFAULT 0,
      criado_em TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS escolas_referencia(id INTEGER PRIMARY KEY, nome TEXT NOT NULL, cod_ibge TEXT NOT NULL, latitude REAL NOT NULL, longitude REAL NOT NULL, origem TEXT NOT NULL, fonte TEXT NOT NULL DEFAULT '', UNIQUE(nome,cod_ibge));
    CREATE TABLE IF NOT EXISTS configuracao(chave TEXT PRIMARY KEY, valor TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS auditoria(id INTEGER PRIMARY KEY, idoso_id INTEGER,
      acao TEXT, ator TEXT, momento TEXT DEFAULT CURRENT_TIMESTAMP);
    ''')
    # Compatibilidade com os cadastros demonstrativos das versões anteriores.
    colunas = {r['name'] for r in con.execute('PRAGMA table_info(idosos)')}
    for nome, tipo in [('cod_ibge','TEXT'),('uf','TEXT'),('observacoes','TEXT'),('cpf_hash','TEXT'),('cpf_final','TEXT'),('bairro','TEXT'),('latitude','REAL'),('longitude','REAL'),('triagem','TEXT NOT NULL DEFAULT \'pendente\'')]:
        if nome not in colunas:
            con.execute(f'ALTER TABLE idosos ADD COLUMN {nome} {tipo}')
    con.execute('CREATE UNIQUE INDEX IF NOT EXISTS idosos_cpf_unico ON idosos(cpf_hash) WHERE cpf_hash IS NOT NULL')
    con.execute('INSERT OR IGNORE INTO configuracao VALUES (?,?)', ('chave_cpf',secrets.token_hex(32)))
    exemplos=[('Escola Horizonte (fictícia)','3106200',-19.918,-43.942,'simulada','Cenário de demonstração'),('Escola Girassol (fictícia)','3106200',-19.947,-43.956,'simulada','Cenário de demonstração'),('Escola Amanhã (fictícia)','3106200',-19.99,-43.98,'simulada','Cenário de demonstração')]
    con.executemany('INSERT OR IGNORE INTO escolas_referencia(nome,cod_ibge,latitude,longitude,origem,fonte) VALUES (?,?,?,?,?,?)',exemplos)


def auth(authorization: str = Header(default='')):
    if not secrets.compare_digest(authorization, 'Bearer '+TOKEN):
        raise HTTPException(401, 'Token demonstrativo inválido.')

@lru_cache(maxsize=2)
def territorios(_versao):
    with PUBLIC_GOLD.open(encoding='utf-8-sig', newline='') as f:
        return {r['cod_ibge']: {'cod_ibge':r['cod_ibge'], 'municipio':r['municipio'], 'uf':r['uf']} for r in csv.DictReader(f)}

def municipios():
    if not PUBLIC_GOLD.is_file():
        raise HTTPException(503, 'A base territorial pública não está disponível.')
    return territorios(PUBLIC_GOLD.stat().st_mtime_ns)

@app.exception_handler(RequestValidationError)
async def erro_validacao(request,exc):
    return JSONResponse(status_code=422,content={'detail':[{'loc':list(e['loc']),'msg':e['msg']} for e in exc.errors()]})

@app.get('/obs/municipios')
def lista_municipios():
    return sorted(municipios().values(), key=lambda x:(x['uf'],x['municipio']))

class Idoso(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nome: str = Field(min_length=2,max_length=100)
    idade: int = Field(ge=60,le=120)
    cpf: str = Field(min_length=11,max_length=14)
    bairro: str = Field(min_length=2,max_length=100)
    latitude: float = Field(ge=-90,le=90,allow_inf_nan=False)
    longitude: float = Field(ge=-180,le=180,allow_inf_nan=False)
    responsavel: str = Field(min_length=2,max_length=100)
    vinculo: str = Field(min_length=2,max_length=50)
    cod_ibge: str = Field(pattern=r'^\d{7}$')
    saber: str = Field(min_length=2,max_length=160)
    horario: str = Field(min_length=2,max_length=100)
    distancia: float = Field(ge=0,le=100,allow_inf_nan=False)
    observacoes: str = Field(default='',max_length=400)
    consentimento: bool
    dados_ficticios: bool

class EscolaReferencia(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nome: str = Field(min_length=2,max_length=150)
    cod_ibge: str = Field(pattern=r'^\d{7}$')
    latitude: float = Field(ge=-90,le=90,allow_inf_nan=False)
    longitude: float = Field(ge=-180,le=180,allow_inf_nan=False)
    origem: str = Field(pattern=r'^(simulada|publica)$')
    fonte: str = Field(min_length=2,max_length=300)


def cpf_valido(cpf):
    if not re.fullmatch(r'\d{11}|\d{3}\.\d{3}\.\d{3}-\d{2}',cpf):
        return None
    digitos=re.sub(r'\D','',cpf)
    if len(set(digitos))==1:
        return None
    for i in (9,10):
        soma=sum(int(digitos[j])*(i+1-j) for j in range(i))
        resto=soma%11
        if int(digitos[i]) != (0 if resto<2 else 11-resto):
            return None
    return digitos


def distancia_km(lat1,lon1,lat2,lon2):
    a,b,c,d=map(math.radians,(lat1,lon1,lat2,lon2))
    h=math.sin((c-a)/2)**2+math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return 6371.0088*2*math.asin(math.sqrt(min(1,max(0,h))))

class Triagem(BaseModel):
    certidao_simulada: bool
    disponibilidade_conferida: bool
    saberes_conferidos: bool


def registro(con, id):
    row = con.execute('SELECT * FROM idosos WHERE id=?',(id,)).fetchone()
    if row is None:
        raise HTTPException(404, 'Cadastro não encontrado.')
    return row

def status(row):
    if not row['consentimento']:
        return 'revogado'
    return 'triado' if row['triagem']=='concluida' and row['certidao'] else 'pendente'

def apresentar(row):
    result = dict(row)
    result['status'] = status(row)
    result.pop('cpf_hash',None)
    final=result.pop('cpf_final',None)
    result['cpf_mascarado']='***.***.***-'+final if final else None
    # Coordenadas do participante nunca são devolvidas pela lista de cadastros.
    result['tem_referencia']=result.pop('latitude',None) is not None
    result.pop('longitude',None)
    # Retirar identificação da lista após a revogação; histórico retido somente para a simulação.
    if result['status']=='revogado':
        for k in ('nome','responsavel','idade','vinculo','municipio','cod_ibge','uf','saber','horario','distancia','observacoes','cpf_mascarado','bairro','tem_referencia'):
            result[k] = None
    return result

@app.get('/plat/sessao', dependencies=[Depends(auth)])
def sessao():
    return {'modo':'demonstracao','versao':VERSAO}

@app.get('/plat/cpf-teste', dependencies=[Depends(auth)])
def novo_cpf_teste():
    # Identificador sintético com dígitos verificadores; não consultar a Receita.
    with db() as con:
        chave = con.execute("SELECT valor FROM configuracao WHERE chave='chave_cpf'").fetchone()[0]
        for _ in range(100):
            digitos = [int(x) for x in f'{secrets.randbelow(999999)+1:09d}']
            for tamanho in (9,10):
                resto = sum(d*(tamanho+1-i) for i,d in enumerate(digitos)) % 11
                digitos.append(0 if resto<2 else 11-resto)
            cpf = ''.join(map(str,digitos))
            digest = hmac.new(bytes.fromhex(chave),cpf.encode(),hashlib.sha256).hexdigest()
            if not con.execute('SELECT 1 FROM idosos WHERE cpf_hash=?',(digest,)).fetchone():
                return {'cpf': f'{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}'}
    raise HTTPException(503,'Não foi possível gerar um CPF de teste. Tente novamente.')

@app.post('/plat/idosos',dependencies=[Depends(auth)],status_code=201)
def cadastro(item: Idoso):
    if not item.dados_ficticios or not item.consentimento:
        raise HTTPException(400, 'A demonstração exige dados fictícios e consentimento simulado.')
    if item.vinculo not in ('Próprio idoso','Filho(a)','Neto(a)','Cuidador(a)','Outro familiar','Profissional do CRAS'):
        raise HTTPException(400,'Vínculo inválido.')
    local = municipios().get(item.cod_ibge)
    if local is None:
        raise HTTPException(400,'Município inválido.')
    cpf=cpf_valido(item.cpf)
    if cpf is None:
        raise HTTPException(400,'CPF de teste inválido: confira os dígitos verificadores.')
    responsavel = item.nome if item.vinculo=='Próprio idoso' else item.responsavel
    with db() as con:
        chave=con.execute('SELECT valor FROM configuracao WHERE chave=?',('chave_cpf',)).fetchone()[0]
        cpf_hash=hmac.new(bytes.fromhex(chave),cpf.encode(),hashlib.sha256).hexdigest()
        if con.execute('SELECT 1 FROM idosos WHERE cpf_hash=?',(cpf_hash,)).fetchone():
            raise HTTPException(409,'Este CPF de teste já está cadastrado.')
        try:
            cur = con.execute('''INSERT INTO idosos(nome,idade,responsavel,vinculo,municipio,saber,horario,distancia,consentimento,cod_ibge,uf,observacoes,cpf_hash,cpf_final,bairro,latitude,longitude)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (item.nome,item.idade,responsavel,item.vinculo,local['municipio'],item.saber,item.horario,item.distancia,1,item.cod_ibge,local['uf'],item.observacoes,cpf_hash,cpf[-2:],item.bairro,round(item.latitude,2),round(item.longitude,2)))
        except sqlite3.IntegrityError as exc:
            if 'cpf_hash' in str(exc):
                raise HTTPException(409,'CPF de teste já cadastrado. Gere outro CPF.') from exc
            raise HTTPException(409,'O banco existente não aceitou o cadastro. Confira a versão do banco.') from exc
        id = cur.lastrowid
        con.execute('INSERT INTO auditoria(idoso_id,acao,ator) VALUES (?,?,?)',(id,'Cadastro e autorização simulada','Responsável demonstrativo'))
        return {'id':id,'status':'pendente'}

@app.get('/plat/idosos',dependencies=[Depends(auth)])
def idosos():
    with db() as con:
        return [apresentar(r) for r in con.execute('SELECT * FROM idosos ORDER BY id DESC')]

@app.get('/plat/idosos/{id}/historico',dependencies=[Depends(auth)])
def historico(id:int):
    with db() as con:
        registro(con,id)
        return [dict(r) for r in con.execute('SELECT acao, momento FROM auditoria WHERE idoso_id=? ORDER BY id DESC',(id,))]

@app.post('/plat/idosos/{id}/triagem',dependencies=[Depends(auth)])
def triar(id:int,item:Triagem):
    if not (item.certidao_simulada and item.disponibilidade_conferida and item.saberes_conferidos):
        raise HTTPException(400,'Confirme todos os itens da triagem simulada.')
    with db() as con:
        row = registro(con,id)
        if not row['consentimento']:
            raise HTTPException(409,'Cadastro revogado. Triagem bloqueada.')
        if status(row)!='triado':
            con.execute("UPDATE idosos SET certidao=1,triagem='concluida' WHERE id=?",(id,))
            con.execute('INSERT INTO auditoria(idoso_id,acao,ator) VALUES(?,?,?)',(id,'Triagem simulada concluída; não autoriza encontros','Coordenação demonstrativa'))
    return {'status':'triado'}

@app.post('/plat/idosos/{id}/revogar',dependencies=[Depends(auth)])
def revogar(id:int):
    with db() as con:
        row=registro(con,id)
        if row['consentimento']:
            con.execute('UPDATE idosos SET consentimento=0 WHERE id=?',(id,))
            con.execute('INSERT INTO auditoria(idoso_id,acao,ator) VALUES(?,?,?)',(id,'Consentimento revogado na simulação; cadastro bloqueado','Titular demonstrativo'))
    return {'status':'revogado'}

@app.get('/plat/escolas',dependencies=[Depends(auth)])
def escolas():
    with db() as con:
        return [dict(r) for r in con.execute('SELECT * FROM escolas_referencia ORDER BY nome')]

@app.post('/plat/escolas',dependencies=[Depends(auth)],status_code=201)
def adicionar_escola(item:EscolaReferencia):
    if item.cod_ibge not in municipios():
        raise HTTPException(400,'Município inválido.')
    with db() as con:
        try:
            cur=con.execute('INSERT INTO escolas_referencia(nome,cod_ibge,latitude,longitude,origem,fonte) VALUES (?,?,?,?,?,?)',(item.nome,item.cod_ibge,item.latitude,item.longitude,item.origem,item.fonte))
        except sqlite3.IntegrityError:
            raise HTTPException(409,'Escola já cadastrada neste município.')
        return {'id':cur.lastrowid}

@app.get('/plat/idosos/{id}/proximidade',dependencies=[Depends(auth)])
def proximidade(id:int):
    with db() as con:
        r=registro(con,id)
        if not r['consentimento']:
            raise HTTPException(409,'Consentimento revogado. Consulta bloqueada.')
        if r['latitude'] is None or r['longitude'] is None:
            raise HTTPException(409,'Cadastro antigo sem referência geográfica. Faça um novo cadastro de teste.')
        resultados=[]
        for escola in con.execute('SELECT * FROM escolas_referencia'):
            km=distancia_km(r['latitude'],r['longitude'],escola['latitude'],escola['longitude'])
            # Não é necessário restringir ao mesmo município: escolas vizinhas podem estar próximas.
            if km>max(20,r['distancia']*2):
                continue
            local=municipios().get(escola['cod_ibge'],{})
            resultados.append(dict(escola)|{'distancia_km':round(km,2),'dentro_limite':km<=r['distancia'],'municipio':local.get('municipio'),'uf':local.get('uf')})
        resultados.sort(key=lambda x:x['distancia_km'])
        return {'referencia':{'latitude':r['latitude'],'longitude':r['longitude'],'bairro':r['bairro']},'raio_km':r['distancia'],'triagem':status(r),'escolas':resultados[:100]}

@app.get('/',include_in_schema=False)
def inicio():
    return FileResponse(ROOT/'inicio.html',media_type='text/html',headers={'Cache-Control':'no-cache'})

@app.get('/inicio.html',include_in_schema=False)
@app.get('/inicio',include_in_schema=False)
def inicio_alias():
    return RedirectResponse('/')

@app.get('/observatorio',include_in_schema=False)
def observatorio():
    return FileResponse(ROOT/'observatorio.html',media_type='text/html',headers={'Cache-Control':'no-cache'})

@app.get('/observatorio.html',include_in_schema=False)
@app.get('/observatorio/',include_in_schema=False)
def observatorio_alias():
    return RedirectResponse('/observatorio')

@app.get('/health',include_in_schema=False)
def health():
    if not PUBLIC_GOLD.is_file():
        raise HTTPException(503, 'Gold pública indisponível.')
    return {'status':'ok','municipios':len(municipios())}

@app.get('/data/gold/municipios.csv',include_in_schema=False)
def dados_publicos():
    if not PUBLIC_GOLD.is_file():
        raise HTTPException(404,'Gold não encontrada.')
    return FileResponse(PUBLIC_GOLD,media_type='text/csv',headers={'Cache-Control':'no-cache'})

@app.middleware('http')
async def no_cache_restrito(request,call_next):
    response=await call_next(request)
    if request.url.path.startswith(('/plat/','/cadastro')):
        response.headers['Cache-Control']='no-store'
    return response

app.mount('/geo',StaticFiles(directory=ROOT/'data'/'geo'),name='geo')
app.mount('/cadastro',StaticFiles(directory=ROOT/'prototipo_cadastro'/'web',html=True),name='cadastro')
