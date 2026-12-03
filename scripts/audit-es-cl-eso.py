"""Coteja las ocho primeras materias de ESO de Castilla y León con Poppler."""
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
ROOT=Path(__file__).resolve().parents[1]
NORMATIVE=ROOT/'sources/es-cl/normativa'
DATA=ROOT/'data/es-cl/eso/materias'
SOURCE_ID='es-cl-eso-decreto-39-2022'
AREAS=(
 ('biologia-y-geologia','BYG',6,[1,3,4],[(18,37),(26,41),(20,33)]),
 ('conocimiento-de-las-matematicas','CM',5,[1,2,3,4],[(12,28),(12,26),(15,21),(14,22)]),
 ('conocimiento-del-lenguaje','CL',6,[1,2,3,4],[(12,16),(15,16),(13,22),(13,22)]),
 ('control-y-robotica','CR',3,[3],[(12,16)]),
 ('cultura-cientifica','CC',6,[4],[(20,34)]),
 ('cultura-clasica','CCL',5,[2,4],[(18,29),(20,31)]),
 ('digitalizacion','DIG',4,[4],[(19,20)]),
 ('economia-y-emprendimiento','EE',7,[4],[(21,22)]),
)
COURSE_LABELS={1:'PRIMER CURSO',2:'SEGUNDO CURSO',3:'TERCER CURSO',4:'CUARTO CURSO'}
VALID_DESCRIPTORS={f'{p}{i}' for p,n in [('CCL',5),('CP',3),('STEM',5),('CD',5),('CPSAA',5),('CC',4),('CE',3),('CCEC',4)] for i in range(1,n+1)}
def compact(value):return re.sub(r'\s+','',unicodedata.normalize('NFC',value))
def published(value,identifier=None,area=None):
    if identifier is None and area=='CM':value=value.replace('procedimientos, información','procedimientos información')
    if identifier is None and area=='CL':value=value.replace('desde una lectura','desde un lectura')
    if identifier is None and area=='CC':value=value.replace('el alumnado una actitud','el alumnadouna actitud')
    endings={'CM.1.B.1.02','CM.2.A.4.02','CL.2.B.04','CL.2.B.06','CL.3.B.04','CL.3.B.05','EE.4.D.07'}
    if (area=='BYG' and identifier in {'cri-1-1-3','cri-1-2-2','cri-3-2-2','cri-4-3-3','cri-4-5-1','cri-4-5-3'}) or identifier in endings:
        assert value.endswith('.'),identifier
        value=value[:-1]
    if identifier=='DIG.4.D.04':value='-'+value
    return value

def raw_pages(pdf, first, last):
    data=subprocess.check_output(['pdftotext','-layout','-enc','UTF-8','-f',str(first),'-l',str(last),str(pdf),'-'],text=True,encoding='utf-8')
    pages=data.split('\f')
    assert not pages[-1].strip() and len(pages)-1==last-first+1
    return pages[:-1]


def source_body(value):
    rows=[line for line in value.splitlines() if not re.match(r'^\s*(?:Boletín Oficial de Castilla y León|Núm\. 190\s|CV: BOCYL-D-30092022-3)',line)]
    text=compact(re.sub(r'(?m)^\s*[-−–]\s*','- ','\n'.join(rows)))
    # La í de «economía» es un objeto separado y solapado en la página 182.
    # Poppler -layout la sitúa antes de la línea; se recompone solo ese pasaje.
    old=compact('íEl entorno social, cultural y ambiental desde una perspectiva económica. La economa colaborativa.')
    new=compact('El entorno social, cultural y ambiental desde una perspectiva económica. La economía colaborativa.')
    return text.replace(old,new)


class Source:
    def __init__(self,pages,first=66):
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


