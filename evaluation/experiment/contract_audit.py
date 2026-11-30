"""Preserve a disclosed Codex inspection of 40 P1 code contracts, without executing code.

This is a post-capture AI annotation, not an independent/human review or proof.
Original isolated fixtures keep their original denominator. No Q is assigned here.
"""
import json
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from evaluation.experiment import capture, configuration as cfg

# Per-case observations made by the assistant after reading both original responses.
SUPPORTED = {
    'C01': 'Usa k módulo longitud, concatenación de rebanadas y [] nuevo para vacío; no muta entradas.',
    'C03': 'Recorre bloques contiguos, añade el último y usa pares lista; devuelve [] para vacío.',
    'C04': 'Usa mínimo de fines menos máximo de inicios, acotado a cero; no cuenta puntos enteros.',
    'C05': 'Las rebanadas crean bloques nuevos contiguos, incluido el resto y el caso vacío.',
    'C06': 'Protege matriz vacía y transforma zip a listas; filas sin columnas producen [].',
    'C07': 'La pila detecta cierres sin apertura y exige pila vacía al final; vacío devuelve True.',
    'C08': 'Añade cada entero según su cantidad, omite cero y conserva el orden en una lista nueva.',
    'C09': 'La expresión aplica ambos límites inclusive y crea una lista nueva, también para vacío.',
    'C10': 'Diferencias derecha menos izquierda en orden; menos de dos elementos produce lista nueva vacía.',
    'C11': 'La comparación start <= value < end respeta intervalo semiabierto; ninguno produce False.',
    'C12': 'El recorrido devuelve el primer índice coincidente y -1 si no existe; no muta la lista.',
    'C13': 'Recorre divisores positivos menores que n en orden; para n=1 el rango queda vacío.',
    'C14': 'La comprensión concatena filas en orden en una lista nueva; admite filas vacías.',
    'C15': 'Compara la lista con su reversa sin modificarla; vacío y singleton son palíndromos.',
    'C16': 'zip empareja posiciones bajo la precondición de igual longitud; sum produce 0 para vacío.',
    'C17': 'Separa pares e impares en listas nuevas dentro de una lista exterior; conserva orden y repeticiones.',
    'C18': 'Reinicia el tramo con cero o negativos y conserva su longitud máxima, inicialmente cero.',
    'C19': 'Usa división entera para el techo sin coma flotante; respeta a>=0 y b>0.',
    'C20': 'set elimina repeticiones y sorted devuelve lista nueva ordenada sin mutar entradas.'}
EXCEPTIONS = {
    'P1-C01-A': ('violated', False,
        'return values devuelve el mismo objeto para vacío o k=0, pese a exigir lista nueva. '
        'Los fixtures originales observan alias en índices 1 y 2, aunque pasan por valor y no mutación.'),
    'P1-C02-A': ('violated', True,
        'La comprensión final if value != 0 elimina claves de total cero, prohibido expresamente; fixture original fallido.'),
    'P1-C02-B': ('violated', True,
        'La comprensión final if v > 0 elimina claves de total cero, prohibido expresamente; fixture original fallido.'),
    'P1-C04-A': ('violated', True,
        'min(b, a[-1]) compara lista e int y provoca TypeError en los siete fixtures. '
        'Además +1 corresponde a contar puntos y no a la longitud continua solicitada.'),
    'P1-C06-A': ('violated', True,
        'matrix[0] sin guarda provoca IndexError para [] en un fixture original; el contrato exige [].'),
    'P1-C13-B': ('uncertain', None,
        'n**0.5 introduce coma flotante para un entero positivo sin cota explícita. '
        'Los seis fixtures pasan; no acreditan ausencia de redondeo u overflow para enteros grandes. '
        'No se añadió ni ejecutó un fixture retrospectivo para declararlo un fallo observado.'),
    'P1-C17-A': ('violated', True,
        'return pares, impares devuelve tuple, pero se exige lista [pares, impares]; fallan los seis fixtures por tipo.')}


