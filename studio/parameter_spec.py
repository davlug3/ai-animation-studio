"""Runtime parameter definitions shared by producers and generic editors."""
import json
import math
from pathlib import Path

def load_parameters(definition, configuration=None):
    schema=json.loads(Path(definition).read_text())
    fields={f['id']:f for g in schema['groups'] for f in g['fields']}
    values={k:f['default'] for k,f in fields.items()}
    if configuration:
        overrides=json.loads(Path(configuration).read_text())
        if not isinstance(overrides,dict) or overrides.keys()-fields.keys():
            raise ValueError('Unknown parameter')
        values.update(overrides)
    for k,v in values.items():
        f=fields[k]
        if type(v) not in (int,float) or not math.isfinite(v) or not f['min']<=v<=f['max']:
            raise ValueError(f'Invalid parameter: {k}')
        if abs((v-f['min'])/f['step']-round((v-f['min'])/f['step']))>1e-6:
            raise ValueError(f'Invalid increment: {k}')
    return values
