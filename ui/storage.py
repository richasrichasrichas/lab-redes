"""Salvar e abrir a planta (JSON) na pasta de configuração do usuário."""
import json
import os

PATH = os.path.join(os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config')), 'lab-redes-sem-fio', 'planta.json')


def save(lab, path=None):
    path = path or PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(lab.to_json(), f, ensure_ascii=False)
    os.replace(tmp, path)


def read(path=None):
    """Devolve os dados da planta ou None se não existir ou estiver inválida."""
    try:
        with open(path or PATH, encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data.get('devs'), list):
            return data
    except (OSError, ValueError, AttributeError):
        pass
    return None
