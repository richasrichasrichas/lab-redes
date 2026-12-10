"""DWG: formato fechado da Autodesk, então o arquivo é convertido para DXF por um programa externo."""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

from .dxf import DxfError, load_dxf

VERSIONS = {'AC1006': 'R10', 'AC1009': 'R11/R12', 'AC1012': 'R13', 'AC1014': 'R14', 'AC1015': 'AutoCAD 2000',
            'AC1018': 'AutoCAD 2004', 'AC1021': 'AutoCAD 2007', 'AC1024': 'AutoCAD 2010', 'AC1027': 'AutoCAD 2013',
            'AC1032': 'AutoCAD 2018'}
INSTALL_HELP = (
    'O DWG é um formato fechado e não há leitor livre embutido. Para abrir DWG, instale um destes conversores:\n'
    '  • LibreDWG (programa “dwg2dxf”): Arch “libredwg”, Debian/Ubuntu “libredwg-tools”, ou o site gnu.org/software/libredwg\n'
    '  • ODA File Converter (gratuito): opendesign.com/guestfiles/oda_file_converter\n'
    'Também dá para exportar o desenho como DXF ou PDF no próprio programa de CAD e importar esse arquivo.\n'
    'Se o conversor estiver num lugar fora do PATH, aponte para ele com a variável LAB_DWG_CONVERTER.')


class DwgError(DxfError):
    pass


def sniff(path):
    """(código, nome) da versão do DWG pelo cabeçalho, ou None se o arquivo não é um DWG."""
    try:
        with open(path, 'rb') as f:
            head = f.read(6).decode('ascii', 'ignore')
    except OSError:
        return None
    return (head, VERSIONS.get(head, 'versão desconhecida')) if head.startswith('AC10') else None


def find_converter():
    """('libredwg'|'oda', caminho) do primeiro conversor encontrado, ou None."""
    env = os.environ.get('LAB_DWG_CONVERTER')
    if env and os.path.isfile(env):
        return ('oda' if 'oda' in os.path.basename(env).lower() else 'libredwg', env)
    exe = shutil.which('dwg2dxf')
    if exe:
        return 'libredwg', exe
    for name in ('ODAFileConverter', 'ODAFileConverter.exe'):
        exe = shutil.which(name)
        if exe:
            return 'oda', exe
    if sys.platform == 'win32':
        for base in (os.environ.get('ProgramFiles', r'C:\Program Files'), os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')):
            hit = sorted(glob.glob(os.path.join(base, 'ODA', 'ODAFileConverter*', 'ODAFileConverter.exe')))
            if hit:
                return 'oda', hit[-1]
    return None


def _run(cmd, timeout):
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors='replace', timeout=timeout, creationflags=flags)
    except subprocess.TimeoutExpired as e:
        raise DwgError(f'O conversor demorou mais de {timeout} s e foi interrompido.') from e
    except OSError as e:
        raise DwgError(f'Não consegui executar o conversor: {e.strerror or e}.') from e


def convert_to_dxf(path, out_dir, timeout=180):
    """Converte o DWG para DXF dentro de `out_dir` e devolve o caminho do DXF."""
    info = sniff(path)
    if not info:
        raise DwgError('O arquivo não tem cabeçalho de DWG (começa por “AC10…”). Ele é mesmo um DWG?')
    conv = find_converter()
    if not conv:
        raise DwgError(f'Não encontrei um conversor de DWG neste computador (arquivo {info[1]}).\n\n{INSTALL_HELP}')
    kind, exe = conv
    out = os.path.join(out_dir, 'convertido.dxf')
    if kind == 'libredwg':
        res = _run([exe, '-y', '-o', out, path], timeout)
    else:
        src = os.path.join(out_dir, 'origem')
        os.makedirs(src, exist_ok=True)
        shutil.copy(path, os.path.join(src, 'desenho.dwg'))
        res = _run([exe, src, out_dir, 'ACAD2018', 'DXF', '0', '1', '*.DWG'], timeout)
        out = os.path.join(out_dir, 'desenho.dxf')
    if not os.path.isfile(out) or os.path.getsize(out) == 0:
        tail = ((res.stderr or '') + (res.stdout or '')).strip().splitlines()[-3:]
        raise DwgError(f'O conversor não gerou o DXF (arquivo {info[1]}). ' + (' '.join(tail) if tail else 'Sem mensagem de erro.'))
    return out


def load_dwg(path):
    """Converte e lê: devolve o mesmo `DxfPlan` do DXF. A pasta temporária some ao terminar."""
    with tempfile.TemporaryDirectory(prefix='labredes-dwg-') as tmp:
        return load_dxf(convert_to_dxf(path, tmp))
