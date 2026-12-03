"""Coteja los mapas de competencias de ESO y los mapas criteriales de Diversificación."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
VALID={f'{p}{i}' for p,n in [('CCL',5),('CP',3),('STEM',5),('CD',5),('CPSAA',5),('CC',4),('CE',3),('CCEC',4)] for i in range(1,n+1)}
TICKS={'\uf0fc','✓','✔'}
SUBJECT_PAGES={672:['BYG','CL'],673:['CM','CR'],674:['CC','CCL'],675:['DIG','EE'],676:['EVCE','EFIN'],677:['EF','EPVA'],678:['EA','FYQ'],679:['FEE','FOPP'],680:['GH','GE'],681:['IAEE'],682:['LC','LAT'],683:['LCL'],684:['LE'],685:['LCC','LU'],686:['MAT','MUS'],687:['PI','RP'],688:['SLE','TAE'],689:['TAP','TEM'],690:['TF','TEC'],691:['TYD']}

EXPECTED_DIFFERENCES=[{'materia': 'BYG',
  'elemento': 'competencia',
  'codigo': '3',
  'paginaMapa': 672,
  'mapa': ['CCL1',
           'CCL2',
           'CCL3',
           'CP1',
           'STEM1',
           'STEM2',
           'STEM3',
           'STEM4',
           'CD1',
           'CD2',
           'CD3',
           'CPSAA1',
           'CPSAA3',
           'CPSAA4',
           'CE1',
           'CE3'],
  'lista': ['CCL1',
            'CCL2',
            'CCL3',
            'CP1',
            'STEM1',
            'STEM2',
            'STEM3',
            'STEM4',
            'CD1',
            'CD2',
            'CD3',
            'CPSAA1',
            'CPSAA3',
            'CPSAA4',
            'CE1',
            'CE3',
            'CCEC3']},
 {'materia': 'GH',
  'elemento': 'competencia',
  'codigo': '3',
  'paginaMapa': 680,
  'mapa': ['CCL1',
           'CCL2',
           'CCL3',
           'STEM3',
           'STEM4',
           'STEM5',
           'CD1',
           'CD2',
           'CD3',
           'CPSAA3',
           'CC3',
           'CC4',
           'CE1',
           'CCEC1'],
  'lista': ['CCL1',
            'CCL3',
            'CCL5',
            'STEM3',
            'STEM4',
            'STEM5',
            'CD1',
            'CD2',
            'CD3',
            'CPSAA3',
            'CC3',
            'CC4',
            'CE1',
            'CCEC1']},
 {'materia': 'LE',
  'elemento': 'competencia',
  'codigo': '1',
  'paginaMapa': 684,
  'mapa': ['CCL2', 'CCL3', 'CCL4', 'CP1', 'CP2', 'STEM1', 'CD1', 'CPSAA5', 'CCEC2'],
  'lista': ['CCL2', 'CCL3', 'CCL4', 'CP1', 'CP2', 'STEM1', 'CD1', 'CPSAA5', 'CE1', 'CCEC2']},
 {'materia': 'LCC',
  'elemento': 'competencia',
  'codigo': '4',
  'paginaMapa': 685,
  'mapa': ['CCL3', 'CCL5', 'CP1', 'CP2', 'STEM1', 'CD2', 'CPSAA1', 'CPSAA5'],
  'lista': ['CCL3', 'CP1', 'CP2', 'STEM1', 'CD2', 'CPSAA1', 'CPSAA5']},
 {'materia': 'LCC',
  'elemento': 'competencia',
  'codigo': '5',
  'paginaMapa': 685,
  'mapa': ['CCL5', 'CP3', 'CPSAA1', 'CPSAA3', 'CC3', 'CCEC1', 'CCEC2', 'CCEC4'],
  'lista': ['CCL5', 'CP3', 'CPSAA1', 'CPSAA3', 'CC3', 'CCEC1', 'CCEC4']},
 {'materia': 'MAT',
  'elemento': 'competencia',
  'codigo': '3',
  'paginaMapa': 686,
  'mapa': ['CCL1', 'STEM1', 'STEM2', 'CD1', 'CD2', 'CD5', 'CE3'],
  'lista': ['CCL1', 'CCL2', 'STEM1', 'STEM2', 'CD1', 'CD2', 'CD5', 'CE3']},
 {'materia': 'MUS',
  'elemento': 'competencia',
  'codigo': '1',
  'paginaMapa': 686,
  'mapa': ['CCL1',
           'CCL2',
           'CCL3',
           'CP2',
           'CP3',
           'STEM5',
           'CD1',
           'CD2',
           'CPSAA1',
           'CPSAA3',
           'CC1',
           'CE1',
           'CCEC1',
           'CCEC2'],
  'lista': ['CCL1',
            'CCL2',
            'CCL3',
            'CP2',
            'CP3',
            'STEM5',
            'CD1',
            'CD2',
            'CPSAA1',
            'CPSAA3',
            'CC1',
            'CCEC1',
            'CCEC2']},
 {'materia': 'TAE',
  'elemento': 'competencia',
  'codigo': '3',
  'paginaMapa': 688,
  'mapa': ['CCL1', 'CCL2', 'CPSAA5'],
  'lista': ['CCL1', 'CCL2', 'CP3', 'CPSAA5']}]
EXPECTED_COVERAGE=[{'materia': 'ALS', 'curso': 3, 'soloMapa': ['6.3'], 'soloLista': ['6.2']}]


def words(pdf,page):
    raw=subprocess.check_output(['pdftotext','-bbox','-enc','UTF-8','-f',str(page),'-l',str(page),str(pdf),'-'],encoding='utf-8')
    raw=re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',raw)
    result=[]
    for w in ET.fromstring(raw).iter('{http://www.w3.org/1999/xhtml}word'):
        t=w.text or '';x0,y0,x1,y1=[float(w.attrib[a]) for a in ['xMin','yMin','xMax','yMax']]
        if t and set(t)<=TICKS:
            for i,char in enumerate(t):result.append((char,x0+(i+.5)*(x1-x0)/len(t),(y0+y1)/2,y0))
        else:result.append((t,(x0+x1)/2,(y0+y1)/2,y0))
    if page==84 and '1332' in pdf.name:
        # La hoja conserva una matriz anterior oculta bajo la visible.
        # La matriz visible usa ✓ y la misma retícula que las hojas 85–86.
        grid={t:x for t,x,y,k in words(pdf,85) if t in VALID}
        assert len(grid)==34 and sum(t=='✓' for t,x,y,k in result)==115
        result=[w for w in result if w[0]!='\uf0fc' and not (w[0] in VALID and abs(w[1]-grid[w[0]])>.15) and not (w[0].isdigit() and 1<=int(w[0])<=10 and abs(w[1]-196.052)<1)]
    return result


def title_position(data,name):
    for text,x,y,ymin in data:
        if text.casefold()!=name.split()[0].casefold() or x<150 or ymin<85:continue
        row=' '.join(t for t,x,y,top in sorted(data,key=lambda w:w[1]) if abs(top-ymin)<1)
        if row.casefold()==name.casefold():return ymin
    raise AssertionError(('título no localizado',name))


def read_table(data,top,bottom,criteria=False):
    table=[w for w in data if top<w[3]<bottom]
    cols=sorted((x,t) for t,x,y,_ in table if t in VALID and (not criteria or x>200))
    assert len(cols)==34,('columnas',len(cols),cols)
    if criteria:
        rows=sorted((y,t) for t,x,y,_ in table if re.fullmatch(r'\d+\.\d+',t) and 60<x<cols[0][0])
    else:rows=sorted((y,t) for t,x,y,_ in table if t.isdigit() and 1<=int(t)<=10 and 60<x<cols[0][0])
    assert rows,('filas ausentes',top,bottom)
    result={label:[] for y,label in rows};assigned=0
    assert len(result)==len(rows),('filas repetidas',rows)
    for t,x,y,_ in table:
        if t not in TICKS:continue
        row_y,label=min(rows,key=lambda row:abs(row[0]-y))
        assert abs(row_y-y)<12,('marca alejada de fila',t,x,y,row_y,label)
        col_x,code=min(cols,key=lambda col:abs(col[0]-x))
        assert abs(col_x-x)<10,('marca alejada de columna',x,col_x,code)
        assert code not in result[label],('marca duplicada',label,code)
        result[label].append(code);assigned+=1
    return {label:sorted(codes,key=lambda code:next(x for x,c in cols if c==code)) for label,codes in result.items()},assigned


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--report',type=Path);args=ap.parse_args()
    docs={d['materia']['codigo']:d for p in (ROOT/'data/es-cl/eso/materias').glob('*.json') if (d:=json.loads(p.read_text(encoding='utf-8')))}
    subject=ROOT/'sources/es-cl/normativa/eso/2022-09-29-decreto-39-2022-curriculo-eso.pdf'
    scope=ROOT/'sources/es-cl/normativa/eso/2023-11-14-orden-edu-1332-2023-diversificacion.pdf'
    differences=[];row_count=marks=matrices=0
    for pdf,slots in [(subject,SUBJECT_PAGES),(scope,{84:['ACT'],85:['ALS'],86:['AP']})]:
        for page,codes in slots.items():
            data=words(pdf,page)
            titles=[title_position(data,docs[c]['materia']['nombre']['es']) for c in codes]
            for i,code in enumerate(codes):
                try:refs,n=read_table(data,titles[i],titles[i+1] if i+1<len(titles) else 805 if pdf==subject else 570)
                except AssertionError as error:raise AssertionError((page,code,error.args)) from error
                expected={ce['codigoOficial']:ce['descriptoresOperativosRefs'] for ce in docs[code]['competenciasEspecificas']}
                assert set(refs)==set(expected),(code,set(refs),set(expected))
                for number,listed in expected.items():
                    if set(refs[number])!=set(listed):differences.append({'materia':code,'elemento':'competencia','codigo':number,'paginaMapa':page,'mapa':refs[number],'lista':listed})
                row_count+=len(refs);marks+=n;matrices+=1
    criteria_count=criteria_marks=0;coverage=[]
    for code,course,pages in [('ACT',3,[87,88]),('ALS',3,[89,90]),('AP',3,[91,92]),('ACT',4,[93,94]),('ALS',4,[95,96]),('AP',4,[97,98])]:
        collected={};page_by_row={}
        for page in pages:
            data=words(scope,page);table,n=read_table(data,85,570,True)
            assert not set(table)&set(collected),(code,course,page)
            collected.update(table);page_by_row.update({k:page for k in table});criteria_marks+=n
        dev=next(v for v in docs[code]['desarrollos'] if v['curso']==course)
        expected={c['codigoOficial']:c['descriptoresOperativosRefs'] for c in dev['criteriosEvaluacion']}
        if set(collected)!=set(expected):coverage.append({'materia':code,'curso':course,'soloMapa':sorted(set(collected)-set(expected)),'soloLista':sorted(set(expected)-set(collected))})
        if (code,course)==('ALS',3):
            assert '6.3' in collected and '6.2' not in collected
            assert set(collected['6.3'])==set(expected['6.2'])
            collected['6.2']=collected.pop('6.3');page_by_row['6.2']=page_by_row.pop('6.3')
        assert set(collected)==set(expected),(code,course)
        for number,listed in expected.items():
            if number in collected and set(collected[number])!=set(listed):differences.append({'materia':code,'elemento':'criterio','curso':course,'codigo':number,'paginaMapa':page_by_row[number],'mapa':collected[number],'lista':listed})
        criteria_count+=len(collected)
    result={'matricesCompetencias':matrices,'filasCompetencias':row_count,'marcasCompetencias':marks,'filasCriterios':criteria_count,'marcasCriterios':criteria_marks,'diferenciasCobertura':coverage,'discrepancias':differences}
    assert matrices==39 and row_count==228 and marks==2179 and criteria_count==133 and criteria_marks==930
    assert differences==EXPECTED_DIFFERENCES and coverage==EXPECTED_COVERAGE
    if args.report:args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':main()
