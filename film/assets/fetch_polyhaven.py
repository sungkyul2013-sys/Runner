"""Download CC0 Poly Haven models (glTF) and PBR textures into assets/polyhaven/<name>/ .

    python assets/fetch_polyhaven.py [--res 1k] [--tex] name [name ...]

--tex fetches a PBR texture set (diffuse / normal-GL / roughness jpg) instead of a model.  Models land as <name>_<res>.gltf, textures as <name>_{diff,nor_gl,rough}.jpg"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def curl(url, dest=None):
    cmd = ['curl', '-s', '-L', '-m', '300', '-f', url]
    if dest:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        subprocess.run(cmd + ['-o', dest], check=True)
        return None
    return subprocess.run(cmd, check=True, capture_output=True).stdout


def fetch(name, res='2k'):
    out = os.path.join(HERE, 'polyhaven', name)
    if os.path.exists(os.path.join(out, f'{name}_{res}.gltf')):
        return
    info = json.loads(curl(f'https://api.polyhaven.com/files/{name}'))
    g = info['gltf'][res]['gltf']
    curl(g['url'], os.path.join(out, f'{name}_{res}.gltf'))
    for rel, v in g.get('include', {}).items():
        curl(v['url'], os.path.join(out, rel))
    print('ok', name)


def fetch_tex(name, res='1k'):
    out = os.path.join(HERE, 'polyhaven', 'tex', name)
    info = json.loads(curl(f'https://api.polyhaven.com/files/{name}'))
    for key, tag in (('Diffuse', 'diff'), ('nor_gl', 'nor_gl'), ('Rough', 'rough')):
        dest = os.path.join(out, f'{name}_{tag}.jpg')
        if not os.path.exists(dest):
            curl(info[key][res]['jpg']['url'], dest)
    print('ok tex', name)


if __name__ == '__main__':
    args = sys.argv[1:]
    res, tex = '2k', False
    if '--res' in args:
        i = args.index('--res')
        res = args[i + 1]
        del args[i:i + 2]
    if '--tex' in args:
        tex = True
        args.remove('--tex')
    for n in args:
        try:
            fetch_tex(n, res if res != '2k' else '1k') if tex else fetch(n, res)
        except Exception as e:
            print('FAILED', n, e)
