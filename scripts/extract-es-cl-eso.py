"""Extrae las materias de ESO y los ámbitos de Diversificación de Castilla y León."""
from __future__ import annotations
import argparse
from collections import Counter
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import re
import sys
from es_cl_final_changes import apply_final_changes
import fitz
ROOT = Path(__file__).resolve().parents[1]
NORMATIVE = ROOT / 'sources/es-cl/normativa'
DEST = ROOT / 'data/es-cl/eso/materias'
SOURCE_ID = 'es-cl-eso-decreto-39-2022'
AREAS = (
 ('biologia-y-geologia','Biología y Geología','BYG',[1,3,4]),
 ('conocimiento-de-las-matematicas','Conocimiento de las Matemáticas','CM',[1,2,3,4]),
 ('conocimiento-del-lenguaje','Conocimiento del Lenguaje','CL',[1,2,3,4]),
 ('control-y-robotica','Control y Robótica','CR',[3]),
 ('cultura-cientifica','Cultura Científica','CC',[4]),
 ('cultura-clasica','Cultura Clásica','CCL',[2,4]),
 ('digitalizacion','Digitalización','DIG',[4]),
 ('economia-y-emprendimiento','Economía y Emprendimiento','EE',[4]),
)
COURSES = {'PRIMER CURSO':1,'SEGUNDO CURSO':2,'TERCER CURSO':3,'CUARTO CURSO':4}
VALID_DESCRIPTORS = {f'{p}{i}' for p,n in [('CCL',5),('CP',3),('STEM',5),('CD',5),('CPSAA',5),('CC',4),('CE',3),('CCEC',4)] for i in range(1,n+1)}
DESCRIPTOR_ALIASES = {'STEM1STEM2':'STEM1,STEM2', 'CD4CPSAA4':'CD4,CPSAA4', 'CCPSAA3':'CPSAA3', 'CCL1CCL2':'CCL1,CCL2'}
DESCRIPTOR_ALIASES.update({'CE2yCE3':'CE2,CE3','CE1yCE3':'CE1,CE3','CEC1':'CCEC1','CEC3':'CCEC3','CCCL1':'CCL1','CPAA4':'CPSAA4','CPSSA4':'CPSAA4','CCEC1.CCEC2':'CCEC1,CCEC2','CCL2.STEM2':'CCL2,STEM2','CCEC1CCEC3':'CCEC1,CCEC3','STEM4CD1':'STEM4,CD1'})
DESCRIPTOR_ALIASES['STEAM2']='STEM2'
DESCRIPTOR_ALIASES.update({'CD2CD3':'CD2,CD3','CP2.CD1':'CP2,CD1'})
DESCRIPTOR_ALIASES.update({'CPSAA4CPSAA5':'CPSAA4,CPSAA5','CEPSAA5':'CPSAA5'})
DESCRIPTOR_ALIASES.update({'CEPSAA3':'CPSAA3','CEPSAA4':'CPSAA4'})
DESCRIPTOR_ALIASES['CCL3.CP2']='CCL3,CP2'
CRITERIA_PERIODS={'cri-1-1-3','cri-1-2-2','cri-3-2-2','cri-4-3-3','cri-4-5-1','cri-4-5-3'}
SABER_PERIODS={'CM.1.B.1.02','CM.2.A.4.02','CL.2.B.04','CL.2.B.06','CL.3.B.04','CL.3.B.05','EE.4.D.07'}

@dataclass(frozen=True)
class Line:
    page: int
    text: str
    x: float
    y: float
    bold: bool
    new_paragraph: bool = False
    table: bool = False


def orient(page):
    directions = Counter(tuple(line['dir']) for block in page.get_text('dict')['blocks']
                         for line in block.get('lines', []) if any(s['text'].strip() for s in line['spans']))
    if directions.most_common(1)[0][0] == (0., -1.) and page.rotation != 90:
        # Ajusta una posible diferencia entre el giro del texto y el de la página
        # solo en memoria; el PDF original se conserva.
        page.set_rotation(90)
    return page.rotation_matrix


def page_rows(page, number: int, clip=None) -> list[Line]:
    matrix = orient(page)
    fragments = []
    for block in page.get_text('dict')['blocks']:
        for row in block.get('lines', []):
            spans = [s for s in row['spans'] if s['text'].strip()]
            # Los fragmentos que solo contienen espacios también separan palabras.
            text = ' '.join(''.join(s['text'] for s in row['spans']).split())
            text = re.sub(r'\(\s+\)', '()', text)
            box = fitz.Rect(row['bbox']) * matrix
            if not text or box.y0 < 80 or text.startswith(('CV: BOCYL', 'http://bocyl', 'D.L.:')):
                continue
            if clip and not fitz.Rect(clip).contains(box.tl + (box.br - box.tl) * .5):
                continue
            fragments.append((box.y0, box.x0, text, all('Bold' in s['font'] for s in spans)))
    rows = []
    for y, x, text, bold in sorted(fragments):
        if rows and abs(rows[-1][0] - y) < 2.7:
            rows[-1][1].append((x, text, bold))
        else:
            rows.append([y, [(x, text, bold)]])
    result = []
    for y, parts in rows:
        parts.sort()
        x = parts[0][0]
        text = ' '.join(t for _, t, _ in parts)
        bold = all(b for _, _, b in parts)
        result.append(Line(number, text, x, y, bold))
    return result


