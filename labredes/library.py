"""Biblioteca de materiais e tipos de parede, no estilo dos softwares BIM (Revit, ArchiCAD).

- **Material**: atenuação em dB por centímetro (2,4 e 5 GHz) e cor. Pode servir de enchimento do miolo da parede.
- **Tipo de parede**: pilha de camadas (material + espessura em cm). A perda do tipo é a soma de dB/cm × cm de cada camada.
- Cada parede da planta aponta para um tipo (`mat`) e, se quiser, para um material de enchimento (`fill`), que ocupa o miolo
  (`CAVITY_CM`).

`MATS` (tipos) e `FILLS` (enchimentos) são dicionários globais, atualizados no lugar por `apply()`; o resto do programa só os lê.
Sem a biblioteca na planta valem os padrões abaixo, que reproduzem os valores usados antes de existir o editor.
"""
import copy

CAVITY_CM = 10             # espessura do miolo preenchido

# dB por cm em 2,4 e 5 GHz (aproximados, de medições típicas); fill = serve de enchimento
DEFAULT_MATERIALS = {
    'drywall': dict(name='Gesso acartonado', col='#9aa3ad', a24=.3, a5=.4),
    'wood': dict(name='Madeira', col='#a06a32', a24=1, a5=1.5),
    'glass': dict(name='Vidro', col='#4fb3d9', a24=3, a5=5),
    'brick': dict(name='Tijolo', col='#c0532d', a24=.4, a5=.6),
    'concrete': dict(name='Concreto', col='#6d6d6d', a24=.75, a5=1.15),
    'metal': dict(name='Metal', col='#2d3a4a', a24=15, a5=17.5),
    'fiberglass': dict(name='Fibra de vidro', col='#f2d96b', a24=.05, a5=.1, fill=True),
    'rockwool': dict(name='Lã de rocha', col='#b9a58a', a24=.1, a5=.15, fill=True),
    'acoustic': dict(name='Placa acústica', col='#8fb996', a24=.1, a5=.2, fill=True),
    'foam': dict(name='Espuma / EPS', col='#e8edf2', a24=.05, a5=.05, fill=True),
    'foil': dict(name='Manta com alumínio', col='#c9d1d9', a24=.8, a5=1, fill=True),
}
DEFAULT_TYPES = {
    'drywall': dict(name='Drywall', col='#9aa3ad', w=4, layers=[['drywall', 10]]),
    'wood': dict(name='Madeira', col='#a06a32', w=5, layers=[['wood', 4]]),
    'glass': dict(name='Vidro', col='#4fb3d9', w=4, layers=[['glass', 1]]),
    'brick': dict(name='Tijolo', col='#c0532d', w=6, layers=[['brick', 20]]),
    'concrete': dict(name='Concreto', col='#6d6d6d', w=8, layers=[['concrete', 20]]),
    'metal': dict(name='Metal', col='#2d3a4a', w=6, layers=[['metal', 2]]),
}

MATS, FILLS, MATERIALS = {}, {}, {}       # tipos de parede (com l24/l5 já somados), enchimentos, materiais
_NONE = dict(name='Sem enchimento (oca)', l24=0, l5=0, col=None)
_LIB = None


def defaults():
    return dict(materials=copy.deepcopy(DEFAULT_MATERIALS), types=copy.deepcopy(DEFAULT_TYPES))


def clean(lib):
    """Valida uma biblioteca vinda de arquivo; devolve uma cópia limpa ou levanta ValueError."""
    if not isinstance(lib, dict) or not isinstance(lib.get('materials'), dict) or not isinstance(lib.get('types'), dict):
        raise ValueError('Arquivo de biblioteca inválido (faltam “materials” e “types”).')
    mats, types = {}, {}
    for k, m in lib['materials'].items():
        try:
            mats[str(k)] = dict(name=str(m['name'])[:40] or str(k), col=_color(m.get('col')), a24=max(0.0, float(m['a24'])),
                                a5=max(0.0, float(m['a5'])), **({'fill': True} if m.get('fill') else {}))
        except (KeyError, TypeError, ValueError) as e:
            raise ValueError(f'Material “{k}” com dados inválidos.') from e
    for k, t in lib['types'].items():
        try:
            layers = [[str(a), max(0.1, float(b))] for a, b in t['layers']]
            types[str(k)] = dict(name=str(t['name'])[:40] or str(k), col=_color(t.get('col')), w=min(14, max(2, int(t.get('w', 5)))), layers=layers)
        except (KeyError, TypeError, ValueError) as e:
            raise ValueError(f'Tipo de parede “{k}” com dados inválidos.') from e
        if not layers or any(a not in mats for a, _ in layers):
            raise ValueError(f'O tipo “{t["name"]}” usa um material que não existe ou não tem camadas.')
    if not types:
        raise ValueError('A biblioteca precisa de ao menos um tipo de parede.')
    return dict(materials=mats, types=types)


def _color(c):
    c = str(c or '#888888')
    return c if len(c) == 7 and c[0] == '#' and all(x in '0123456789abcdefABCDEF' for x in c[1:]) else '#888888'


def type_loss(t, mats=None):
    """(dB em 2,4 GHz, dB em 5 GHz, espessura em cm) de um tipo de parede."""
    mats = mats if mats is not None else MATERIALS
    return (sum(mats[a]['a24'] * cm for a, cm in t['layers']), sum(mats[a]['a5'] * cm for a, cm in t['layers']), sum(cm for _, cm in t['layers']))


def apply(lib=None):
    """Passa a valer esta biblioteca (None = padrões). Os dicionários globais são mudados no lugar."""
    global _LIB
    _LIB = clean(lib) if lib else defaults()
    MATERIALS.clear(); MATERIALS.update(_LIB['materials'])
    MATS.clear()
    for k, t in _LIB['types'].items():
        l24, l5, cm = type_loss(t)
        MATS[k] = dict(name=t['name'], l24=round(l24, 2), l5=round(l5, 2), col=t['col'], w=t['w'], cm=cm, layers=t['layers'])
    FILLS.clear()
    FILLS['none'] = dict(_NONE)
    for k, m in _LIB['materials'].items():
        if m.get('fill'):
            FILLS[k] = dict(name=m['name'], l24=round(m['a24'] * CAVITY_CM, 2), l5=round(m['a5'] * CAVITY_CM, 2), col=m['col'])


def current():
    """Cópia da biblioteca em uso (para editar)."""
    return copy.deepcopy(_LIB)


def is_default(lib):
    return lib == defaults()


def default_type():
    return next(iter(MATS))


def wall_db(w, key):
    """Perda (dB) de uma parede: tipo mais enchimento. `key` é 'l24' ou 'l5'."""
    t = MATS.get(w['mat']) or MATS[default_type()]
    return t[key] + FILLS.get(w.get('fill') or 'none', _NONE)[key]


apply()