def verify(doc,source,pdf,expected,courses,counts):
    area=doc['materia']['codigo'];area_start=source.position
    source.take(doc['materia']['nombre']['es'].upper())
    for p in doc['introduccion']['es']:source.take(published(p,area=area))
    source.take('Currículo de la materia');source.period()
    source.prefix(r'Competencias[Ee]specíficas')
    assert len(doc['competenciasEspecificas'])==expected
    ids=[];origins=refs=0

    def origin(item,start):
        nonlocal origins
        assert item['procedencia']=={'fuenteRef':SOURCE_ID,'paginas':source.pages_since(start)},(item['id'],item['procedencia'],source.pages_since(start))
        origins+=1

    for ce in doc['competenciasEspecificas']:
        start=source.position;ids.append(ce['id'])
        source.take(ce['codigoOficial']+'. '+published(ce['enunciado']['es'],area=area))
        for p in ce['descripcion']['es']:source.take(published(p,area=area))
        source.prefix(r'Estacompetencia(?:específica)?seconectaconlossiguientesdescriptores(?:operativos|delPerfildesalida)?:')
        assert set(ce['descriptoresOperativosRefs'])<=VALID_DESCRIPTORS
        values=','.join(ce['descriptoresOperativosRefs'])
        if area=='CL' and ce['codigoOficial']=='5':values=values.replace('CD4,CPSAA4','CD4CPSAA4')
        if area=='CC' and ce['codigoOficial']=='6':values=values.replace('STEM1,STEM2','STEM1STEM2')
        if area=='CR' and ce['codigoOficial']=='2':values+=','
        source.take(values);source.period()
        refs+=len(ce['descriptoresOperativosRefs']);origin(ce,start)
    expected_courses=courses
    assert [d['curso'] for d in doc['desarrollos']]==expected_courses
    for dev,(criterion_count,saber_count) in zip(doc['desarrollos'],counts):
        course=dev['curso']
        if area not in {'CC','DIG','EE'}:source.take(COURSE_LABELS[course])
        source.take('Criterios de evaluación')
        assert len(dev['criteriosEvaluacion'])==criterion_count
        previous=None
        for c in dev['criteriosEvaluacion']:
            number=c['codigoOficial'].split('.')[0]
            if number!=previous:
                source.take('Competencia específica '+number);source.period();previous=number
            start=source.position;source.take(c['codigoOficial']);source.period()
            source.take(published(c['texto']['es'],c['id'],area));source.take('(')
            values=','.join(c['descriptoresOperativosRefs'])
            if area=='CL' and course==3 and c['codigoOficial']=='1.1':values=values.replace('CPSAA3','CCPSAA3')
            if area=='CL' and course==4 and c['codigoOficial']=='4.1':values=values.replace('CCL1,CCL2','CCL1CCL2')
            if area=='CC' and c['codigoOficial']=='2.3':values=','+values
            source.take(values);source.period();source.take(')');source.period()
            assert c['competenciaEspecificaRef']=='ce-'+number and not c['saberesBasicosRefs']
            assert set(c['descriptoresOperativosRefs'])<=VALID_DESCRIPTORS
            refs+=len(c['descriptoresOperativosRefs']);origin(c,start);ids.append(c['id'])
        source.take('Contenidos')
        dev_sabers=0
        for block in dev['bloquesSaberes']:
            source.prefix(r'-*');source.take(block['codigo']);source.period();source.take(block['nombre']['es']);source.period()
            parts=block.get('apartados',[block])
            for part in parts:
                if part is not block:
                    source.prefix(r'-*');source.take(part['codigo']);source.period();source.take(part['nombre']['es']);source.period()
                for s in part['saberes']:
                    start=source.position
                    source.take('-');source.take(published(s['texto']['es'],s['id']))
                    origin(s,start);ids.append(s['id']);dev_sabers+=1
        source.prefix(r'-*')
        assert dev_sabers==saber_count,(area,course,dev_sabers,saber_count)
    assert len(ids)==len(set(ids)),area
    pages=source.pages_since(area_start)
    assert doc['fuentes'][0]['paginasMateria']=={'desde':pages[0],'hasta':pages[-1]}
    return origins,refs


def bbox_words(pdf,number):
    raw=subprocess.check_output(['pdftotext','-bbox','-enc','UTF-8','-f',str(number),'-l',str(number),str(pdf),'-'],text=True,encoding='utf-8')
    return [(w.text or '',(float(w.attrib['xMin'])+float(w.attrib['xMax']))/2,(float(w.attrib['yMin'])+float(w.attrib['yMax']))/2,float(w.attrib['yMin'])) for w in ET.fromstring(raw).iter('{http://www.w3.org/1999/xhtml}word')]