def source_lines(pdf) -> list[Line]:
    result = []
    for number in range(66, 184):
        page = pdf[number - 1]
        orient(page)
        if page.rotation == 90:
            result.append(Line(number, '[[TABLA]]', 0, 0, False, table=True))
            continue
        for line in page_rows(page, number):
            previous = result[-1] if result else None
            new = not previous or (previous.page == number and (line.y - previous.y > 17 or line.bold != previous.bold))
            if previous and previous.page != number:
                new = line.bold or previous.text.endswith(('.', ':')) or line.x > 115
                if line.text[0].islower():
                    new = False
            result.append(replace(line, new_paragraph=new))
    return result


def joined(lines: list[Line]) -> str:
    assert lines
    return re.sub(r'(?<=\w)\s*-\s+(?=\w)', '-', ' '.join(l.text for l in lines))


def provenance(lines: list[Line]) -> dict:
    assert lines
    return {'fuenteRef': SOURCE_ID, 'paginas': sorted({l.page for l in lines})}


def paragraphs(lines: list[Line]) -> list[str]:
    groups = []
    for line in lines:
        if not groups or line.new_paragraph:
            groups.append([])
        groups[-1].append(line)
    return [joined(group) for group in groups]


def heading(lines: list[Line], label: str) -> int:
    matches = [i for i, l in enumerate(lines) if l.text.rstrip('.').casefold() == label.casefold()]
    assert len(matches) == 1, (label, matches)
    return matches[0]


def descriptors(text: str, where) -> list[str]:
    text = re.sub(r'\s+', '', text).strip('.,')
    text = re.sub(r'(?<=\d)y(?=[A-Z])',',',text)
    text=','.join(DESCRIPTOR_ALIASES.get(token,token) for token in text.split(','))
    values = [token for token in text.split(',') if token]
    assert set(values) <= VALID_DESCRIPTORS, (where, values, set(values) - VALID_DESCRIPTORS)
    return list(dict.fromkeys(values))


def competencies(lines: list[Line], code: str) -> list[dict]:
    starts = [(i, int(m[1])) for i, l in enumerate(lines) if (m := re.match(r'^(\d+)\.\s*', l.text))]
    assert [n for _, n in starts] == list(range(1, len(starts) + 1)), (code, starts)
    result = []
    for index, (start, number) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        section = lines[start:end]
        refs_at = [i for i, line in enumerate(section) if re.match(r'Esta competencia(?: específica)? se conecta', line.text)]
        assert len(refs_at) == 1, (code, number, refs_at)
        ref = refs_at[0]
        statement, *description = paragraphs(section[:ref])
        if (code,number) in {('MUS',4),('TAE',3)} and not statement.endswith('.'):statement+='.'
        assert description and statement.endswith('.'), (code, number, statement)
        reference = re.fullmatch(r'Esta competencia(?: específica)? se conecta con los siguientes descriptores(?: operativos)?(?: de[l]? Perfil\s*de salida)?[:;]\s*(.+)', joined(section[ref:]))
        assert reference, (code, number, joined(section[ref:]))
        refs = descriptors(reference[1], (code, number, section[ref].page))
        result.append(dict(id=f'ce-{number}', codigoOficial=str(number),
                           enunciado={'es': re.sub(r'^\d+\.\s*', '', statement)}, descripcion={'es': description},
                           descriptoresOperativosRefs=refs, procedencia=provenance(section)))
    return result


