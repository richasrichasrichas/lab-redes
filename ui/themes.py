"""Temas de cores: perfis prontos, perfis do usuário, importação e exportação (sem Qt)."""
import json
import os
import re

SYSTEM = 'Sistema'
FORMAT = 'lab-redes-tema'
VERSION = 1

# chave -> rótulo mostrado no editor de cores
KEYS = [
    ('bg', 'Fundo'), ('card', 'Painéis'), ('soft', 'Superfícies'), ('line', 'Linhas e bordas'),
    ('ink', 'Texto'), ('mute', 'Texto secundário'), ('accent', 'Destaque (seleção, foco)'),
    ('blue', 'Links'), ('green', 'Sucesso (ACK)'), ('red', 'Alerta e falhas'), ('amber', 'Aviso'),
    ('data', 'Quadros DATA'), ('rts', 'RTS / CTS'), ('bt', 'Bluetooth'),
]
KEY_NAMES = [k for k, _ in KEYS]


def _t(**kw):
    return kw


PRESETS = {
    'Claro': _t(bg='#ffffff', ink='#111418', mute='#4f5661', soft='#f2f4f7', card='#ffffff', line='#dde1e6', accent='#e6261f',
                blue='#0a5cff', green='#00a05a', red='#e6261f', amber='#ffb400', data='#d99400', rts='#7b4dff', bt='#1593c4'),
    'Escuro': _t(bg='#0e1116', ink='#eef1f5', mute='#a6afbb', soft='#171c24', card='#1d232c', line='#2b323d', accent='#e6261f',
                 blue='#4d8dff', green='#22c27c', red='#e6261f', amber='#ffb400', data='#d99400', rts='#7b4dff', bt='#1593c4'),
    'Oceano': _t(bg='#f4f9fd', ink='#0b2540', mute='#4a6580', soft='#e4eff8', card='#ffffff', line='#c9dcec', accent='#0a74da',
                 blue='#0066cc', green='#00927a', red='#d93a3a', amber='#f2a900', data='#c98a00', rts='#6b5bd6', bt='#0b8fb5'),
    'Floresta': _t(bg='#0f1a14', ink='#e6f2ea', mute='#9db8a8', soft='#16251c', card='#1b2d22', line='#2c4436', accent='#3ddc84',
                   blue='#5db3ff', green='#3ddc84', red='#ff6b5e', amber='#ffc247', data='#e0a526', rts='#a98bff', bt='#3cc0e6'),
    'Pôr do sol': _t(bg='#fff7f0', ink='#3a1f14', mute='#7a5645', soft='#fdebdc', card='#ffffff', line='#f0d3bd', accent='#e8590c',
                     blue='#b4470f', green='#2f8f4e', red='#d1242f', amber='#f59f00', data='#c77700', rts='#8e44ad', bt='#0e8aa8'),
    'Noturno': _t(bg='#1a1626', ink='#ece6ff', mute='#a99fc8', soft='#241e36', card='#2b2442', line='#3d3459', accent='#b388ff',
                  blue='#8ab4ff', green='#50e3a4', red='#ff6e8a', amber='#ffd166', data='#f0b429', rts='#c792ea', bt='#4dd0e1'),
    'Nord': _t(bg='#2e3440', ink='#eceff4', mute='#aab3c5', soft='#3b4252', card='#434c5e', line='#4c566a', accent='#88c0d0',
               blue='#88c0d0', green='#a3be8c', red='#bf616a', amber='#ebcb8b', data='#d08770', rts='#b48ead', bt='#81a1c1'),
    'Solarizado': _t(bg='#fdf6e3', ink='#073642', mute='#586e75', soft='#eee8d5', card='#fffbf0', line='#d9d2bd', accent='#cb4b16',
                     blue='#268bd2', green='#859900', red='#dc322f', amber='#b58900', data='#b58900', rts='#6c71c4', bt='#2aa198'),
    'Alto contraste': _t(bg='#000000', ink='#ffffff', mute='#e0e0e0', soft='#111111', card='#000000', line='#ffffff', accent='#ffeb3b',
                         blue='#4da6ff', green='#00ff7f', red='#ff5252', amber='#ffd600', data='#ffab00', rts='#e040fb', bt='#18ffff'),
}

_HEX = re.compile(r'^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$')


def norm_hex(v):
    """'#abc' ou '#AABBCC' -> '#aabbcc'. Levanta ValueError se não for uma cor."""
    if not isinstance(v, str) or not _HEX.match(v.strip()):
        raise ValueError(f'cor inválida: {v!r}')
    v = v.strip().lower()
    if len(v) == 4:
        v = '#' + ''.join(c * 2 for c in v[1:])
    return v


def luminance(hexcolor):
    r, g, b = (int(hexcolor[i:i + 2], 16) for i in (1, 3, 5))
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def is_dark(colors):
    return luminance(colors['bg']) < 0.45


def contrast_text(hexcolor):
    """Texto legível (preto ou branco) sobre a cor dada."""
    return '#000000' if luminance(hexcolor) > 0.6 else '#ffffff'