def verify_maps(pdf,documents):
    by_code={d['materia']['codigo']:d for d in documents}
    count=rows_count=0;differences=[]
    for number,codes in [(672,['BYG','CL']),(673,['CM','CR']),(674,['CC','CCL']),(675,['DIG','EE'])]:
        words=bbox_words(pdf,number)
        title_ys=[]
        for code in codes:
            name=by_code[code]['materia']['nombre']['es']
            candidates=sorted(ymin for text,x,y,ymin in words if text==name.split()[0] and x>180)
            candidates=[y for y in candidates if not title_ys or y>title_ys[-1]+20]
            assert candidates,(number,code)
            title_y=candidates[0];title_ys.append(title_y)
            actual=' '.join(t for t,x,y,ymin in sorted(words,key=lambda w:w[1]) if abs(ymin-title_y)<1)
            assert actual==name,(number,name,actual)
        for index,code in enumerate(codes):
            top=title_ys[index];bottom=title_ys[index+1] if index+1<len(codes) else 805
            table=[w for w in words if top<w[3]<bottom]
            columns=sorted((x,t) for t,x,y,_ in table if t in VALID_DESCRIPTORS)
            assert len(columns)==34,(number,code,len(columns))
            rows=sorted((y,int(t)) for t,x,y,_ in table if t.isdigit() and 1<=int(t)<=10 and 100<x<columns[0][0])
            expected=by_code[code]['competenciasEspecificas']
            assert len(rows)==len(expected),(code,len(rows),len(expected))
            assigned=0
            for (row_y,n),ce in zip(rows,expected):
                assert ce['codigoOficial']==str(n)
                ticks=sorted(x for t,x,y,_ in table if t=='\uf0fc' and abs(y-row_y)<7)
                refs=[min(columns,key=lambda c:abs(c[0]-x))[1] for x in ticks]
                if set(refs)!=set(ce['descriptoresOperativosRefs']):differences.append({'materia':code,'ce':n,'pagina':number,'mapa':refs,'narrativa':ce['descriptoresOperativosRefs']})
                count+=len(refs);rows_count+=1
                assigned+=len(refs)
            assert assigned==sum(t=='\uf0fc' for t,x,y,_ in table),(number,code,'marcas sin asignar')
    assert rows_count==42 and count==383
    assert len(differences)==1 and (differences[0]['materia'],differences[0]['ce'])==('BYG',3)
    assert set(differences[0]['narrativa'])-set(differences[0]['mapa'])=={'CCEC3'} and not set(differences[0]['mapa'])-set(differences[0]['narrativa'])
    print(json.dumps({'filasMapa':rows_count,'marcasMapa':count,'discrepancias':differences},ensure_ascii=False))
    return differences


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--packages',type=Path);args=ap.parse_args()
    if args.packages:sys.path.insert(0,str(args.packages.resolve()))
    import jsonschema
    cat=json.loads((NORMATIVE/'catalogo.json').read_text(encoding='utf-8'));src=next(s for s in cat['documentos'] if s['id']==SOURCE_ID);pdf=NORMATIVE/src['archivo']
    assert hashlib.sha256(pdf.read_bytes()).hexdigest()==src['sha256']
    validator=jsonschema.Draft202012Validator(json.loads((ROOT/'schemas/materia.schema.json').read_text(encoding='utf-8')),format_checker=jsonschema.FormatChecker())
    stream=Source([source_body(p) for p in raw_pages(pdf,66,183)])
    stream.take('ANEXO III MATERIAS DE LA EDUCACIÓN SECUNDARIA OBLIGATORIA')
    totals=[0,0];documents=[]
    for slug,area,expected,courses,counts in AREAS:
        d=json.loads((DATA/(slug+'.json')).read_text(encoding='utf-8'));validator.validate(d)
        assert d['materia']['codigo']==area and d['territorio']=='es-cl' and d['etapa']=='eso'
        assert d['revision']['fuenteComprobada'] and d['revision']['estado']=='revisado'
        checked=verify(d,stream,pdf,expected,courses,counts)
        totals=[x+y for x,y in zip(totals,checked)];documents.append(d)
        print(json.dumps({'materia':area,'procedencias':checked[0],'referenciasDescriptor':checked[1]},ensure_ascii=False))
    assert stream.text[stream.position:].startswith(compact('EDUCACIÓN EN VALORES CÍVICOS Y ÉTICOS'))
    verify_maps(pdf,documents)
    print(json.dumps({'materias':len(documents),'competencias':42,'desarrollos':17,'criterios':280,'contenidos':436,'procedencias':totals[0],'referenciasDescriptor':totals[1],'erroresDeEsquema':0,'diferenciasDeCobertura':0},ensure_ascii=False))
if __name__=='__main__':main()