def criteria(lines: list[Line], area: str, course: int, expected: int) -> list[dict]:
    headers, groups = [], []
    for line in lines:
        if m := re.fullmatch(r'Competencia específica\s*(\d+)\.?', line.text, flags=re.I):
            number=int(m[1])
            if (area,course,number)==('LU',4,5):number=4
            headers.append(number)
        elif m := re.fullmatch(r'(\d+\.\d+)\.?\s*([^\W\d_].*)', line.text):
            code, value = m.groups()
            assert headers and int(code.split('.')[0]) == headers[-1], (area, course, line.page, line.text, headers)
            groups.append((code, [replace(line, text=value)]))
        else:
            assert groups, (area, course, line.page, line.text)
            groups[-1][1].append(line)
    assert headers and headers==sorted(set(headers)) and set(headers)<=set(range(1,expected+1)), (area, course, headers, expected)
    assert len(set(c for c, _ in groups)) == len(groups), (area, course, [c for c, _ in groups])
    result = []
    for code, words in groups:
        full = joined(words)
        if (area,course,code)==('FOPP',4,'5.6'):
            assert full.endswith(' CCL3, CC3)'),full
            full=full[:-len(' CCL3, CC3)')]+' (CCL3, CC3)'
        if (area,course,code)==('LCL',4,'6.3'):
            assert full.endswith('CC2, CC3, CE3'),full
            full+=')'
        m = re.fullmatch(r'(.+?)\s*\(([^()]*)\)\.?', full)
        assert m, (area, course, code, full)
        text, refs = m.groups()
        refs = descriptors(refs, (area, course, code, words[0].page))
        result.append(dict(id=f'cri-{course}-{code.replace(".", "-")}', codigoOficial=code,
                           competenciaEspecificaRef=f'ce-{code.split(".")[0]}', texto={'es': text.strip()},
                           descriptoresOperativosRefs=refs, saberesBasicosRefs=[], procedencia=provenance(words)))
    return result


def saber(words: list[Line], identifier: str) -> dict:
    return dict(id=identifier, codigoOficial=None, texto={'es': joined(words)}, procedencia=provenance(words))


def knowledge(lines: list[Line], code: str, course: int) -> list[dict]:
    blocks = []
    for line in lines:
        if (code,course,line.text)==('LCC',2,'AComunicación.'):line=replace(line,text='A. Comunicación.')
        if line.table:
            continue
        if m := re.fullmatch(r'([A-ZÑ])(?:\.\s*|\s+)(.+)', line.text):
            letter, name = m.groups()
            if code=='AP' and course==3 and letter=='D' and name.startswith('Tecnología sostenible'):letter='E'
            assert letter not in {b['letter'] for b in blocks}, (line.page, line.text)
            blocks.append(dict(letter=letter, name=[replace(line, text=name)], parts=[], items=[]))
            continue
        assert blocks, (code, course, line.page, line.text)
        block = blocks[-1]
        part_text = re.sub(r'^[-−–]\s+(?=\d+\.)', '', line.text)
        if line.x < 118 and (m := re.fullmatch(r'(\d+(?:\.\d+)*)\.\s+([^\W\d_].*)', part_text)):
            number, title = m.groups()
            assert not block['items'], (code, course, line.page, line.text)
            block['parts'].append(dict(number=number, name=[replace(line, text=title)], items=[]))
            continue
        container = block['parts'][-1] if block['parts'] else block
        if line.x < (128 if code in {'LE','SLE','LCC','MUS','ACT','ALS','AP'} else 118) and (m := re.fullmatch(r'[-−–]\s+(.+)', line.text)):
            container['items'].append([replace(line, text=m[1])])
        elif line.x < 118 and line.text in {'-', '−', '–'}:
            # Viñeta vacía sin contenido: se conserva como particularidad de formato en el cotejo.
            continue
        else:
            (container['items'][-1] if container['items'] else container['name']).append(line)
    result = []
    for b in blocks:
        block = dict(codigo=b['letter'], nombre={'es': joined(b['name']).rstrip('.')})
        if b['parts'] and all(not p['items'] for p in b['parts']):
            block['saberes']=[]
            for position,part in enumerate(b['parts'],1):
                item=saber(part['name'],f'{code}.{course}.{b["letter"]}.{position:02d}')
                item['numeracionFuente']=part['number'];block['saberes'].append(item)
        elif b['parts']:
            block['apartados'] = []
            for position, part in enumerate(b['parts'], 1):
                assert part['items'], (code, course, part)
                block['apartados'].append(dict(codigo=part['number'], nombre={'es': joined(part['name']).rstrip('.')},
                    saberes=[saber(words, f'{code}.{course}.{b["letter"]}.{position}.{n:02d}') for n, words in enumerate(part['items'], 1)]))
        else:
            if not b['items'] and (code,course,b['letter'])==('AP',3,'E'):
                title,body=b['name'][0].text.split(':',1)
                block['nombre']={'es':title.strip()}
                block['saberes']=[saber([replace(b['name'][0],text=body.strip())]+b['name'][1:],f'{code}.{course}.E.01')]
            else:
                assert b['items'], (code, course, b['letter'])
                block['saberes'] = [saber(words, f'{code}.{course}.{b["letter"]}.{n:02d}') for n, words in enumerate(b['items'], 1)]
        result.append(block)
    return result


