# Aplica os 29 idiomas sobre o add-on gerado (roda depois do build.py) e traduz os textos do script
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(1, H)
from lang_ui import T, KEYS
from lang_names import PT
RP = H + '/out/OVBU_RP'; BP = H + '/out/OVBU_BP'; A = H + '/jar/assets/overgrown_vegetation/lang'

base = dict(l.rstrip('\n').split('=', 1) for l in open(RP + '/texts/en_US.lang', encoding='utf-8'))
names = {k: v for k, v in base.items() if 'itemGroup' not in k and not k.startswith('item.spawn_egg')}
EXTRA = {'tile.ovbu:overgrown_stairs.name': 'Escada Coberta', 'tile.ovbu:overgrown_stone_stairs.name': 'Escada de Bloco Coberto',
         'tile.ovbu:overgrown_slab.name': 'Laje Coberta', 'tile.ovbu:overgrown_block_slab.name': 'Laje de Bloco Coberto',
         'tile.ovbu:research_bench.name': 'Bancada de Pesquisa', 'tile.ovbu:research_lens.name': 'Lente e Alambique',
         'tile.ovbu:ley_resonator.name': 'Ressonador Ley',
         'tile.ovbu:ley_pump.name': 'Bomba Ley', 'tile.ovbu:ley_stake.name': 'Estaca Ley'}
uniq = list(dict.fromkeys(v for k, v in names.items() if k not in EXTRA))
assert len(uniq) == len(PT), (len(uniq), len(PT))
ptmap = dict(zip(uniq, PT))
ptmap.update({names[k]: v for k, v in EXTRA.items()})

def modkey(k):  # chave do add-on -> chave do mod Java
    m = re.match(r'(tile|item|entity)\.ovbu:(\w+)', k)
    return f"{ {'tile': 'block', 'item': 'item', 'entity': 'entity'}[m[1]]}.overgrown_vegetation.{m[2]}"
official = {l: json.load(open(f'{A}/{f}.json', encoding='utf-8')) for l, f in (('ja_JP', 'ja_jp'), ('ru_RU', 'ru_ru'), ('en_US', 'en_us'))}

assert len(T) == 29, len(T)
from lang_ui2 import K2, T2
KEYS = KEYS + K2; T = {l: v + '|' + T2[l] for l, v in T.items()}
for lang, line in T.items():
    vals = line.split('|'); assert len(vals) == len(KEYS), (lang, len(vals), len(KEYS))
    ui = dict(zip(KEYS, vals))
    out = {}
    for k, v in names.items():
        if lang.startswith('pt_'): out[k] = ptmap[v]
        elif lang in official: out[k] = official[lang].get(modkey(k), v)
        else: out[k] = v
    for k in base:
        m = re.match(r'ovbu:itemGroup\.name\.g(\d+)', k)
        if m: out[k] = ui['g' + m[1]]
        m = re.match(r'item\.spawn_egg\.entity\.(ovbu:\w+)\.name', k)
        if m: out[k] = ui['egg'].replace('%s', out[f'entity.{m[1]}.name'])
    for k, v in ui.items():
        out['ovbu.ui.' + k] = v.replace('%s', '%1')  # parâmetro posicional do Bedrock
    for p in (RP, BP):
        kind = 'RP' if p == RP else 'BP'
        head = f'pack.name=Overgrown Vegetation: Bedrock Unofficial [{kind}]\npack.description={ui["note"]}\n'
        os.makedirs(p + '/texts', exist_ok=True)
        with open(f'{p}/texts/{lang}.lang', 'w', encoding='utf-8') as f:
            f.write(head)
            if p == RP: f.write(''.join(f'{k}={v}\n' for k, v in out.items()))
for p in (RP, BP):
    json.dump(list(T), open(p + '/texts/languages.json', 'w'))
    mf = json.load(open(p + '/manifest.json', encoding='utf-8'))
    mf['header'].update(name='pack.name', description='pack.description')
    json.dump(mf, open(p + '/manifest.json', 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
print('idiomas', len(T), 'chaves', len(out))
