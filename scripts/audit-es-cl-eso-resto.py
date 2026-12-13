"""Coteja con Poppler las 28 materias restantes y los tres ámbitos de Castilla y León."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

from es_cl_final_audit import published_final

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('audit_first',ROOT/'scripts/audit-es-cl-eso.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
compact=base.compact
SOURCE_SUBJECT='es-cl-eso-decreto-39-2022'
SOURCE_SCOPE='es-cl-eso-orden-edu-1332-2023'
COURSES={1:'PRIMER CURSO',2:'SEGUNDO CURSO',3:'TERCER CURSO',4:'CUARTO CURSO'}
ALIASES={'CEC1':'CCEC1','CEC3':'CCEC3','CCCL1':'CCL1','CPAA4':'CPSAA4','CPSSA4':'CPSAA4','STEAM2':'STEM2','CEPSAA3':'CPSAA3','CEPSAA4':'CPSAA4','CEPSAA5':'CPSAA5'}
REFERENCE_EVENTS=[]
PUNCTUATION_EVENTS=[]


def body(value):
    rows=[line for line in value.splitlines() if not re.match(r'^\s*(?:Boletín Oficial de Castilla y León|Núm\. (?:190|229)\s|CV: BOCYL-D-(?:30092022-3|29112023-2))',line)]
    return compact(re.sub(r'(?m)^\s*[-−–]\s*','- ','\n'.join(rows)).replace('\x03',''))


def refs(source,expected,context):
    start=source.position
    m=re.match(r'(?:[A-Z]+[0-9]+[,.y]*)+',source.text[start:])
    assert m,(context,source.text[start:start+160])
    raw=m[0]
    if context['elemento']=='competencia':
        following=str(int(context['codigo'])+1)+'.'
        if raw.endswith(following):
            candidate=raw[:-len(following)]
            tokens=list(dict.fromkeys(ALIASES.get(s,s) for s in re.findall(r'[A-Z]+[0-9]+',candidate)))
            if tokens==expected:raw=candidate
    original=re.findall(r'[A-Z]+[0-9]+',raw)
    normalized=[ALIASES.get(s,s) for s in original]
    unique=list(dict.fromkeys(normalized))
    assert unique==expected,(context,raw,unique,expected)
    assert set(unique)<=base.VALID_DESCRIPTORS
    source.position+=len(raw)
    if normalized!=original or len(normalized)!=len(unique) or re.search(r'\d[A-Z]|\d\.[A-Z]|,,|,$',raw):
        REFERENCE_EVENTS.append({**context,'paginas':source.pages_since(start),'publicado':raw,'normalizado':expected})
    return len(expected)


def verify(doc,source):
    code=doc['materia']['codigo'];sid=doc['fuentes'][0]['id'];scope=sid==SOURCE_SCOPE
    first=source.position;ids=[];origins=reference_count=saber_count=criteria_count=0

    def origin(item,start):
        nonlocal origins
        expected={'fuenteRef':sid,'paginas':source.pages_since(start)}
        assert item['procedencia']==expected,(code,item['id'],item['procedencia'],expected)
        ids.append(item['id']);origins+=1

    def text(value,context):
        value=published_final(value,'eso',code,context.get('id'))
        full=compact(value)
        if not source.text.startswith(full,source.position) and value.endswith('.') and source.text.startswith(compact(value[:-1]),source.position):
            PUNCTUATION_EVENTS.append({'materia':code,**context})
            value=value[:-1]
        source.take(value)

    source.take(doc['materia']['nombre']['es'].upper())
    for paragraph in doc['introduccion']['es']:source.take(paragraph)
    source.take('CURRÍCULO DEL ÁMBITO' if scope else 'Currículo de la materia');source.period()
    source.prefix(r'Competencias[Ee]specíficas');source.period()
    for ce in doc['competenciasEspecificas']:
        start=source.position
        statement=ce['enunciado']['es']
        if (code,ce['id']) in {('MUS','ce-4'),('TAE','ce-3')}:statement=statement[:-1]
        source.take(ce['codigoOficial']+'.'+statement)
        for paragraph in ce.get('descripcion',{}).get('es',[]):source.take(paragraph)
        source.prefix(r'Estacompetencia(?:específica)?seconectaconlossiguientesdescriptores(?:operativos)?(?:de[l]?Perfildesalida)?[:;]')
        reference_count+=refs(source,ce['descriptoresOperativosRefs'],{'materia':code,'elemento':'competencia','codigo':ce['codigoOficial']})
        origin(ce,start)
    for dev in doc['desarrollos']:
        course=dev['curso'];variant=dev.get('variante',{}).get('codigo')
        label=COURSES[course-2 if scope else course]
        start=source.position
        has_label=source.text.startswith(compact(label),source.position)
        if has_label:source.take(label)
        if variant:
            source.take('OPCIÓN '+variant.upper())
            assert dev['variante']['procedencia']=={'fuenteRef':sid,'paginas':source.pages_since(start)}
        elif len(doc['desarrollos'])>1 and not has_label:
            assert (code,course)==('FYQ',3),(code,course,'falta rótulo de curso')
        source.take('Criterios de evaluación');source.period()
        previous=None
        for criterion in dev['criteriosEvaluacion']:
            number=criterion['codigoOficial'].split('.')[0]
            if number!=previous:
                original='5' if code=='LU' and number=='4' else number
                source.prefix(r'(?i)Competenciaespecífica'+original);source.period();previous=number
            start=source.position
            source.take(criterion['codigoOficial']);source.period()
            text(criterion['texto']['es'],{'elemento':'criterio','codigo':criterion['codigoOficial'],'id':criterion['id'],'curso':course,'paginas':criterion['procedencia']['paginas']})
            if (code,course,criterion['codigoOficial'])!=('FOPP',4,'5.6'):source.take('(')
            reference_count+=refs(source,criterion['descriptoresOperativosRefs'],{'materia':code,'elemento':'criterio','curso':course,'variante':variant,'codigo':criterion['codigoOficial']})
            if (code,course,criterion['codigoOficial'])!=('LCL',4,'6.3'):source.take(')')
            source.period();origin(criterion,start)
            assert criterion['competenciaEspecificaRef']=='ce-'+number and not criterion['saberesBasicosRefs']
            criteria_count+=1
        source.take('Contenidos');source.period()
        for block in dev['bloquesSaberes']:
            grammar=code in {'LE','SLE','LCC'} and block['codigo']=='D'
            if not grammar:
                source.prefix(r'-*')
                source.take('D' if (code,course,block['codigo'])==('AP',3,'E') else block['codigo']);source.period()
            source.take(block['nombre']['es']);source.period()
            if (code,course,block['codigo'])==('AP',3,'E'):source.take(':')
            for part in block.get('apartados',[block]):
                if part is not block:
                    if not grammar:source.take(part['codigo']);source.period()
                    source.take(part['nombre']['es']);source.period()
                for item in part['saberes']:
                    start=source.position
                    if 'numeracionFuente' in item:source.take(item['numeracionFuente']+'.')
                    elif not grammar and (code,course,block['codigo'])!=('AP',3,'E'):source.take('-')
                    value=item['texto']['es']
                    if code=='ALS':value=re.sub(r'[-−–]', '-',value)
                    text(value,{'elemento':'contenido','id':item['id'],'paginas':item['procedencia']['paginas']});origin(item,start);saber_count+=1
        source.prefix(r'-*')
    assert len(ids)==len(set(ids)),code
    pages=source.pages_since(first)
    assert doc['fuentes'][0]['paginasMateria']=={'desde':pages[0],'hasta':pages[-1]},(code,pages)
    return {'materia':code,'competencias':len(doc['competenciasEspecificas']),'desarrollos':len(doc['desarrollos']),'criterios':criteria_count,'contenidos':saber_count,'procedencias':origins,'referenciasDescriptor':reference_count}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--packages',type=Path);ap.add_argument('--report',type=Path);args=ap.parse_args()
    if args.packages:sys.path.insert(0,str(args.packages.resolve()))
    import jsonschema
    catalog=json.loads((ROOT/'sources/es-cl/normativa/catalogo.json').read_text(encoding='utf-8'))
    validator=jsonschema.Draft202012Validator(json.loads((ROOT/'schemas/materia.schema.json').read_text(encoding='utf-8')),format_checker=jsonschema.FormatChecker())
    documents=[json.loads(p.read_text(encoding='utf-8')) for p in (ROOT/'data/es-cl/eso/materias').glob('*.json')]
    reviewed={'BYG','CM','CL','CR','CC','CCL','DIG','EE'};counts=[]
    for sid,first,last in [(SOURCE_SUBJECT,183,671),(SOURCE_SCOPE,15,83)]:
        src=next(s for s in catalog['documentos'] if s['id']==sid);pdf=ROOT/'sources/es-cl/normativa'/src['archivo']
        assert hashlib.sha256(pdf.read_bytes()).hexdigest()==src['sha256']
        pages=[body(p) for p in base.raw_pages(pdf,first,last)]
        if sid==SOURCE_SUBJECT:
            repeated=compact('TERCER CURSO Criterios de evaluación')
            index=266-first
            if pages[index].endswith(repeated):
                # La página 266 contiene una copia recortada/oculta al pie.
                # La imagen muestra el título completo solo al comenzar 267.
                assert any(t=='TERCER' and ymin>760 for t,x,y,ymin in base.bbox_words(pdf,266))
                assert any(t=='TERCER' and ymin<100 for t,x,y,ymin in base.bbox_words(pdf,267))
                pages[index]=pages[index][:-len(repeated)]
        source=base.Source(pages,first=first)
        if sid==SOURCE_SUBJECT:
            marker=compact('EDUCACIÓN EN VALORES CÍVICOS Y ÉTICOS');assert source.text.count(marker)==1
            source.position=source.text.index(marker)
        else:source.take('ANEXO III ÁMBITOS ESPECÍFICOS DEL PROGRAMA DE DIVERSIFICACIÓN CURRICULAR')
        subset=sorted([d for d in documents if d['fuentes'][0]['id']==sid and d['materia']['codigo'] not in reviewed],key=lambda d:d['fuentes'][0]['paginasMateria']['desde'])
        for document in subset:
            validator.validate(document)
            assert document['revision']['estado']=='revisado' and document['revision']['fuenteComprobada']
            result=verify(document,source);counts.append(result);print(json.dumps(result,ensure_ascii=False),flush=True)
        # Algunas páginas incluyen objetos de la siguiente hoja fuera de su
        # zona visible. La frontera del anexo III es el encabezado del IV.
        assert source.position==len(source.text) or source.text[source.position:].startswith('ANEXOIVMAPA'),(sid,source.text[source.position:source.position+300])
    assert len(counts)==31
    result={'recuentos':counts,'referenciasNormalizadas':REFERENCE_EVENTS,'puntuacionNormalizada':PUNCTUATION_EVENTS,'erroresDeEsquema':0,'diferenciasDeCobertura':0}
    if args.report:args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:sum(c[key] for c in counts) for key in counts[0] if key!='materia'},ensure_ascii=False))

if __name__=='__main__':main()