def apply_editorial_changes(document):
    """Aplica las decisiones confirmadas por el usuario el 3 de diciembre de 2026."""
    area=document['materia']['codigo']
    changes={
        'CM':('ce-4','enunciado','procedimientos información','procedimientos, información'),
        'CL':('ce-4','descripcion','desde un lectura','desde una lectura'),
    }
    if area in changes:
        identifier,field,old,new=changes[area]
        ce=next(c for c in document['competenciasEspecificas'] if c['id']==identifier)
        if field=='enunciado':
            assert ce[field]['es'].count(old)==1
            ce[field]['es']=ce[field]['es'].replace(old,new)
        else:
            assert sum(p.count(old) for p in ce[field]['es'])==1
            ce[field]['es']=[p.replace(old,new) for p in ce[field]['es']]
    for dev in document['desarrollos']:
        for criterion in dev['criteriosEvaluacion']:
            if area=='BYG' and criterion['id'] in CRITERIA_PERIODS:
                assert not criterion['texto']['es'].endswith('.')
                criterion['texto']['es']+='.'
        for block in dev['bloquesSaberes']:
            for part in block.get('apartados',[block]):
                for item in part['saberes']:
                    if item['id'] in SABER_PERIODS:
                        assert not item['texto']['es'].endswith('.')
                        item['texto']['es']+='.'
                    if item['id']=='DIG.4.D.04':
                        assert item['texto']['es'].startswith('-Comercio')
                        item['texto']['es']=item['texto']['es'][1:]


def extract():
    cat=json.loads((NORMATIVE/'catalogo.json').read_text(encoding='utf-8'))
    src=next(s for s in cat['documentos'] if s['id']==SOURCE_ID)
    path=NORMATIVE/src['archivo']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==src['sha256']
    pdf=fitz.open(path);lines=source_lines(pdf)
    def locate(name):
        found=[]
        for i,line in enumerate(lines):
            if not line.text.isupper():continue
            for count in range(1,4):
                if ' '.join(x.text for x in lines[i:i+count])==name.upper():found.append((i,count))
        assert len(found)==1,(name,found)
        return found[0]
    starts=[locate(name) for _,name,_,_ in AREAS]+[locate('Educación en Valores Cívicos y Éticos')]
    result=[]
    for index,(slug,name,code,courses) in enumerate(AREAS):
        first,title_lines=starts[index];last=starts[index+1][0]
        area=lines[first+title_lines:last]
        curriculum=heading(area,'Currículo de la materia')
        ce_start=heading(area[curriculum:],'Competencias específicas')+curriculum
        course_starts=[(i,COURSES[l.text],True) for i,l in enumerate(area) if l.text in COURSES]
        if not course_starts:
            first_criteria=heading(area[ce_start:],'Criterios de evaluación')+ce_start
            assert courses==[4],(name,courses)
            course_starts=[(first_criteria,4,False)]
        assert [c for _,c,_ in course_starts]==courses,(code,course_starts)
        specific=competencies(area[ce_start+1:course_starts[0][0]],code)
        developments=[]
        for i,(start,course,labeled) in enumerate(course_starts):
            end=course_starts[i+1][0] if i+1<len(course_starts) else len(area)
            section=area[start+int(labeled):end]
            assert section[0].text=='Criterios de evaluación',(code,course,section[0])
            content=heading(section,'Contenidos')
            developments.append(dict(curso=course,criteriosEvaluacion=criteria(section[1:content],code,course,len(specific)),bloquesSaberes=knowledge(section[content+1:],code,course)))
        notes=[
            'Las competencias específicas son comunes a los cursos de la materia. Los criterios y contenidos conservan la secuenciación publicada.',
            'Los cursos y el carácter de la oferta se corresponden con los artículos 15 y 16. Los capítulos de curso único sin rótulo de curso se asignan según esos artículos.',
            'Las abreviaturas de materia y los identificadores individuales de contenidos son internos del proyecto. Los contenidos publicados con viñetas tienen codigoOficial null; se conservan los códigos de criterios y las letras y títulos de bloques.',
            'Los descriptores de las competencias se toman de sus enumeraciones narrativas; el anexo IV permite contrastarlas con los mapas. Se conservan también los descriptores publicados por criterio.',
            'La fuente no asigna contenidos directamente a criterios: saberesBasicosRefs queda vacío.',
            'La introducción conserva la presentación, las contribuciones, las explicaciones de los elementos curriculares y las orientaciones previas al currículo de la materia.',
            'La disposición final primera implanta primero y tercero en 2022/2023 y segundo y cuarto en 2023/2024.',
        ]
        if code=='CCL':
            notes.append('El artículo 15.2.b incorpora Cultura Clásica en segundo como materia optativa común, además de otra materia elegida entre las alternativas que enumera; en cuarto se elige entre las optativas del artículo 16.1.d.')
        doc={'$schema':'../../../../schemas/materia.schema.json','schemaVersion':'0.10.0','id':f'es-cl.eso.{slug}','territorio':'es-cl','etapa':'eso',
             'materia':{'codigo':code,'nombre':{'es':name},'cursos':[{'curso':c,'caracter':'obligatoria' if code=='BYG' and c in [1,3] else 'optativa'} for c in courses]},
             'vigencia':{'entradaEnVigor':'2022-10-01','aplicableDesdeCurso':'2022/2023' if any(c in [1,3] for c in courses) else '2023/2024','hasta':None,'estado':'vigente'},
             'fuentes':[{'id':SOURCE_ID,'tipo':'decreto','titulo':src['titulo'],'publicacion':'Boletín Oficial de Castilla y León','numero':src['bocyl'],'fechaPublicacion':src['fechaPublicacion'],'cve':src['codigoBocyl'],'urlOficial':src['urlOficial'],'urlVerificacion':src['urlOficial'],'anexo':'III','paginasMateria':{'desde':lines[first].page,'hasta':area[-1].page}}],
             'introduccion':{'es':paragraphs(area[:curriculum])},'competenciasEspecificas':specific,'desarrollos':developments,
             'revision':{'estado':'revisado','fuenteComprobada':True,'fechaUltimaRevision':'2026-12-03','metodo':'Extracción por coordenadas con PyMuPDF, cotejo íntegro independiente con Poppler, inspección visual y revisión humana final.','notas':notes}}
        apply_editorial_changes(doc)
        result.append(doc)
    return result