def fill_missing(cores):
    """Completa um perfil parcial com as cores do Claro/Escuro mais parecido com o fundo dele."""
    base = PRESETS['Escuro' if is_dark(cores) else 'Claro']
    return {k: cores.get(k, base[k]) for k in KEY_NAMES}


def clean_colors(raw):
    """Valida as cores de um perfil e devolve o perfil completo. Exige ao menos fundo e texto."""
    if not isinstance(raw, dict):
        raise ValueError('as cores precisam ser um objeto')
    out = {k: norm_hex(raw[k]) for k in KEY_NAMES if k in raw}
    if 'bg' not in out or 'ink' not in out:
        raise ValueError('faltam as cores de fundo (bg) e de texto (ink)')
    return fill_missing(out)


def profile_json(name, colors):
    return {'formato': FORMAT, 'versao': VERSION, 'nome': name, 'cores': {k: colors[k] for k in KEY_NAMES}}


def parse_profile(data):
    """Lê um perfil exportado. Devolve (nome, cores completas); levanta ValueError se não for um perfil válido."""
    if not isinstance(data, dict) or data.get('formato') != FORMAT:
        raise ValueError('não é um perfil de cores deste laboratório')
    if not isinstance(data.get('versao'), int) or data['versao'] > VERSION:
        raise ValueError('versão de perfil não suportada')
    name = data.get('nome')
    name = name.strip()[:40] if isinstance(name, str) and name.strip() else 'Tema importado'
    return name, clean_colors(data.get('cores'))


CONFIG_PATH = os.path.join(os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config')), 'lab-redes-sem-fio', 'tema.json')


class Store:
    """Tema atual + perfis do usuário, guardados em tema.json."""

    def __init__(self, path=None):
        self.path = path or CONFIG_PATH
        self.current = SYSTEM
        self.mine = {}
        self.load()

    # ----- persistência -----
    def load(self):
        try:
            with open(self.path, encoding='utf-8') as f:
                d = json.load(f)
            mine = {}
            for n, c in (d.get('meus') or {}).items():
                try:
                    mine[str(n)[:40]] = clean_colors(c)
                except ValueError:
                    pass
            self.mine = {n: c for n, c in mine.items() if n not in PRESETS and n != SYSTEM}
            cur = d.get('atual')
            self.current = cur if cur in self.names() else SYSTEM
        except (OSError, ValueError, AttributeError):
            pass

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'atual': self.current, 'meus': self.mine}, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    # ----- consulta -----
    def names(self):
        return [SYSTEM, *PRESETS, *self.mine]

    def is_custom(self, name):
        return name in self.mine

    def colors(self, name=None, system_dark=False):
        name = name or self.current
        if name == SYSTEM:
            return dict(PRESETS['Escuro' if system_dark else 'Claro'])
        return dict(self.mine[name] if name in self.mine else PRESETS[name])

    # ----- alteração -----
    def unique_name(self, base):
        base = (base or 'Meu tema').strip()[:36] or 'Meu tema'
        name, i = base, 2
        while name in PRESETS or name == SYSTEM or name in self.mine:
            name, i = f'{base} ({i})', i + 1
        return name

    def select(self, name):
        if name not in self.names():
            raise KeyError(name)
        self.current = name
        self.save()

    def create(self, base_colors, name='Meu tema'):
        name = self.unique_name(name)
        self.mine[name] = clean_colors(base_colors)
        self.current = name
        self.save()
        return name

    def set_color(self, name, key, value):
        if name not in self.mine or key not in KEY_NAMES:
            raise KeyError(name)
        self.mine[name][key] = norm_hex(value)
        self.save()

    def rename(self, name, new):
        if name not in self.mine:
            raise KeyError(name)
        new = (new or '').strip()[:40]
        if not new or new == name:
            return name
        if new in PRESETS or new == SYSTEM or new in self.mine:
            raise ValueError('já existe um tema com esse nome')
        self.mine = {(new if n == name else n): c for n, c in self.mine.items()}
        if self.current == name:
            self.current = new
        self.save()
        return new

    def delete(self, name):
        if name not in self.mine:
            raise KeyError(name)
        del self.mine[name]
        if self.current == name:
            self.current = SYSTEM
        self.save()

    # ----- exportar e importar -----
    def export_to(self, name, path, system_dark=False):
        with open(path, 'w', encoding='utf-8') as f:
            label = ('Escuro' if system_dark else 'Claro') if name == SYSTEM else name
            json.dump(profile_json(label, self.colors(name, system_dark)), f, ensure_ascii=False, indent=1)

    def import_from(self, path):
        """Lê um perfil .json, guarda entre os do usuário e o seleciona. Devolve o nome final."""
        try:
            with open(path, encoding='utf-8') as f:
                data = json.load(f)
        except OSError as e:
            raise ValueError(f'não consegui abrir o arquivo: {e.strerror or e}') from e
        except ValueError as e:
            raise ValueError('o arquivo não é um JSON válido') from e
        name, colors = parse_profile(data)
        return self.create(colors, name)
