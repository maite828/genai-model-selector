"""Typed local response policies. A model self-check is not independent verification."""
import json
from evaluation.experiment.rubric import object_json
from verification import OutputContract, VerificationError

POLICIES = ('typed', 'self_check')


def build_payload(model, prompt, contract, policy, *, options, keep_alive='5m'):
    if policy not in POLICIES:
        raise ValueError('Unknown structured response policy.')
    if not isinstance(contract, OutputContract) or contract.enums:
        raise ValueError('Use a typed contract without answer enums.')
    # Only structural field types are accepted; no answer/reference argument exists.
    schema = contract.schema()
    instruction = (
        'Resuelve el ejercicio. Los tipos del contrato de salida son vinculantes: '
        'las cantidades son números; las categorías, nombres, días y horas '
        'formateadas son texto cuando así lo especifica el contrato. '
        'No añadas datos que no estén en el enunciado. ')
    if policy == 'self_check':
        schema = {
            'type': 'object', 'properties': {
                'comprobacion': {'type': 'string', 'minLength': 1, 'maxLength': 600},
                'respuesta': schema},
            'required': ['comprobacion', 'respuesta'], 'additionalProperties': False}
        instruction += (
            'Devuelve el objeto envolvente del esquema. En comprobacion escribe '
            'una comprobación breve del resultado con operaciones o relaciones '
            'verificables, como máximo 80 palabras. En respuesta entrega el objeto '
            'solicitado por el ejercicio. Las instrucciones de formato del ejercicio '
            'se aplican a respuesta. Esta comprobación es tuya y no certifica acierto. ')
    else:
        instruction += 'Devuelve solo el objeto solicitado, sin Markdown ni explicaciones. '
    return {'model': model, 'prompt': instruction+'\nCONTRATO:\n'+json.dumps(schema, ensure_ascii=False)
            +'\nEJERCICIO:\n'+prompt, 'format': schema, 'stream': False,
            'keep_alive': keep_alive, 'options': dict(options)}


def parse_answer(text, contract, policy):
    if policy not in POLICIES:
        raise ValueError('Unknown structured response policy.')
    value = object_json(text)
    check = None
    if policy == 'self_check':
        if (not isinstance(value, dict) or set(value) != {'comprobacion', 'respuesta'}
                or not isinstance(value['comprobacion'], str)
                or not 1 <= len(value['comprobacion'].strip()) <= 600
                or len(value['comprobacion'].split()) > 80):
            raise VerificationError('invalid_self_check_envelope')
        check, value = value['comprobacion'], value['respuesta']
    answer = contract.validate_answer(value)
    return {'answer': answer, 'model_self_check': check,
            'independently_verified': False}