# Las materias de la primera tanda mantienen sus decisiones humanas y su estado.
extract_reviewed = extract
NEW_AREAS = (
 ('educacion-en-valores-civicos-y-eticos','Educación en Valores Cívicos y Éticos','EVCE',[3]),
 ('educacion-financiera','Educación Financiera','EFIN',[4]),
 ('educacion-fisica','Educación Física','EF',[1,2,3,4]),
 ('educacion-plastica-visual-y-audiovisual','Educación Plástica, Visual y Audiovisual','EPVA',[1,3]),
 ('expresion-artistica','Expresión Artística','EA',[4]),
 ('fisica-y-quimica','Física y Química','FYQ',[2,3,4]),
 ('formacion-para-la-empresa-y-el-empleo','Formación para la Empresa y el Empleo','FEE',[4]),
 ('formacion-y-orientacion-personal-y-profesional','Formación y Orientación Personal y Profesional','FOPP',[4]),
 ('geografia-e-historia','Geografía e Historia','GH',[1,2,3,4]),
 ('geografia-economica','Geografía Económica','GE',[4]),
 ('iniciacion-a-la-actividad-emprendedora-y-empresarial','Iniciación a la Actividad Emprendedora y Empresarial','IAEE',[3]),
 ('laboratorio-de-ciencias','Laboratorio de Ciencias','LC',[4]),
 ('latin','Latín','LAT',[4]),
 ('lengua-castellana-y-literatura','Lengua Castellana y Literatura','LCL',[1,2,3,4]),
 ('lengua-extranjera','Lengua Extranjera','LE',[1,2,3,4]),
 ('lengua-y-cultura-china','Lengua y Cultura China','LCC',[1,2,3,4]),
 ('literatura-universal','Literatura Universal','LU',[4]),
 ('matematicas','Matemáticas','MAT',[1,2,3,'4a','4b']),
 ('musica','Música','MUS',[2,3,4]),
 ('programacion-informatica','Programación Informática','PI',[4]),
 ('resolucion-de-problemas','Resolución de Problemas','RP',[3]),
 ('segunda-lengua-extranjera','Segunda Lengua Extranjera','SLE',[1,2,3,4]),
 ('taller-de-artes-escenicas','Taller de Artes Escénicas','TAE',[4]),
 ('taller-de-artes-plasticas','Taller de Artes Plásticas','TAP',[3]),
 ('taller-de-expresion-musical','Taller de Expresión Musical','TEM',[3]),
 ('taller-de-filosofia','Taller de Filosofía','TF',[4]),
 ('tecnologia','Tecnología','TEC',[4]),
 ('tecnologia-y-digitalizacion','Tecnología y Digitalización','TYD',[1,3]),
)
DIVERSIFICATION = (
 ('ambito-cientifico-tecnologico','Ámbito Científico-Tecnológico','ACT',[3,4]),
 ('ambito-linguistico-y-social','Ámbito Lingüístico y Social','ALS',[3,4]),
 ('ambito-practico','Ámbito Práctico','AP',[3,4]),
)
LANGUAGES=[('de','Alemán'),('fr','Francés'),('en','Inglés'),('it','Italiano'),('pt','Portugués')]