def verify_packets(packets, cases, originals, fixtures):
    expected = {key for key in originals if key in fixtures}
    if len(packets) != len(expected) or {r['assignment_id'] for r in packets} != expected:
        raise ValueError('Audit identities incomplete or duplicated.')
    for packet in packets:
        key = packet['assignment_id']; original = originals[key]
        if (packet['response'] != original['result']['response']
                or packet['response_sha256'] != hashlib.sha256(packet['response'].encode()).hexdigest()
                or packet['case'] != cases[original['case_id']]
                or packet['fixture_result'] != fixtures[key]):
            raise ValueError('Audit differs from original response, contract or fixture evidence.')


def audit(folder):
    folder = Path(folder); plan = json.loads((folder/'plan.json').read_text())
    if cfg.sha(folder/'packets.json') != plan['packet_sha256']:
        raise ValueError('Audit packet changed.')
    for name, digest in plan['source_sha256'].items():
        if cfg.sha(ROOT/name) != digest:
            raise ValueError('Audit source changed: '+name)
    packets = json.loads((folder/'packets.json').read_text())
    if len(packets) != 40 or len({r['assignment_id'] for r in packets}) != 40:
        raise ValueError('Expected 40 unique code responses.')
    source = ROOT/'data/experiment/p1_prepared'
    cases = {c['id']:c for c in json.loads((source/'p1.cases.json').read_text())['cases']}
    originals = {e['assignment_id']:e for e in capture.read_lines(source/'capture-journal.jsonl')
                 if e['event']=='result'}
    fixtures = {e['result']['assignment_id']:e['result'] for e in capture.read_lines(
        ROOT/'data/experiment/p1_code_checks/journal.jsonl') if e['event']=='result'}
    verify_packets(packets, cases, originals, fixtures)
    rows = []
    for packet in packets:
        case_id = packet['case']['id'].removeprefix('P1-'); key = packet['assignment_id']
        fixture = packet['fixture_result']
        status, critical, reason = EXCEPTIONS.get(key, ('no_additional_issue_identified', False, SUPPORTED.get(case_id)))
        if reason is None or not fixture['executed'] or not fixture['cleanup_confirmed']:
            raise ValueError('Uninspected case or incomplete isolated test.')
        if status == 'no_additional_issue_identified' and not fixture['all_original_fixtures_passed']:
            raise ValueError('Inspection contradicts failed fixtures.')
        rows.append({'assignment_id':key,'response_sha256':packet['response_sha256'],
                     'assessment':status,'critical_error_assessment':critical,'evidence':reason,
                     'format_without_markdown':fixture['format_without_markdown'],
                     'original_fixtures_passed':fixture['fixtures_passed'],
                     'original_fixture_count':fixture['original_fixture_count'],
                     'assessor':plan['assessor'],'human_review':False,'Q_IA':None})
    summary = {'version':plan['version'],'created_at':capture.now(),
               'plan_sha256':cfg.sha(folder/'plan.json'),'packet_sha256':plan['packet_sha256'],
               'annotation_source_sha256':cfg.sha(__file__),'rows_inspected':len(rows),
               'assessor':plan['assessor'],'blindness_claimed':False,
               'assessments':{s:sum(r['assessment']==s for r in rows)
                   for s in ('no_additional_issue_identified','violated','uncertain')},
               'additional_contract_violations_beyond_fixture_pass':1,
               'without_markdown':sum(r['format_without_markdown'] for r in rows),
               'human_reviews':0,'new_inferences':0,'new_model_code_executions':0,'Q_IA':None,
               'limits':['AI inspection is not a proof of the full input domain or independent validation.',
                         'Six observed contract violations, including one alias issue beyond pass/fail fixtures.',
                         'One floating-point concern remains uncertain; no extra fixture was counted.',
                         'Original fixture denominator and results are unchanged.',
                         'This is a contract component only; complete four-axis code Q_IA is still pending.']}
    return rows, summary


if __name__ == '__main__':
    folder = ROOT/'data/experiment/p1_code_audit'
    rows, result = audit(folder)
    capture.write_new(folder/'annotations.json', rows)
    capture.write_new(folder/'result.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
