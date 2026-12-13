"""Coteja Primaria de Castilla y León con Poppler, incluido el contenido de cada idioma."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET

from es_cl_final_audit import published_final

ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / 'sources/es-cl/normativa'
DATA = ROOT / 'data/es-cl/primaria/materias'
SOURCE_ID = 'es-cl-primaria-decreto-38-2022'
AREAS = (
    ('ciencias-de-la-naturaleza', 'CN', 6, ((15,20),(15,24),(18,25),(18,25),(20,26),(20,24))),
    ('ciencias-sociales', 'CS', 7, ((18,16),(18,22),(21,24),(21,25),(22,27),(22,26))),
    ('educacion-plastica-y-visual', 'EPV', 4, ((12,12),(12,15),(12,22),(12,23),(12,24),(12,24))),
    ('musica-y-danza', 'MD', 5, ((17,26),(17,27),(17,30),(17,29),(17,34),(17,34))),
    ('educacion-fisica', 'EF', 6, ((20,42),(20,41),(20,47),(20,47),(21,53),(21,53))),
    ('lengua-castellana-y-literatura', 'LCL', 10, ((25,28),(25,30),(26,31),(26,31),(27,33),(27,33))),
    ('lengua-extranjera', 'LE', 6, ((12,73),(13,73),(15,83),(15,83),(15,84),(15,84))),
    ('matematicas', 'MAT', 8, ((18,53),(18,58),(18,69),(18,75),(18,80),(18,90))),
    ('educacion-en-valores-civicos-y-eticos', 'EVCE', 4, ((17,29),)),
    ('segunda-lengua-extranjera', 'SLE', 6, ((15,83),(15,83))),
)
COURSE_LABELS = {1:'PRIMER CURSO',2:'SEGUNDO CURSO',3:'TERCER CURSO',4:'CUARTO CURSO',5:'QUINTO CURSO',6:'SEXTO CURSO'}
LANGUAGES = [('de','Alemán'),('fr','Francés'),('en','Inglés'),('it','Italiano'),('pt','Portugués')]
TABLE_PAGES = {('LE',1):[378],('LE',2):[383],('LE',3):[389],('LE',4):[395,396],('LE',5):[403,404],('LE',6):[411,412],('SLE',5):[515],('SLE',6):[522,523]}
# Límites físicos de las columnas y del cuerpo de las tablas del PDF original.
# Poppler extrae las palabras de forma independiente, sin importar el extractor.
TABLE_GEOMETRY = {
    378: ([80.938,222.311,362.230,502.150,642.072,782.039],200.886,449.789,False),
    383: ([80.320,219.466,355.786,499.305,639.226,779.193],201.216,481.318,False),
    389: ([75.367,213.091,353.010,492.931,632.852,772.819],204.383,556.964,False),
    395: ([65.090,205.059,344.979,484.898,624.819,764.787],176.981,529.562,False),
    396: ([80.448,219.466,359.385,499.305,639.226,779.145],146.212,219.170,False),
    403: ([80.320,219.466,359.385,499.305,639.226,779.193],187.043,549.945,False),
    404: ([80.448,219.466,359.385,499.305,639.226,779.145],149.047,294.486,False),
    411: ([70.883,210.729,350.648,490.568,630.488,770.457],193.043,545.625,True),
    412: ([75.788,214.015,353.934,493.854,633.775,773.775],147.135,334.139,True),
    515: ([80.938,222.311,362.230,502.150,642.072,782.039],154.273,496.295,False),
    522: ([80.938,313.031,430.150,547.510,664.870,782.039],206.242,568.904,False),
    523: ([80.393,310.187,427.305,544.665,662.025,779.225],146.190,322.873,False),
}
VALID_DESCRIPTORS = {f'{p}{i}' for p,n in [('CCL',5),('CP',3),('STEM',5),('CD',5),('CPSAA',5),('CC',4),('CE',3),('CCEC',4)] for i in range(1,n+1)}
TEXT_REVERSALS = (
    ('que el alumnado adquiera', 'que el alumnado a adquiera'),
    ('el conocimiento, comprensión, respeto', 'el conocimiento, compresión, respeto'),
    ('para la comprensión podrían ser', 'para la compresión podrían ser'),
    ('un peu', 'un peut'), ('Hilfe!', 'Hilfel!'), ('capacidad y permiso (poder)', 'capacidad capacidad y permiso (poder)'),
)
SABER_REVERSALS = {
    'MAT.2.A.2.03': [('hasta 999.', 'hasta 999).')],
    'MAT.3.A.2.04': [('hasta 9999.', 'hasta 9999).')],
    'MAT.4.C.1.06': [('cuerda y arco.', 'cuerda, y arco).')],
    'LE.6.D.1.01': [('disyunción (oder)', 'disyunción (or)')],
    'LE.6.D.4.01': [('disyunción (o), oposición (ma), causa', 'disyunciones (o, ma), oposición (aber) causa')],
    'LE.2.D.2.03': [('(p. exp: J’aime la salade!)', '(p. exp: J’aime la salade!')],
    'LE.2.D.3.11': [('(like, love, hate).', '(like, love, hate).)')],
    'LE.5.D.2.08': [('un morceau de); grado', 'un morceau de; grado')],
    'LE.6.D.2.08': [('un morceau de); grado', 'un morceau de; grado')],
    'LE.6.D.1.03': [('Entschuldigung!); Wie', 'Entschuldigung!; Wie')],
    'LE.6.D.1.06': [('obligación (müssen); capacidad', 'obligación (müssen; capacidad')],
    'LE.3.D.5.07': [('demostrativos y pronombres); cualidad', 'demostrativos y pronombres; cualidad')],
    'LE.4.D.5.07': [('demostrativos y pronombres); cualidad: muito', 'demostrativos y pronombres; cualidad muito')],
    'LE.5.D.5.07': [('demostrativos y pronombres); cualidad: muito', 'demostrativos y pronombres; cualidad muito')],
    'LE.4.D.5.08': [('metade; grado', 'metade); grado')],
    'LE.5.D.5.08': [('metade; grado', 'metade); grado')],
    'LE.6.D.5.08': [('metade; grado', 'metade); grado')],
    'LE.4.D.5.10': [('primeiro; às vezes', 'primeiro); às vezes')],
    'LE.5.D.5.06': [('valor de cortesia, intención', 'valor de cortesia), intención')],
    'SLE.6.D.2.02': [('Oui + phrases affirmatives', 'Oui + phrases affirmatives)')],
    'SLE.6.D.4.03': [('frases exclamativas (p.e. Adoro l’insalata!);', 'frases exclamativas, p.e. Adoro l’insalata!);')],
}
MAP_DIFFERENCES = {
    ('LCL',7): ['CCL1','CCL4','CD3','CPSAA1','CPSAA3','CC2','CC3','CCEC1','CCEC2','CCEC3'],
    ('LCL',8): ['CCL1','CCL2','CCL4','CD2','CE1','CE3','CCEC1','CCEC2','CCEC3','CCEC4'],
    ('LCL',10): ['CCL1','CCL5','CP3','CD3','CPSAA3','CC1','CC2','CC3','CCEC1'],
}


def compact(value):
    return re.sub(r'\s+','',unicodedata.normalize('NFC',value))


def published(value, identifier=None, area=None):
    for new,old in SABER_REVERSALS.get(identifier,[]):
        assert new in value,(identifier,new)
        value=value.replace(new,old)
    for new,old in TEXT_REVERSALS:
        if new=='que el alumnado adquiera' and area!='CN':continue
        if new=='el conocimiento, comprensión, respeto' and area!='CS':continue
        if new=='para la comprensión podrían ser' and area not in {'LE','SLE'}:continue
        if new=='capacidad y permiso (poder)' and identifier!='SLE.5.D.5.07':continue
        # «un peu» también aparece correctamente en otros pasajes del original.
        if new=='un peu' and identifier not in {f'LE.{n}.D.2.08' for n in range(1,7)}|{'SLE.6.D.2.06'}:continue
        if new=='Hilfe!' and identifier not in {f'LE.{n}.D.1.03' for n in range(3,7)}|{'SLE.6.D.1.03'}:continue
        value=value.replace(new,old)
    return published_final(value, 'primaria', area, identifier)


def raw_pages(pdf, first, last):
    data=subprocess.check_output(['pdftotext','-layout','-enc','UTF-8','-f',str(first),'-l',str(last),str(pdf),'-'],text=True,encoding='utf-8')
    pages=data.split('\f')
    assert not pages[-1].strip() and len(pages)-1==last-first+1
    return pages[:-1]


def source_body(value):
    rows=[line for line in value.splitlines() if not re.match(r'^\s*(?:Boletín Oficial de Castilla y León|Núm\. 190\s|CV: BOCYL-D-30092022-2)',line)]
    return compact(re.sub(r'(?m)^\s*[-−–]\s*','- ','\n'.join(rows)))


class Source:
    def __init__(self,pages,first=71):
        self.text=''.join(pages);self.position=0;self.spans=[];cursor=0
        for n,page in enumerate(pages,first):
            self.spans.append((n,cursor,cursor+len(page)));cursor+=len(page)

    def take(self,value):
        target=compact(value);actual=self.text[self.position:self.position+len(target)]
        if actual!=target:
            i=next((i for i,(a,b) in enumerate(zip(target,actual)) if a!=b),min(len(target),len(actual)))
            raise AssertionError({'position':self.position+i,'expected':target[max(0,i-24):i+100], 'source':self.text[self.position+max(0,i-24):self.position+i+100]})
        self.position+=len(target)

    def prefix(self,pattern):
        m=re.match(pattern,self.text[self.position:])
        assert m,(self.position,pattern,self.text[self.position:self.position+130])
        self.position+=m.end()

    def period(self):
        if self.text[self.position:self.position+1]=='.':self.position+=1

    def pages_since(self,start):
        return [n for n,left,right in self.spans if left<self.position and right>start]


def bbox_words(pdf,number):
    raw=subprocess.check_output(['pdftotext','-bbox','-enc','UTF-8','-f',str(number),'-l',str(number),str(pdf),'-'],text=True,encoding='utf-8')
    result=[]
    rotate=TABLE_GEOMETRY.get(number,(None,None,None,False))[3]
    for w in ET.fromstring(raw).iter('{http://www.w3.org/1999/xhtml}word'):
        x0,y0,x1,y1=[float(w.attrib[a]) for a in ['xMin','yMin','xMax','yMax']]
        if rotate:x0,y0,x1,y1=841.89-y1,x0,841.89-y0,x1
        result.append((y0,x0,w.text or '',(x0+x1)/2,(y0+y1)/2))
    return result


def word_lines(words):
    rows=[]
    for y,x,text,*_ in sorted(words):
        if rows and abs(rows[-1][0]-y)<1.6:rows[-1][1].append((x,text))
        else:rows.append([y,[(x,text)]])
    return [' '.join(text for _,text in sorted(parts)) for _,parts in rows]


def verify_tables(pdf,block,area,course):
    pages=TABLE_PAGES[(area,course)]
    cells=[[] for _ in LANGUAGES]
    for number in pages:
        bounds,top,bottom,_=TABLE_GEOMETRY[number]
        words=bbox_words(pdf,number)
        if number==pages[0]:
            caption=compact(' '.join(word_lines([w for w in words if 94<w[4]<top])))
            assert 'Estructurassintáctico-discursivas' in caption,(number,caption)
            for _,name in LANGUAGES:assert name.lower() in caption.lower(),(number,name,caption)
        for col in range(5):
            lines=word_lines([w for w in words if bounds[col]<w[3]<bounds[col+1] and top<w[4]<bottom])
            text=compact(' '.join(lines).replace('–','-').replace('−','-'))
            cells[col].append((number,text))
    assert block['nombre']['es']=='Estructuras sintáctico-discursivas'
    origins=0
    for part,(tag,name),segments in zip(block['apartados'],LANGUAGES,cells):
        assert part['codigo']==tag and part['nombre']['es']==name
        source=Source([text for _,text in segments],first=0)
        source.spans=[];offset=0
        for number,text in segments:
            source.spans.append((number,offset,offset+len(text)));offset+=len(text)
        for s in part['saberes']:
            start=source.position
            source.take('- '+published(s['texto']['es'],s['id']).replace('–','-').replace('−','-'))
            assert s['procedencia']=={'fuenteRef':SOURCE_ID,'paginas':source.pages_since(start)},(s['id'],s['procedencia'],source.pages_since(start))
            assert s['codigoOficial'] is None
            origins+=1
        assert source.position==len(source.text),(area,course,tag,source.text[source.position:])
    return origins


def verify(doc,source,pdf,expected,counts):
    area=doc['materia']['codigo'];area_start=source.position
    source.take(doc['materia']['nombre']['es'].upper())
    for p in doc['introduccion']['es']:source.take(published(p,area=area))
    source.take('Currículo del área.')
    source.prefix(r'Competencias[Ee]specíficas')
    assert len(doc['competenciasEspecificas'])==expected
    ids=[];origins=refs=0

    def origin(item,start):
        nonlocal origins
        assert item['procedencia']=={'fuenteRef':SOURCE_ID,'paginas':source.pages_since(start)},(item['id'],item['procedencia'],source.pages_since(start))
        origins+=1

    for ce in doc['competenciasEspecificas']:
        start=source.position;ids.append(ce['id'])
        source.take(ce['codigoOficial']+'. '+ce['enunciado']['es'])
        for p in ce['descripcion']['es']:source.take(published(p,area=area))
        source.prefix(r'Estacompetenciaespecíficaseconectaconlossiguientesdescriptores(?:operativos)?:')
        assert set(ce['descriptoresOperativosRefs'])<=VALID_DESCRIPTORS
        source.take(','.join(ce['descriptoresOperativosRefs']));source.period()
        refs+=len(ce['descriptoresOperativosRefs']);origin(ce,start)
    expected_courses=[6] if area=='EVCE' else [5,6] if area=='SLE' else list(range(1,7))
    assert [d['curso'] for d in doc['desarrollos']]==expected_courses
    for dev,(criterion_count,saber_count) in zip(doc['desarrollos'],counts):
        course=dev['curso'];source.take(COURSE_LABELS[course]);source.take('Criterios de evaluación')
        assert len(dev['criteriosEvaluacion'])==criterion_count
        previous=None
        for c in dev['criteriosEvaluacion']:
            number=c['codigoOficial'].split('.')[0]
            if number!=previous:
                source.take('Competencia específica '+number);source.period();previous=number
            start=source.position;source.take(c['codigoOficial']);source.period()
            source.take(published(c['texto']['es']));source.take('(')
            values=','.join(c['descriptoresOperativosRefs'])
            if area in {'CN','CS'} and course>=2 and c['codigoOficial']==('5.1' if area=='CN' else '3.1'):values=values.replace('CCL4,STEM1','CCL4STEM1')
            if area in {'EPV','MD'} and course>=5 and c['codigoOficial']=='2.1':values=values.replace('CPSAA3','CAPSAA3')
            if area=='LCL' and c['codigoOficial']=='4.3':values=values.replace('CCL2,CCL3','CCL2CCL3')
            source.take(values);source.take(')');source.period()
            assert c['competenciaEspecificaRef']=='ce-'+number and not c['saberesBasicosRefs']
            assert set(c['descriptoresOperativosRefs'])<=VALID_DESCRIPTORS
            refs+=len(c['descriptoresOperativosRefs']);origin(c,start);ids.append(c['id'])
        source.take('Contenidos')
        dev_sabers=0
        for block in dev['bloquesSaberes']:
            if area in {'LE','SLE'} and block['codigo']=='D':
                for number in TABLE_PAGES[(area,course)]:source.take(f'[[TABLA-{number}]]')
                table_origins=verify_tables(pdf,block,area,course)
                origins+=table_origins;dev_sabers+=table_origins
                ids.extend(s['id'] for p in block['apartados'] for s in p['saberes'])
                continue
            source.prefix(r'-*');source.take(block['codigo']);source.period();source.take(block['nombre']['es']);source.period()
            parts=block.get('apartados',[block])
            for part in parts:
                if part is not block:
                    source.prefix(r'-*');source.take(part['codigo']);source.period();source.take(part['nombre']['es']);source.period()
                for s in part['saberes']:
                    start=source.position
                    source.prefix(r'-+');source.take(published(s['texto']['es'],s['id']))
                    origin(s,start);ids.append(s['id']);dev_sabers+=1
        source.prefix(r'-*')
        assert dev_sabers==saber_count,(area,course,dev_sabers,saber_count)
    assert len(ids)==len(set(ids)),area
    pages=source.pages_since(area_start)
    assert doc['fuentes'][0]['paginasMateria']=={'desde':pages[0],'hasta':pages[-1]}
    return origins,refs


def verify_maps(pdf,documents):
    total=differences=rows_total=0
    for index,doc in enumerate(documents):
        number=524+index
        words=bbox_words(pdf,number)
        columns=sorted((x,text) for _,_,text,x,y in words if text in VALID_DESCRIPTORS)
        assert len(columns)==34,(number,len(columns))
        rows=sorted((y,int(text)) for _,_,text,x,y in words if text.isdigit() and 1<=int(text)<=10 and 100<x<columns[0][0])
        assert len(rows)==len(doc['competenciasEspecificas'])
        for (row_y,n),ce in zip(rows,doc['competenciasEspecificas']):
            assert ce['codigoOficial']==str(n)
            ticks=sorted(x for _,_,text,x,y in words if text=='\uf0fc' and abs(y-row_y)<3)
            keys=[min(columns,key=lambda col:abs(col[0]-x))[1] for x in ticks]
            exception=MAP_DIFFERENCES.get((doc['materia']['codigo'],n))
            if exception:
                assert keys==exception,(number,n,keys,exception)
                assert set(keys)!=set(ce['descriptoresOperativosRefs'])
                differences+=1
            else:assert set(keys)==set(ce['descriptoresOperativosRefs']),(number,n,keys,ce['descriptoresOperativosRefs'])
            total+=len(keys);rows_total+=1
    assert differences==3 and rows_total==62
    return total


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--packages',type=Path);args=ap.parse_args()
    if args.packages:sys.path.insert(0,str(args.packages.resolve()))
    import jsonschema
    cat=json.loads((NORMATIVE/'catalogo.json').read_text(encoding='utf-8'))
    src=next(s for s in cat['documentos'] if s['id']==SOURCE_ID);pdf=NORMATIVE/src['archivo']
    assert hashlib.sha256(pdf.read_bytes()).hexdigest()==src['sha256']
    schema=json.loads((ROOT/'schemas/materia.schema.json').read_text(encoding='utf-8'))
    validator=jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker())
    raw=raw_pages(pdf,71,523)
    pages=[f'[[TABLA-{n}]]' if n in TABLE_GEOMETRY else source_body(p) for n,p in enumerate(raw,71)]
    stream=Source(pages);stream.take('ANEXO III ÁREAS DE LA EDUCACIÓN PRIMARIA')
    totals=[0,0];documents=[]
    for slug,area,expected,counts in AREAS:
        d=json.loads((DATA/(slug+'.json')).read_text(encoding='utf-8'));validator.validate(d)
        assert d['materia']['codigo']==area and d['territorio']=='es-cl' and d['etapa']=='primaria'
        assert d['revision']['fuenteComprobada'] and d['revision']['estado']=='revisado'
        checked=verify(d,stream,pdf,expected,counts)
        totals=[x+y for x,y in zip(totals,checked)];documents.append(d)
        print(json.dumps({'area':area,'procedencias':checked[0],'referenciasDescriptor':checked[1]},ensure_ascii=False))
    assert stream.position==len(stream.text),stream.text[stream.position:stream.position+200]
    marks=verify_maps(pdf,documents)
    print(json.dumps({'areas':len(documents),'competencias':sum(len(d['competenciasEspecificas']) for d in documents),'procedencias':totals[0],'referenciasDescriptor':totals[1],'filasDeMapas':62,'marcasDeMapas':marks,'discrepanciasNarrativaMapa':3,'erroresDeEsquema':0,'diferenciasDeCobertura':0},ensure_ascii=False))


if __name__=='__main__':main()