def all_lines(pdf,first,last):
    result=[]
    for number in range(first,last+1):
        rows=page_rows(pdf[number-1],number)
        threshold=17
        if 451<=number<=480 and SOURCE_ID.endswith('39-2022'):
            from statistics import median
            distances=[b.y-a.y for a,b in zip(rows,rows[1:]) if 9<b.y-a.y<22]
            if distances and median(distances)>15:threshold=24
        for line in rows:
            previous=result[-1] if result else None
            new=not previous or (previous.page==number and (line.y-previous.y>threshold or line.bold!=previous.bold))
            if previous and previous.page!=number:
                new=line.bold or previous.text.endswith(('.',':')) or line.x>115
                if line.text[0].islower():new=False
            result.append(replace(line,new_paragraph=new))
    return result


def grammar(lines,code,course):
    title=lines[0].text
    body=lines[1:]
    result=dict(codigo='D',nombre={'es':title})
    if code=='LCC':
        groups=[]
        for line in body:
            # Los cambios de fuente CJK y de página no son límites de contenido.
            if re.match(r'^(?:Orden básico del chino|Expresión de|Afirmación:|Negación\s*\(|Interrogación\s*\(|Exclamación:)', line.text):groups.append([])
            assert groups,(code,course,line)
            groups[-1].append(line)
        result['saberes']=[saber(words,f'{code}.{course}.D.{n:02d}') for n,words in enumerate(groups,1)]
        assert len(groups)=={1:14,2:16,3:24,4:28}[course],(course,len(groups))
        for item in result['saberes']:
            item['texto']['es']=re.sub(r'(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff，。？！；、])','',item['texto']['es'])
    else:
        starts=[(i,tag,name) for i,l in enumerate(body) for tag,name in LANGUAGES if l.text==name]
        assert [tag for _,tag,_ in starts]==[tag for tag,_ in LANGUAGES],(code,course,starts)
        result['apartados']=[]
        for position,(first,tag,name) in enumerate(starts,1):
            last=starts[position][0] if position<len(starts) else len(body)
            groups=[]
            for line in body[first+1:last]:
                if line.x<110 and re.match(r'^\d+[.)]\s*',line.text):groups.append([])
                assert groups,(code,course,name,line)
                groups[-1].append(line)
            result['apartados'].append(dict(codigo=tag,nombre={'es':name},saberes=[saber(words,f'{code}.{course}.D.{position}.{n:02d}') for n,words in enumerate(groups,1)]))
    return result


def content_blocks(lines,code,course):
    if code=='ALS':return numbered_scopes(lines,code,course)
    captions=[i for i,l in enumerate(lines) if l.text.startswith(('Estructuras sintáctico','Contenidos sintáctico'))]
    if not captions:return knowledge(lines,code,course)
    assert len(captions)==1,(code,course,captions)
    i=captions[0]
    blocks=knowledge(lines[:i],code,course)
    assert 'D' not in {b['codigo'] for b in blocks},(code,course)
    return blocks+[grammar(lines[i:],code,course)]


def numbered_scopes(lines,code,course):
    """Cada unidad numerada conserva íntegras sus viñetas subordinadas."""
    starts=[i for i,l in enumerate(lines) if re.fullmatch(r'[A-Z]\.\s+.+',l.text)]
    result=[]
    for j,start in enumerate(starts):
        end=starts[j+1] if j+1<len(starts) else len(lines)
        letter,name=lines[start].text.split('.',1);section=lines[start+1:end]
        numbered=[i for i,l in enumerate(section) if l.x<118 and re.match(r'^\d+\.\s+',l.text)]
        if not numbered:
            result+=knowledge(lines[start:end],code,course);continue
        prefix=section[:numbered[0]];title=joined([replace(lines[start],text=name.strip())]+prefix)
        block={'codigo':letter,'nombre':{'es':title.rstrip('.')},'saberes':[]}
        for k,first in enumerate(numbered):
            last=numbered[k+1] if k+1<len(numbered) else len(section)
            number,text=re.match(r'^(\d+)\.\s+(.+)',section[first].text).groups()
            words=[replace(section[first],text=text)]+section[first+1:last]
            item=saber(words,f'{code}.{course}.{letter}.{k+1:02d}')
            item['numeracionFuente']=number;block['saberes'].append(item)
        result.append(block)
    return result


