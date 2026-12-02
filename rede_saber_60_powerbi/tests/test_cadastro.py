import os,tempfile,unittest
from pathlib import Path
from fastapi.testclient import TestClient
_tmp=tempfile.TemporaryDirectory()
os.environ['REDE_DB']=str(Path(_tmp.name)/'test.sqlite3')
from prototipo_cadastro.main import app, TOKEN
c=TestClient(app); H={'Authorization':f'Bearer {TOKEN}'}
P=dict(cpf='000.000.001-91',bairro='Região central fictícia',latitude=-19.92,longitude=-43.94,nome='Aurora fictícia',idade=68,responsavel='Lucas fictício',vinculo='Neto(a)',cod_ibge='3106200',saber='Histórias',horario='Terça',distancia=5,consentimento=True,dados_ficticios=True)
class TestCadastro(unittest.TestCase):
    def test_publico(self):
        self.assertEqual(c.get('/').status_code,200)
        self.assertEqual(c.get('/cadastro/').status_code,200)
        self.assertEqual(len(c.get('/obs/municipios').json()),5570)
        self.assertNotIn('nome',c.get('/obs/municipios').json()[0])
        self.assertEqual(c.get('/data/gold/municipios.csv').status_code,200)
        self.assertEqual(c.get('/prototipo_cadastro/restrito.sqlite3').status_code,404)
    def test_navegacao(self):
        for path in ('/', '/observatorio', '/cadastro/'):
            response = c.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn('text/html', response.headers['content-type'])
            self.assertIn('href="/"', response.text)
            self.assertIn('href="/observatorio"', response.text)
            self.assertIn('href="/cadastro/"', response.text)
        self.assertEqual(c.get('/observatorio.html').url.path, '/observatorio')
        self.assertEqual(c.get('/inicio.html').url.path, '/')
        self.assertEqual(c.get('/cadastro').url.path, '/cadastro/')
        self.assertEqual(c.get('/cadastro/style.css').status_code, 200)
        self.assertEqual(c.get('/cadastro/app.js').status_code, 200)
        self.assertEqual(c.get('/health').json()['municipios'], 5570)
        self.assertEqual(c.get('/docs').status_code, 200)
        self.assertEqual(c.get('/geo/inexistente.geojson').status_code, 404)
    def test_restrito(self):
        self.assertEqual(c.get('/plat/idosos').status_code,401)
        self.assertEqual(c.get('/plat/sessao',headers=H).status_code,200)
        for invalido in [dict(idade=59),dict(consentimento=False),dict(dados_ficticios=False),dict(cod_ibge='0000000')]:
            self.assertGreaterEqual(c.post('/plat/idosos',headers=H,json=P|invalido).status_code,400)
    def test_proximidade_cpf(self):
        from prototipo_cadastro.main import cpf_valido, distancia_km, db
        self.assertEqual(cpf_valido('000.000.001-91'),'00000000191')
        self.assertIsNone(cpf_valido('000.000.000-00'))
        self.assertAlmostEqual(distancia_km(0,0,0,1),111.195,places=2)
        payload=P|{'cpf':'000.000.002-72'}
        self.assertEqual(c.post('/plat/idosos',headers=H,json=payload|{'cpf':'12345678900'}).status_code,400)
        response=c.post('/plat/idosos',headers=H,json=payload)
        self.assertEqual(response.status_code,201,response.text)
        id=response.json()['id']; path=f'/plat/idosos/{id}'
        self.assertEqual(c.post('/plat/idosos',headers=H,json=payload).status_code,409)
        self.assertEqual(c.get(path+'/proximidade').status_code,401)
        self.assertEqual(c.get('/plat/escolas').status_code,401)
        row=next(r for r in c.get('/plat/idosos',headers=H).json() if r['id']==id)
        self.assertNotIn('cpf_hash',row);self.assertNotIn('latitude',row);self.assertEqual(row['cpf_mascarado'],'***.***.***-72')
        d=c.get(path+'/proximidade',headers=H).json()
        self.assertEqual(len(d['escolas']),3)
        self.assertTrue(d['escolas'][0]['dentro_limite']);self.assertFalse(d['escolas'][-1]['dentro_limite'])
        self.assertEqual(d['escolas'],sorted(d['escolas'],key=lambda x:x['distancia_km']))
        nova=dict(nome='Instituição de teste',cod_ibge='3106200',latitude=-19.93,longitude=-43.94,origem='simulada',fonte='Teste')
        self.assertEqual(c.post('/plat/escolas',headers=H,json=nova).status_code,201)
        self.assertEqual(len(c.get(path+'/proximidade',headers=H).json()['escolas']),4)
        self.assertEqual(c.post(path+'/revogar',headers=H).status_code,200)
        self.assertEqual(c.get(path+'/proximidade',headers=H).status_code,409)
        self.assertIsNone(next(r for r in c.get('/plat/idosos',headers=H).json() if r['id']==id)['cpf_mascarado'])
        with db() as con:
            r=con.execute('SELECT cpf_hash,cpf_final FROM idosos WHERE id=?',(id,)).fetchone()
            self.assertEqual(len(r['cpf_hash']),64);self.assertEqual(r['cpf_final'],'72')
    def test_fluxo(self):
        r=c.post('/plat/idosos',headers=H,json=P);self.assertEqual(r.status_code,201)
        id=r.json()['id']; path=f'/plat/idosos/{id}'
        self.assertEqual(c.get('/plat/idosos',headers=H).json()[0]['status'],'pendente')
        checks=dict(certidao_simulada=True,disponibilidade_conferida=True,saberes_conferidos=True)
        self.assertEqual(c.post(path+'/triagem',headers=H,json=checks|dict(certidao_simulada=False)).status_code,400)
        self.assertEqual(c.post(path+'/triagem',headers=H,json=checks).status_code,200)
        self.assertEqual(c.get('/plat/idosos',headers=H).json()[0]['status'],'triado')
        self.assertEqual(c.post(path+'/revogar',headers=H).status_code,200)
        row=c.get('/plat/idosos',headers=H).json()[0];self.assertEqual(row['status'],'revogado');self.assertIsNone(row['nome'])
        self.assertEqual(c.post(path+'/triagem',headers=H,json=checks).status_code,409)
        self.assertEqual(len(c.get(path+'/historico',headers=H).json()),3)
        self.assertEqual(c.get(path+'/historico').status_code,401)
    def test_varios_cadastros(self):
        from prototipo_cadastro.main import cpf_valido
        self.assertEqual(c.get('/plat/sessao',headers=H).json()['versao'],'0.7.0')
        self.assertEqual(c.get('/plat/cpf-teste').status_code,401)
        ids=set(); cpfs=set()
        for i in range(3):
            cpf=c.get('/plat/cpf-teste',headers=H).json()['cpf']
            self.assertTrue(cpf_valido(cpf)); self.assertNotIn(cpf,cpfs); cpfs.add(cpf)
            res=c.post('/plat/idosos',headers=H,json=P|{'cpf':cpf,'nome':f'Pessoa fictícia {i}'})
            self.assertEqual(res.status_code,201,res.text); ids.add(res.json()['id'])
        self.assertEqual(len(ids),3)
        self.assertTrue(ids.issubset({r['id'] for r in c.get('/plat/idosos',headers=H).json()}))
        self.assertEqual(c.post('/plat/idosos',headers=H,json=P|{'cpf':cpf}).status_code,409)
        for id in ids:
            self.assertGreaterEqual(len(c.get(f'/plat/idosos/{id}/proximidade',headers=H).json()['escolas']),3)
if __name__=='__main__': unittest.main()
