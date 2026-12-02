"""Prepara as malhas do Observatório no servidor, antes da apresentação."""
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'data' / 'geo'
DEST.mkdir(parents=True, exist_ok=True)
UFS = dict(zip('11 12 13 14 15 16 17 21 22 23 24 25 26 27 28 29 31 32 33 35 41 42 43 50 51 52 53'.split(), 'RO AC AM RR PA AP TO MA PI CE RN PB PE AL SE BA MG ES RJ SP PR SC RS MS MT GO DF'.split()))

def chave(f, uf):
    p = f.get('properties') or {}
    if uf == 'BR':
        return str(p.get('sigla') or p.get('SIGLA') or UFS.get(str(p.get('cd_geocuf') or p.get('CD_UF') or p.get('id') or f.get('id')), '')).upper()
    return str(p.get('cd_geocmu') or p.get('id') or p.get('CD_MUN') or p.get('CD_GEOCMU') or f.get('id') or '')

def validar(obj, uf):
    if obj.get('type') != 'FeatureCollection':
        raise ValueError('Não é GeoJSON FeatureCollection')
    features = obj.get('features', [])
    if uf == 'BR':
        if not set(UFS.values()).issubset({chave(f, uf) for f in features}):
            raise ValueError('Malha nacional incompleta')
    elif not features or not all(len(chave(f, uf)) == 7 and UFS.get(chave(f, uf)[:2]) == uf for f in features):
        raise ValueError('Códigos municipais inválidos')
    if not all((f.get('geometry') or {}).get('type') in ('Polygon', 'MultiPolygon') for f in features):
        raise ValueError('Geometria inesperada')
    return obj

def baixar(uf):
    dest = DEST / (uf + '.geojson')
    if dest.exists():
        try:
            validar(json.loads(dest.read_text(encoding='utf-8')), uf)
            return uf
        except (ValueError, OSError):
            pass
    path = 'estados.geojson' if uf == 'BR' else f'municipios/{uf}.geojson'
    code = '100-uf' if uf == 'BR' else next(k for k, v in UFS.items() if v == uf) + '-mun'
    urls = [f'https://raw.githubusercontent.com/henriquemalvar/br-geojson/main/dist/{path}', f'https://cdn.jsdelivr.net/gh/henriquemalvar/br-geojson@main/dist/{path}', f'https://raw.githubusercontent.com/tbrugz/geodata-br/master/geojson/geojs-{code}.json']
    errors = []
    for url in urls:
        try:
            with urlopen(Request(url, headers={'User-Agent':'RedeSaber60-academico'}), timeout=40) as r:
                obj = validar(json.load(r), uf)
            tmp = dest.with_suffix('.tmp')
            tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
            tmp.replace(dest)
            print(f'{uf}: OK ({len(obj["features"])} regiões)', flush=True)
            return uf
        except Exception as exc:
            errors.append(f'{url}: {exc}')
    raise RuntimeError(f'{uf}: ' + ' | '.join(errors))

if __name__ == '__main__':
    import sys
    alvos = [x.upper() for x in sys.argv[1:]] or ['BR', *UFS.values()]
    if any(x not in ['BR', *UFS.values()] for x in alvos):
        raise SystemExit('Informe BR ou siglas de UF válidas.')
    falhas = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = {uf:pool.submit(baixar, uf) for uf in alvos}
        for uf, job in jobs.items():
            try: job.result()
            except Exception as exc: falhas.append(str(exc))
    if falhas:
        raise SystemExit('\n'.join(falhas))
    print(f'{len(alvos)} malhas disponíveis em {DEST}')