def extract_new_source(source_id,specs,first,last,diversification=False):
    global SOURCE_ID
    SOURCE_ID=source_id
    src=next(s for s in json.loads((NORMATIVE/'catalogo.json').read_text(encoding='utf-8'))['documentos'] if s['id']==source_id)
    path=NORMATIVE/src['archivo'];assert hashlib.sha256(path.read_bytes()).hexdigest()==src['sha256']
    pdf=fitz.open(path);lines=all_lines(pdf,first,last)
    def locate(name):
        hits=[]
        for i,l in enumerate(lines):
            if not l.text.isupper():continue
            for count in range(1,4):
                if ' '.join(x.text for x in lines[i:i+count])==name.upper():hits.append((i,count))
        assert len(hits)==1,(name,hits)
        return hits[0]
    starts=[locate(name) for _,name,_,_ in specs]+[(len(lines),0)]
    result=[]
    for index,(slug,name,code,courses) in enumerate(specs):
        start,namespan=starts[index];end=starts[index+1][0]
        area=lines[start+namespan:end]
        curriculum=heading(area,'CURRÍCULO DEL ÁMBITO' if diversification else 'Currículo de la materia')
        ce_start=curriculum+heading(area[curriculum:],'Competencias específicas')
        criteria_starts=[i for i,l in enumerate(area) if i>ce_start and l.text.rstrip('.').casefold()=='criterios de evaluación']
        assert len(criteria_starts)==len(courses),(code,criteria_starts,courses)
        boundaries=[]
        for j,i in enumerate(criteria_starts):
            k=i;labels=[]
            while k>0 and (area[k-1].text in COURSES or area[k-1].text in ['OPCIÓN A','OPCIÓN B']):
                k-=1;labels.insert(0,area[k])
            course=int(str(courses[j])[0])
            explicit=[COURSES[l.text] for l in labels if l.text in COURSES]
            if diversification:assert explicit==[course-2],(code,course,explicit)
            elif explicit:assert explicit==[course],(code,course,explicit)
            elif len(courses)>1:assert (code,course)==('FYQ',3) or str(courses[j])=='4b',(code,course,labels)
            boundaries.append((k,i,labels))
        specific=competencies(area[ce_start+1:boundaries[0][0]],code)
        developments=[]
        for j,(boundary,i,labels) in enumerate(boundaries):
            end=boundaries[j+1][0] if j+1<len(boundaries) else len(area)
            section=area[i+1:end];at=heading(section,'Contenidos')
            course_key=courses[j];course=int(str(course_key)[0])
            content_code={'4a':'MAA','4b':'MAB'}.get(str(course_key),code)
            dev=dict(curso=course,criteriosEvaluacion=criteria(section[:at],code,course,len(specific)),bloquesSaberes=content_blocks(section[at+1:],content_code,course))
            if isinstance(course_key,str):
                variant=course_key[-1];assert any(l.text=='OPCIÓN '+variant.upper() for l in labels)
                dev['variante']={'codigo':variant,'nombre':{'es':'Opción '+variant.upper()},'procedencia':provenance(labels)}
                for criterion in dev['criteriosEvaluacion']:criterion['id']=criterion['id'].replace('cri-4-','cri-4-'+variant+'-',1)
            developments.append(dev)
        unique_courses=sorted({int(str(c)[0]) for c in courses})
        mandatory={'EF','GH','LCL','LE','MAT','TYD','EVCE'}
        def character(c):
            if diversification:return 'ambito'
            return 'obligatoria' if code in mandatory or (code=='EPVA' and c==1) or (code=='FYQ' and c in [2,3]) or (code=='MUS' and c==2) else 'optativa'
        notes=[
            'Las abreviaturas de materia y los identificadores individuales de contenidos son internos del proyecto. Se conserva la numeración oficial de los criterios y las letras y los títulos de los bloques. Los contenidos publicados sin código individual tienen codigoOficial null.',
            'Se conservan los descriptores explícitos por competencia y por criterio. Las enumeraciones narrativas se contrastan con los mapas publicados; no se inventan vínculos directos entre criterios y contenidos, por lo que saberesBasicosRefs queda vacío.',
            'La introducción conserva la presentación, las contribuciones, las explicaciones de los elementos curriculares y las orientaciones metodológicas anteriores al currículo.',
        ]
        if diversification:
            notes+=['Los cursos primero y segundo del programa se representan como tercero y cuarto de ESO. El currículo se aplica al alumnado del programa de diversificación.',
                    'La Orden entra en vigor el 30 de noviembre de 2023. Su disposición transitoria mantiene durante 2023/2024 los términos de las autorizaciones anteriores; se sitúa la aplicación ordinaria de este currículo en 2024/2025. Esta fecha de aplicación es una interpretación editorial del régimen transitorio, no una fecha de implantación expresamente fijada en el anexo.']
            if code=='AP':notes.append('Se representa el currículo autonómico publicado. El artículo 14 permite como alternativa un currículo específico de centro, sujeto a autorización; la disposición adicional segunda exige un único currículo del ámbito durante los dos cursos del programa.')
        else:notes+=['La oferta por cursos se corresponde con los artículos 15 y 16. Primero y tercero se implantan en 2022/2023 y segundo y cuarto en 2023/2024.']
        if code in {'LE','SLE','LCC'}:notes.append('D es un agrupador interno para la sección gramatical publicada sin letra de bloque, no un cuarto bloque oficial. En las lenguas extranjeras se conservan apartados por idioma con códigos internos de, fr, en, it y pt; cada unidad funcional numerada se mantiene íntegra como contenido. En Lengua y Cultura China se conserva cada párrafo gramatical, con sus caracteres y ejemplos.')
        if code=='LCC':notes.append('Lengua y Cultura China se podrá cursar en centros que lo soliciten, conforme a los artículos 15.4 y 16.3 y a las condiciones de autorización publicadas.')
        if code=='MAT':notes.append('Se conservan cinco desarrollos: primero, segundo y tercero, y las opciones A y B de cuarto mediante variante.codigo a/b. Los identificadores internos de los criterios de cuarto incorporan el segmento a/b; los contenidos usan los prefijos internos MAA y MAB para evitar colisiones. Las opciones no son exigencias simultáneas.')
        doc={'$schema':'../../../../schemas/materia.schema.json','schemaVersion':'0.10.0','id':f'es-cl.eso.{slug}','territorio':'es-cl','etapa':'eso',
             'materia':{'codigo':code,'nombre':{'es':name},'cursos':[{'curso':c,'caracter':character(c)} for c in unique_courses]},
             'vigencia':{'entradaEnVigor':'2023-11-30' if diversification else '2022-10-01','aplicableDesdeCurso':'2024/2025' if diversification else '2022/2023' if any(c in [1,3] for c in unique_courses) else '2023/2024','hasta':None,'estado':'vigente'},
             'fuentes':[{'id':source_id,'tipo':'orden' if diversification else 'decreto','titulo':src['titulo'],'publicacion':'Boletín Oficial de Castilla y León','numero':src['bocyl'],'fechaPublicacion':src['fechaPublicacion'],'cve':src['codigoBocyl'],'urlOficial':src['urlOficial'],'urlVerificacion':src['urlOficial'],'anexo':'III','paginasMateria':{'desde':lines[start].page,'hasta':area[-1].page}}],
             'introduccion':{'es':paragraphs(area[:curriculum])},'competenciasEspecificas':specific,'desarrollos':developments,
             'revision':{'estado':'revisado','fuenteComprobada':True,'fechaUltimaRevision':'2026-12-03','metodo':'Extracción por coordenadas con PyMuPDF, cotejo íntegro independiente con Poppler, inspección visual y revisión humana final.','notas':notes}}
        # Normalizaciones de puntuación confirmadas en la revisión humana.
        # Las secciones gramaticales multilingües conservan su puntuación propia.
        for dev in doc['desarrollos']:
            for criterion in dev['criteriosEvaluacion']:
                if code=='LCC' and criterion['id']=='cri-1-2-4':criterion['texto']['es']=criterion['texto']['es'].rstrip(',')
                if not criterion['texto']['es'].endswith(('.', '?', '!')):criterion['texto']['es']+='.'
            for block in dev['bloquesSaberes']:
                if block['codigo']=='D' and code in {'LE','SLE','LCC'}:continue
                for part in block.get('apartados',[block]):
                    for item in part['saberes']:
                        if not item['texto']['es'].endswith(('.', '?', '!', ':')):item['texto']['es']+='.'
        result.append(doc)
    return result


def extract():
    global SOURCE_ID
    SOURCE_ID='es-cl-eso-decreto-39-2022'
    reviewed=extract_reviewed()
    subjects=extract_new_source(SOURCE_ID,NEW_AREAS,183,671)
    scopes=extract_new_source('es-cl-eso-orden-edu-1332-2023',DIVERSIFICATION,15,83,True)
    SOURCE_ID='es-cl-eso-decreto-39-2022'
    for doc in reviewed+subjects+scopes:apply_final_changes(doc)
    return reviewed+subjects+scopes


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--write',action='store_true');args=ap.parse_args()
    for d in extract():
        counts=[(v['curso'],len(v['criteriosEvaluacion']),sum(len(b.get('saberes',[]))+sum(len(p['saberes']) for p in b.get('apartados',[])) for b in v['bloquesSaberes'])) for v in d['desarrollos']]
        print(json.dumps({'materia':d['materia']['codigo'],'competencias':len(d['competenciasEspecificas']),'cursosCriteriosContenidos':counts},ensure_ascii=False))
        if args.write:
            DEST.mkdir(parents=True,exist_ok=True)
            (DEST/(d['id'].rsplit('.',1)[-1]+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
