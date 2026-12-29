import json, os, re, glob, shutil, uuid, sys, math, collections
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(1, HERE)
from render import render
J = HERE + '/jar'; A = J + '/assets/overgrown_vegetation'; D = J + '/data/overgrown_vegetation'
OUT = HERE + '/out'; BP = OUT + '/OVBU_BP'; RP = OUT + '/OVBU_RP'
shutil.rmtree(OUT, ignore_errors=True)
NS = 'ovbu'; MOD = 'overgrown_vegetation'; VER = [0, 1, 0]
ST = json.load(open(HERE + '/stats.json'))

def jl(p): return json.load(open(p, encoding='utf-8'))
def w(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        if isinstance(o, str): f.write(o)
        else: json.dump(o, f, ensure_ascii=False, indent=1)
def cp(a, b):
    os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy(a, b)

lang_en = jl(A + '/lang/en_us.json')
lang_pt = jl(A + '/lang/pt_br.json') if os.path.exists(A + '/lang/pt_br.json') else {}
names = {}
def nm(key, mcid):
    names[key] = lang_pt.get(mcid) or lang_en.get(mcid) or mcid.split('.')[-1].replace('_', ' ').title()
skipped = collections.defaultdict(list)

# ---------------- BLOCOS ----------------
SKIP_B = re.compile(r'(stairs|slab|fence|_wall$|door|chest|barrel|corpse|sapling|sleeping_bag|research_|attachment_bench|ley_(pump|washer|ventilator|resonator|stake|pylon)|remains|overgrown_liana)')
terrain = {}

def texfile(ref):
    ns, p = ref.split(':') if ':' in ref else ('minecraft', ref)
    f = f'{A}/textures/{p}.png'
    return f if ns == MOD and os.path.exists(f) else None

VAN = {'grass_block_top': 'grass_top', 'grass_block_side': 'grass_side_carried', 'oak_log': 'log_oak',
       'oak_log_top': 'log_oak_top', 'oak_planks': 'planks_oak', 'bricks': 'brick', 'cobblestone': 'cobblestone',
       'stone': 'stone', 'dirt': 'dirt', 'rooted_dirt': 'dirt_with_roots', 'netherrack': 'netherrack', 'end_stone': 'end_stone'}

def texkey(ref):
    """devolve a chave de textura no terrain_texture, copiando o arquivo"""
    ns, p = ref.split(':') if ':' in ref else ('minecraft', ref)
    f = texfile(ref)
    if f:
        key = f'{NS}_' + p.replace('block/', '').replace('/', '_')
        if key not in terrain:
            im = Image.open(f).convert('RGBA')
            if im.height > im.width: im = im.crop((0, 0, im.width, im.width))
            os.makedirs(f'{RP}/textures/blocks', exist_ok=True); im.save(f'{RP}/textures/blocks/{key}.png')
            terrain[key] = {'textures': f'textures/blocks/{key}'}
        return key
    if ns == 'minecraft':
        b = p.split('/')[-1]; return VAN.get(b, b)   # textura que o jogo já tem
    return None

def load_model(ref):
    ns, p = ref.split(':') if ':' in ref else ('minecraft', ref)
    if ns != MOD: return {'parent': ref}
    m = jl(f'{A}/models/{p}.json')
    if 'parent' in m:
        pm = load_model(m['parent'])
        t = dict(pm.get('textures', {})); t.update(m.get('textures', {}))
        r = dict(pm); r.update({k: v for k, v in m.items() if k != 'parent'}); r['textures'] = t
        if 'parent' not in pm: r.pop('parent', None)
        else: r['parent'] = pm['parent']
        return r
    return dict(m)

def deref(t, v):
    n = 0
    while isinstance(v, str) and v.startswith('#') and n < 10:
        v = t.get(v[1:]); n += 1
    return v.get('sprite') if isinstance(v, dict) else v

def first_model(name):
    bs = jl(f'{A}/blockstates/{name}.json')
    if 'variants' in bs:
        v = bs['variants']
        key = '' if '' in v else next((k for k in v if 'axis=y' in k or 'half=lower' in k), next(iter(v)))
        e = v[key]; e = e[0] if isinstance(e, list) else e
        return [e['model']]
    res = []
    for part in bs['multipart']:
        if 'when' not in part:
            a = part['apply']; a = a[0] if isinstance(a, list) else a; res.append(a['model'])
    if not res:
        a = bs['multipart'][0]['apply']; a = a[0] if isinstance(a, list) else a; res = [a['model']]
    return res

def clampv(v, lo, hi): return max(lo, min(hi, v))

def elements_geo(bid, elements, textures):
    cubes = []; inst = {}
    for el in elements:
        f, t = el['from'], el['to']
        x0, y0, z0 = [clampv(f[i], -7, 23) for i in range(3)]
        x1, y1, z1 = [clampv(t[i], -7, 23) for i in range(3)]
        c = {'origin': [round(8 - x1, 4), round(y0, 4), round(z0 - 8, 4)],
             'size': [round(x1 - x0, 4), round(y1 - y0, 4), round(z1 - z0, 4)], 'uv': {}}
        r = el.get('rotation')
        if r and r.get('angle'):
            o = r['origin']; ang = r['angle']; ax = r['axis']
            c['pivot'] = [8 - o[0], o[1], o[2] - 8]
            c['rotation'] = [-ang if ax == 'x' else 0, -ang if ax == 'y' else 0, ang if ax == 'z' else 0]
        for face, fd in el.get('faces', {}).items():
            ref = deref(textures, fd.get('texture'))
            if not ref: continue
            k = texkey(ref)
            if not k: continue
            uv = fd.get('uv')
            if not uv:
                uv = {'north': [16-x1, 16-y1, 16-x0, 16-y0], 'south': [x0, 16-y1, x1, 16-y0],
                      'west': [z0, 16-y1, z1, 16-y0], 'east': [16-z1, 16-y1, 16-z0, 16-y0],
                      'up': [x0, z0, x1, z1], 'down': [x0, 16-z1, x1, 16-z0]}[face]
            uv = [clampv(u, 0, 16) for u in uv]
            u1, v1, u2, v2 = uv
            if face in ('up', 'down'): e = {'uv': [u2, v2], 'uv_size': [u1-u2, v1-v2]}
            else: e = {'uv': [u1, v1], 'uv_size': [u2-u1, v2-v1]}
            mi = 'm' + str(list(inst).index(k) if k in inst else len(inst))
            inst.setdefault(k, mi); e['material_instance'] = inst[k]
            if fd.get('rotation'): e['uv_rotation'] = fd['rotation']
            c['uv'][face] = e
        if c['uv']: cubes.append(c)
    return cubes, inst

ORE_DROP = {'coal': 'minecraft:coal', 'iron': 'minecraft:raw_iron', 'copper': 'minecraft:raw_copper',
            'gold': 'minecraft:raw_gold', 'diamond': 'minecraft:diamond', 'emerald': 'minecraft:emerald',
            'lapis': 'minecraft:lapis_lazuli', 'redstone': 'minecraft:redstone',
            'fungal': NS + ':raw_fungal_metal', 'conduit': NS + ':raw_conduit'}
blocks_done = {}
rpblocks = {'format_version': [1, 1, 0]}
block_ids = [k.split('.')[2] for k in lang_en if k.startswith(f'block.{MOD}.') and k.count('.') == 2]
for bid in block_ids:
    if SKIP_B.search(bid) or not os.path.exists(f'{A}/blockstates/{bid}.json'):
        skipped['blocos'].append(bid); continue
    try:
        models = [load_model(m) for m in first_model(bid)]
    except Exception:
        skipped['blocos'].append(bid); continue
    m = models[0]; t = m.get('textures', {}); parent = (m.get('parent') or '').split('/')[-1]
    comp = {}; kind = None
    def tk(*ks):
        for k in ks:
            v = deref(t, t.get(k))
            if v:
                r = texkey(v)
                if r: return r
    def mi(k, rm='opaque'): return {'texture': k, 'render_method': rm}
    elements = [e for mm in models for e in mm.get('elements', [])]
    if parent == 'cube_all' and tk('all'):
        comp['minecraft:material_instances'] = {'*': mi(tk('all'))}; kind = 'cube'
    elif parent == 'leaves' and tk('all'):
        comp['minecraft:material_instances'] = {'*': mi(tk('all'), 'alpha_test')}; kind = 'cube'
    elif parent.startswith('cube_column') and tk('side'):
        s = mi(tk('side')); e = mi(tk('end', 'side'))
        comp['minecraft:material_instances'] = {'*': s, 'up': e, 'down': e}; kind = 'cube'
    elif parent.startswith('cube_bottom_top') and tk('side'):
        comp['minecraft:material_instances'] = {'*': mi(tk('side')), 'up': mi(tk('top', 'side')), 'down': mi(tk('bottom', 'side'))}; kind = 'cube'
    elif parent == 'cube' and tk('up', 'north'):
        comp['minecraft:material_instances'] = {'*': mi(tk('north', 'up')), **{f: mi(tk(f, 'north', 'up')) for f in ('up', 'down', 'east', 'west', 'south', 'north')}}; kind = 'cube'
    elif parent in ('cross', 'tinted_cross') and tk('cross'):
        comp['minecraft:material_instances'] = {'*': {**mi(tk('cross'), 'alpha_test_single_sided'), 'ambient_occlusion': False, 'face_dimming': False}}
        comp['minecraft:geometry'] = 'minecraft:geometry.cross'; kind = 'plant'
    elif elements:
        cubes, inst = elements_geo(bid, elements, t)
        if cubes:
            gid = f'geometry.{NS}.{bid}'
            w(f'{RP}/models/blocks/{bid}.geo.json', {'format_version': '1.21.0', 'minecraft:geometry': [{
                'description': {'identifier': gid, 'texture_width': 16, 'texture_height': 16,
                                'visible_bounds_width': 3, 'visible_bounds_height': 3, 'visible_bounds_offset': [0, .5, 0]},
                'bones': [{'name': 'block', 'pivot': [0, 0, 0], 'cubes': cubes}]}]})
            mats = {v: mi(k, 'alpha_test') for k, v in inst.items()}
            mats['*'] = mi(next(iter(inst)), 'alpha_test')
            comp['minecraft:material_instances'] = mats; comp['minecraft:geometry'] = gid
            ys = [c['origin'][1] + c['size'][1] for c in cubes]; xs = [c['size'][0] for c in cubes]; zs = [c['size'][2] for c in cubes]
            kind = 'cube' if (max(xs) >= 14 and max(zs) >= 14 and max(ys) >= 15) else 'shape'
            top = clampv(max(ys), 1, 16)
    if not kind:
        skipped['blocos'].append(bid); continue
    if kind != 'plant' and (re.search(r'(bush|selaginella|clubmoss$)', bid) or (elements and parent not in ('cube_all', 'leaves') and all(min(abs(e_['to'][i] - e_['from'][i]) for i in range(3)) <= 0.5 for e_ in elements))):
        kind = 'plant'
    if 'minecraft:geometry' not in comp: comp['minecraft:geometry'] = 'minecraft:geometry.full_block'
    soft = kind == 'plant' or re.search(r'(leaves|moss|carpet|film|litter|sprouts|vine|fern|roots?$|web|tendril|frond|sac|fungus|lichen|tassel)', bid)
    wood = re.search(r'(log|wood|plank|trunk|branch|stem|buttress|stigmaria|prototaxites)', bid)
    comp['minecraft:destructible_by_mining'] = {'seconds_to_destroy': 0.05 if kind == 'plant' else 0.4 if soft else 2.5 if 'ore' in bid else 1.5 if wood else 1.0}
    comp['minecraft:destructible_by_explosion'] = {'explosion_resistance': 0.2 if soft else 3}
    if kind == 'plant' or (kind == 'shape' and soft):
        comp['minecraft:collision_box'] = False
        comp['minecraft:selection_box'] = {'origin': [-6, 0, -6], 'size': [12, 12 if kind == 'plant' else top, 12]}
        comp['minecraft:light_dampening'] = 0
    elif kind == 'shape':
        comp['minecraft:collision_box'] = {'origin': [-8, 0, -8], 'size': [16, top, 16]}
        comp['minecraft:light_dampening'] = 0
    if re.search(r'(glow|foxfire|crystal|lantern|flower)', bid): comp['minecraft:light_emission'] = 7
    if soft: comp['minecraft:flammable'] = True
    om = re.search(r'(coal|iron|copper|gold|diamond|emerald|lapis|redstone|fungal|conduit)_ore', bid)
    if om:
        lt = f'loot_tables/{NS}/blocks/{bid}.json'
        w(f'{BP}/{lt}', {'pools': [{'rolls': 1, 'entries': [{'type': 'item', 'name': ORE_DROP[om.group(1)], 'weight': 1}]}]})
        comp['minecraft:loot'] = lt
    ident = f'{NS}:{bid}'
    w(f'{BP}/blocks/{bid}.json', {'format_version': '1.21.100', 'minecraft:block': {
        'description': {'identifier': ident, 'menu_category': {'category': 'nature'}}, 'components': comp}})
    snd = 'wood' if wood else 'grass' if soft else 'stone' if re.search(r'(stone|ore|slate|brick|rack|crust|crystal)', bid) else 'gravel'
    rpblocks[ident] = {'sound': snd}
    nm(f'tile.{ident}.name', f'block.{MOD}.{bid}')
    blocks_done[bid] = comp

# ---------------- ITENS ----------------
item_tex = {}
def add_icon(key, img):
    os.makedirs(f'{RP}/textures/items', exist_ok=True); img.save(f'{RP}/textures/items/{key}.png')
    item_tex[key] = {'textures': f'textures/items/{key}'}

item_ids = [k.split('.')[2] for k in lang_en if k.startswith(f'item.{MOD}.') and k.count('.') == 2 and not k.endswith('spawn_egg')]
items_done = []
FOOD = re.compile(r'(glowberry|vine_fruit|beef|porkchop|mutton|chicken|rotten_flesh|meat|spider_eye|roasted_spores)')
for iid in item_ids:
    if iid in blocks_done: continue
    mp = f'{A}/models/item/{iid}.json'; tex = None
    if os.path.exists(mp):
        try:
            mm = load_model(f'{MOD}:item/{iid}')
            for k in ('layer0', 'all', 'texture', 'particle'):
                v = deref(mm.get('textures', {}), mm.get('textures', {}).get(k))
                if v and texfile(v): tex = texfile(v); break
        except Exception: pass
    if not tex and os.path.exists(f'{A}/textures/item/{iid}.png'): tex = f'{A}/textures/item/{iid}.png'
    if not tex: skipped['itens'].append(iid); continue
    im = Image.open(tex).convert('RGBA')
    if im.height > im.width: im = im.crop((0, 0, im.width, im.width))
    key = f'{NS}_{iid}'; add_icon(key, im)
    c = {'minecraft:icon': key, 'minecraft:max_stack_size': 64}
    cat = 'items'
    tool = re.match(r'conduit_(sword|pickaxe|axe|shovel|hoe)$', iid)
    arm = re.match(r'conduit_(helmet|chestplate|leggings|boots)$', iid)
    if tool:
        k = tool.group(1); cat = 'equipment'
        c.update({'minecraft:max_stack_size': 1, 'minecraft:hand_equipped': True,
                  'minecraft:durability': {'max_durability': 1200},
                  'minecraft:damage': {'sword': 8, 'axe': 7, 'pickaxe': 5, 'shovel': 4, 'hoe': 2}[k],
                  'minecraft:enchantable': {'slot': k, 'value': 14}})
        tag = {'pickaxe': "q.any_tag('stone','metal','rock','minecraft:is_pickaxe_item_destructible')",
               'axe': "q.any_tag('wood','minecraft:is_axe_item_destructible')",
               'shovel': "q.any_tag('dirt','sand','gravel','grass','minecraft:is_shovel_item_destructible')",
               'hoe': "q.any_tag('minecraft:is_hoe_item_destructible')"}.get(k)
        if tag: c['minecraft:digger'] = {'use_efficiency': True, 'destroy_speeds': [{'block': {'tags': tag}, 'speed': 8}]}
    elif arm:
        k = arm.group(1); cat = 'equipment'
        slot, prot, dur = {'helmet': ('slot.armor.head', 3, 400), 'chestplate': ('slot.armor.chest', 8, 580),
                           'leggings': ('slot.armor.legs', 6, 540), 'boots': ('slot.armor.feet', 3, 470)}[k]
        c.update({'minecraft:max_stack_size': 1, 'minecraft:durability': {'max_durability': dur},
                  'minecraft:wearable': {'slot': slot, 'protection': prot}})
    elif iid in ('protective_mask', 'mouth_cloth'):
        cat = 'equipment'
        c.update({'minecraft:max_stack_size': 1, 'minecraft:wearable': {'slot': 'slot.armor.head', 'protection': 1}})
    elif iid in ('cure_draught', 'wither_draught'):
        c.update({'minecraft:max_stack_size': 16, 'minecraft:use_animation': 'drink',
                  'minecraft:use_modifiers': {'use_duration': 1.6, 'movement_modifier': .35},
                  'minecraft:food': {'can_always_eat': True, 'nutrition': 0, 'saturation_modifier': 0}})
    elif FOOD.search(iid):
        good = iid.startswith(('cooked', 'roasted'))
        c.update({'minecraft:use_animation': 'eat', 'minecraft:use_modifiers': {'use_duration': 1.6, 'movement_modifier': .35},
                  'minecraft:food': {'nutrition': 6 if good else 3, 'saturation_modifier': .6 if good else .2, 'can_always_eat': False}})
    w(f'{BP}/items/{iid}.json', {'format_version': '1.21.100', 'minecraft:item': {
        'description': {'identifier': f'{NS}:{iid}', 'menu_category': {'category': cat}}, 'components': c}})
    nm(f'item.{NS}:{iid}', f'item.{MOD}.{iid}'); items_done.append(iid)
    if iid == 'protective_mask':
        g_ = jl(f'{A}/geo/armor/protective_mask.geo.json')
        cubes = [c_ for b_ in g_['minecraft:geometry'][0]['bones'] for c_ in b_.get('cubes', [])]
        d_ = g_['minecraft:geometry'][0]['description']; d_['identifier'] = f'geometry.{NS}.mask'
        g_['minecraft:geometry'][0]['bones'] = [{'name': 'head', 'pivot': [0, 24, 0], 'cubes': cubes}]
        w(f'{RP}/models/entity/protective_mask.geo.json', g_)
        cp(f'{A}/textures/armor/protective_mask.png', f'{RP}/textures/models/armor/{NS}_mask.png')
        w(f'{RP}/attachables/{iid}.json', {'format_version': '1.10.0', 'minecraft:attachable': {'description': {
            'identifier': f'{NS}:{iid}', 'materials': {'default': 'entity_alphatest', 'enchanted': 'entity_alphatest_glint'},
            'textures': {'default': f'textures/models/armor/{NS}_mask', 'enchanted': 'textures/misc/enchanted_item_glint'}, 'geometry': {'default': f'geometry.{NS}.mask'},
            'render_controllers': ['controller.render.armor' if False else 'controller.render.item_default']}}})
    if arm:
        piece = arm.group(1) if arm else 'helmet'
        layer = 2 if piece == 'leggings' else 1
        src = f'{A}/textures/models/armor/{"conduit" if arm else "protective_mask"}_layer_{layer}.png'
        if os.path.exists(src):
            tn = os.path.basename(src)[:-4]; cp(src, f'{RP}/textures/models/armor/{NS}_{tn}.png')
            geo = {'helmet': 'helmet', 'chestplate': 'chestplate', 'leggings': 'leggings', 'boots': 'boots'}[piece]
            w(f'{RP}/attachables/{iid}.json', {'format_version': '1.10.0', 'minecraft:attachable': {'description': {
                'identifier': f'{NS}:{iid}', 'materials': {'default': 'armor', 'enchanted': 'armor_enchanted'},
                'textures': {'default': f'textures/models/armor/{NS}_{tn}', 'enchanted': 'textures/misc/enchanted_item_glint'},
                'geometry': {'default': f'geometry.humanoid.armor.{geo}'},
                'scripts': {'parent_setup': f"variable.{ {'helmet':'helmet','chestplate':'chest','leggings':'leg','boots':'boot'}[piece] }_layer_visible = 0.0;"},
                'render_controllers': ['controller.render.armor']}}})

# itens que no Java usam textura do jogo base
def simple_item(iid, img, stack=16, extra=None):
    add_icon(f'{NS}_{iid}', img)
    c = {'minecraft:icon': f'{NS}_{iid}', 'minecraft:max_stack_size': stack}; c.update(extra or {})
    w(f'{BP}/items/{iid}.json', {'format_version': '1.21.100', 'minecraft:item': {'description': {'identifier': f'{NS}:{iid}', 'menu_category': {'category': 'items'}}, 'components': c}})
    nm(f'item.{NS}:{iid}', f'item.{MOD}.{iid}'); items_done.append(iid)
    if iid in skipped['itens']: skipped['itens'].remove(iid)
base_b = Image.open(f'{A}/textures/item/cure_draught.png').convert('RGBA')
r_, g_, b_, a_ = base_b.split()
simple_item('wither_draught', Image.merge('RGBA', (g_.point(lambda v: v*3//4), r_.point(lambda v: v//3), g_, a_)))
pw = Image.new('RGBA', (16, 16)); dr = ImageDraw.Draw(pw)
dr.polygon([(3, 12), (6, 7), (9, 6), (13, 11), (11, 13), (5, 13)], fill=(222, 222, 214, 255), outline=(120, 120, 110, 255))
dr.point([(7, 8), (8, 9), (6, 10), (10, 10)], fill=(255, 255, 255, 255))
simple_item('lime', pw, 64)

# ---------------- SONS ----------------
for f in glob.glob(A + '/sounds/**/*.ogg', recursive=True):
    cp(f, f'{RP}/sounds/{NS}/' + os.path.relpath(f, A + '/sounds'))
sd = {}
for k, v in jl(A + '/sounds.json').items():
    lst = []
    for s in v['sounds']:
        s = {'name': s} if isinstance(s, str) else s
        n = s['name'].split(':')[-1]
        if os.path.exists(f'{A}/sounds/{n}.ogg'):
            e = {'name': f'sounds/{NS}/{n}'}
            for p in ('pitch', 'volume'):
                if p in s: e[p] = s[p]
            lst.append(e)
    if lst: sd[f'{NS}.{k}'] = {'category': 'hostile', 'sounds': lst}
for f in glob.glob(A + '/sounds/scary/*.ogg'):
    n = os.path.basename(f)[:-4]
    sd[f'{NS}.scary.{n}'] = {'category': 'ambient', 'sounds': [f'sounds/{NS}/scary/{n}']}
w(f'{RP}/sounds/sound_definitions.json', {'format_version': '1.14.0', 'sound_definitions': sd})

# ---------------- MOBS ----------------
def vec(v):
    if isinstance(v, dict):
        if 'vector' in v: return vec(v['vector'])
        r = {k: vec(x) for k, x in v.items() if k in ('pre', 'post')}
        if r:
            if v.get('lerp_mode'): r['lerp_mode'] = v['lerp_mode']
            return r
        return None
    return v

def safe(n): return re.sub(r'[^A-Za-z0-9_.]', '_', n)

def conv_anim(a):
    out = {k: a[k] for k in ('loop', 'animation_length') if k in a}
    bones = {}
    for bn, ch in a.get('bones', {}).items():
        b = {}
        for cn in ('rotation', 'position', 'scale'):
            if cn not in ch: continue
            v = ch[cn]
            if isinstance(v, dict) and not ({'vector', 'pre', 'post'} & set(v)):
                kf = {t: vec(x) for t, x in v.items() if re.match(r'^-?[\d.]+$', t)}
                kf = {t: x for t, x in kf.items() if x is not None}
                if kf: b[cn] = kf
            else:
                x = vec(v)
                if x is not None: b[cn] = x
        if b: bones[bn] = b
    if bones: out['bones'] = bones
    return out

def geo_for(e):
    if e == 'root_guardian': return 'g1_root_guardian'
    m = re.match(r'(rooted|nursery)_parasitized_(\w+)', e)
    if m: return f'g1_{m.group(2)}_{m.group(1)}'
    m = re.match(r'parasitized_(\w+)', e)
    if m: return f'overgrown_{m.group(1)}'
    return e

FLY = {'meganeura', 'stenodictya_lobata', 'velophyll', 'seminaria', 'acumnes', 'drift_mimic', 'pedicula', 'vesicaria_no'}
PASSIVE = {'hylonomus', 'ianthasaurus', 'petrolacosaurus', 'coelurosauravus', 'giant_snail', 'stenodictya_nymph', 'protophasma', 'arthropleura'}
STILL = re.compile(r'(^rooted_|^nursery_|hive_node|^phyllosens$)')
BASE = {'cow': (16, 4), 'sheep': (14, 3), 'pig': (14, 3), 'chicken': (8, 2), 'zombie': (24, 4), 'baby_zombie': (14, 3),
        'villager': (24, 4), 'skeleton': (22, 4), 'enderman': (40, 7), 'creeper': (22, 4), 'spider': (20, 3),
        'iron_golem': (100, 14), 'warden': (300, 24)}
ROLE_HP = {'hive_node': (60, 0), 'giant_snail': (40, 2)}

def dominant(im):
    cols = collections.Counter()
    for r, g, b, a in im.convert('RGBA').resize((64, 64), Image.NEAREST).getdata():
        if a > 200: cols[(r//24*24+12, g//24*24+12, b//24*24+12)] += 1
    l = [c for c, _ in cols.most_common(30)] or [(90, 120, 60)]
    base = l[0]
    spot = next((c for c in l[1:] if sum(abs(c[i]-base[i]) for i in range(3)) > 90), tuple(min(255, c+70) for c in base))
    return base, spot

EGG = ['......####......', '....########....', '...##########...', '...##########...', '..############..',
       '..############..', '.##############.', '.##############.', '.##############.', '.##############.',
       '.##############.', '..############..', '..############..', '...##########...', '....########....', '......####......']

def make_egg(geo, tex):
    base, spot = dominant(tex)
    im = Image.new('RGBA', (16, 16))
    for y, row in enumerate(EGG):
        for x, ch in enumerate(row):
            if ch != '#': continue
            f = 1.22 if x + y < 11 else .72 if x + y > 20 else 1.0
            c = spot if (x*7 + y*13 + x*y) % 11 < 2 else base
            edge = any(not (0 <= y+dy < 16 and 0 <= x+dx < 16 and EGG[y+dy][x+dx] == '#') for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)))
            if edge: f *= .5
            im.putpixel((x, y), tuple(min(255, int(v*f)) for v in c) + (255,))
    bones = {b['name'] for b in geo['minecraft:geometry'][0]['bones']}
    par = {b['name']: b.get('parent') for b in geo['minecraft:geometry'][0]['bones']}
    def under_head(n):
        seen = 0
        while n and seen < 30:
            if re.search(r'head|jaw|mandib|skull', n, re.I): return True
            n = par.get(n); seen += 1
        return False
    head = {n for n in bones if under_head(n)}
    part = render(geo, tex, (11, 10), yaw=12 if head else 35, pitch=8 if head else 20, only=head or None, ss=6, margin=1.0)
    al = part.getchannel('A'); part = ImageEnhance.Brightness(part).enhance(1.45); part = ImageEnhance.Contrast(part).enhance(1.15); part.putalpha(al)
    part.putalpha(part.getchannel('A').point(lambda a: 255 if a > 110 else 0))
    ring = Image.new('RGBA', (16, 16)); ring.paste(part, (3, 4), part)
    out = im.copy()
    for x in range(16):
        for y in range(16):
            if ring.getpixel((x, y))[3] == 0 and im.getpixel((x, y))[3] and any(
                0 <= x+dx < 16 and 0 <= y+dy < 16 and ring.getpixel((x+dx, y+dy))[3] for dx, dy in ((1,0),(-1,0),(0,1),(0,-1))):
                out.putpixel((x, y), tuple(int(v*.35) for v in base) + (255,))
    out.alpha_composite(ring)
    return out

animations_count = 0; mobs_done = []; previews = {}
ent_ids = [k.split('.')[2] for k in lang_en if k.startswith(f'entity.{MOD}.') and k.count('.') == 2]
for e in ent_ids:
    g = geo_for(e)
    gp = f'{A}/geo/{g}.geo.json'; tp = f'{A}/textures/entity/{g}.png'
    if not (os.path.exists(gp) and os.path.exists(tp)) or re.search(r'(_spine$|_cone$|_bomb$|_seed$|_bolt$|_spike$|_pod$|_cloud$|_lump$|_puddle$|wither_draught)', e):
        if f'item.{MOD}.{e}_spawn_egg' in lang_en: skipped['mobs'].append(e)
        continue
    geo = jl(gp); gid = f'geometry.{NS}.{e}'
    geo['minecraft:geometry'][0]['description']['identifier'] = gid
    geo['minecraft:geometry'] = geo['minecraft:geometry'][:1]
    for b_ in geo['minecraft:geometry'][0]['bones']:
        for k_ in ('name', 'parent'):
            if k_ in b_: b_[k_] = safe(b_[k_])
    w(f'{RP}/models/entity/{e}.geo.json', geo)
    tex = Image.open(tp).convert('RGBA')
    desc = geo['minecraft:geometry'][0]['description']
    ratio = desc.get('texture_height', 64) / desc.get('texture_width', 64)
    if os.path.exists(tp + '.mcmeta') and tex.height > tex.width * ratio: tex = tex.crop((0, 0, tex.width, int(tex.width*ratio)))
    os.makedirs(f'{RP}/textures/entity/{NS}', exist_ok=True); tex.save(f'{RP}/textures/entity/{NS}/{e}.png')
    bones = {b['name'] for b in geo['minecraft:geometry'][0]['bones']}

    # animações
    ap = f'{A}/animations/{g}.animation.json'; anims = {}
    if os.path.exists(ap):
        for n, a in jl(ap)['animations'].items():
            c = conv_anim(a)
            if 'bones' in c:
                c['bones'] = {safe(k): v for k, v in c['bones'].items() if safe(k) in bones}
                anims[n.split('.')[-1]] = c
    def pick(*ks): return next((k for k in ks if k in anims), None)
    idle = pick('idle', 'fly', 'hover', 'drift', 'relax', 'idle_closed', 'idle_disguise', 'float', 'perch_idle')
    walk = pick('walk', 'fly', 'chase', 'swim', 'run', 'drift')
    attack = pick('attack', 'attack_r', 'bite', 'lash', 'strike', 'fire', 'burst', 'pounce')
    used = {}; states = {}
    for slot, n in (('idle', idle), ('walk', walk), ('attack', attack), ('legs_idle', pick('legs_idle')), ('legs_walk', pick('legs_walk'))):
        if n:
            full = f'animation.{NS}.{e}.{slot}'; a = dict(anims[n])
            a['loop'] = slot != 'attack'; used[full] = a; states[slot] = full
    if used:
        w(f'{RP}/animations/{e}.animation.json', {'format_version': '1.8.0', 'animations': used}); animations_count += len(used)
    animate = []; short = {}
    moving = 'query.modified_move_speed > 0.05'
    for slot, full in states.items():
        short[slot] = full
        if slot in ('idle', 'legs_idle'):
            has = ('walk' if slot == 'idle' else 'legs_walk') in states
            animate.append({slot: f'!({moving})'} if has else slot)
        elif slot in ('walk', 'legs_walk'): animate.append({slot: moving})
        else: animate.append({slot: 'variable.attack_time > 0.0'})
    if 'head' in bones:
        short['look'] = 'animation.common.look_at_target'; animate.append('look')

    # recursos do cliente
    egg = f'{NS}_egg_{e}'; add_icon(egg, make_egg(geo, tex))
    scales = ST['stats'].get(e, {})
    d = {'identifier': f'{NS}:{e}', 'materials': {'default': 'entity_alphatest'},
         'textures': {'default': f'textures/entity/{NS}/{e}'}, 'geometry': {'default': gid},
         'render_controllers': ['controller.render.default'], 'spawn_egg': {'texture': egg, 'texture_index': 0}}
    if short: d['animations'] = short; d['scripts'] = {'animate': animate}
    w(f'{RP}/entity/{e}.entity.json', {'format_version': '1.10.0', 'minecraft:client_entity': {'description': d}})

    # comportamento
    s = ST['stats'].get(e, {}); sz = ST['sizes'].get(e)
    kind = next((k for k in sorted(BASE, key=len, reverse=True) if e.endswith(k)), None)
    hp, dmg = ROLE_HP.get(e, BASE.get(kind, (24, 4)))
    stage = 1.0
    if e.startswith('developed_'): stage = 1.7
    if e.startswith('rooted_'): stage = 2.0
    if e.startswith('nursery_'): stage = 2.4
    hp = int(s.get('maxHealth') or hp*stage); dmg = s.get('attackDamage') if s.get('attackDamage') is not None else round(dmg*(1 + (stage-1)*.4))
    spd = s.get('movementSpeed') or 0.25
    width = s.get('width') or (sz[0] if sz else 0.8); height = s.get('height') or (sz[1] if sz else 1.2)
    still = bool(STILL.search(e)); passive = e in PASSIVE; fly = e in FLY
    c = {'minecraft:type_family': {'family': [NS, e] + ([] if passive else [NS + '_hostile', 'monster', 'mob'])},
         'minecraft:collision_box': {'width': round(width, 2), 'height': round(height, 2)},
         'minecraft:health': {'value': hp, 'max': hp}, 'minecraft:physics': {}, 'minecraft:nameable': {},
         'minecraft:pushable': {'is_pushable': not still, 'is_pushable_by_piston': True},
         'minecraft:movement': {'value': 0.0 if still else min(spd, 0.35)},
         'minecraft:knockback_resistance': {'value': min(1.0, s.get('knockbackResistance') or (1.0 if still else 0.0))},
         'minecraft:experience_reward': {'on_death': f"query.last_hit_by_player ? {int(s.get('xpReward') or max(3, hp//6))} : 0"},
         'minecraft:behavior.look_at_player': {'priority': 7, 'look_distance': 8},
         'minecraft:behavior.hurt_by_target': {'priority': 1}}
    if fly:
        c.update({'minecraft:movement.fly': {}, 'minecraft:flying_speed': {'value': s.get('flyingSpeed') or 0.12},
                  'minecraft:navigation.fly': {'can_path_over_water': True}, 'minecraft:can_fly': {}, 'minecraft:jump.static': {},
                  'minecraft:behavior.random_hover': {'priority': 6, 'xz_dist': 8, 'y_dist': 4, 'hover_height': [1, 4]},
                  'minecraft:damage_sensor': {'triggers': [{'cause': 'fall', 'deals_damage': 'no'}]}})
    else:
        c.update({'minecraft:movement.basic': {}, 'minecraft:navigation.walk': {'can_path_over_water': True, 'avoid_damage_blocks': True},
                  'minecraft:jump.static': {}, 'minecraft:behavior.float': {'priority': 0}})
        if 'spider' in e: c['minecraft:can_climb'] = {}; c['minecraft:navigation.climb'] = c.pop('minecraft:navigation.walk')
        if not still: c['minecraft:behavior.random_stroll'] = {'priority': 6, 'speed_multiplier': 0.8}
    if passive:
        c['minecraft:behavior.panic'] = {'priority': 2, 'speed_multiplier': 1.4}
        c.pop('minecraft:behavior.hurt_by_target')
    elif dmg:
        c['minecraft:attack'] = {'damage': int(dmg)}
        c['minecraft:behavior.melee_box_attack'] = {'priority': 3, 'speed_multiplier': 1.2, 'track_target': not still}
        c['minecraft:behavior.nearest_attackable_target'] = {'priority': 2, 'must_see': True, 'entity_types': [
            {'filters': {'any_of': [{'test': 'is_family', 'subject': 'other', 'value': v} for v in ('player', 'villager', 'irongolem')]},
             'max_dist': s.get('followRange') or (6 if still else 24)}]}
    if s.get('armor'):
        # no Bedrock mobs não têm atributo de armadura: reduz o dano recebido
        c.setdefault('minecraft:damage_sensor', {'triggers': []})['triggers'].append(
            {'cause': 'all', 'damage_multiplier': round(1 - min(.6, s['armor']*.03), 2)})
    lt = f'{D}/loot_tables/entities/{e}.json'
    if os.path.exists(lt):
        pools = []
        for p in jl(lt).get('pools', []):
            ent = []
            for x in p.get('entries', []):
                if x.get('type') != 'minecraft:item': continue
                ns_, i = x['name'].split(':')
                if ns_ == MOD and i not in items_done and i not in blocks_done: continue
                n = x['name'] if ns_ == 'minecraft' else f'{NS}:{i}'
                o = {'type': 'item', 'name': n, 'weight': x.get('weight', 1)}
                for fn in x.get('functions', []):
                    if fn['function'].endswith('set_count') and isinstance(fn.get('count'), dict) and 'min' in fn['count']:
                        o['functions'] = [{'function': 'set_count', 'count': {'min': int(fn['count']['min']), 'max': int(fn['count']['max'])}}]
                ent.append(o)
            if ent: pools.append({'rolls': 1, 'entries': ent})
        if pools:
            w(f'{BP}/loot_tables/{NS}/entities/{e}.json', {'pools': pools})
            c['minecraft:loot'] = {'table': f'loot_tables/{NS}/entities/{e}.json'}
    w(f'{BP}/entities/{e}.json', {'format_version': '1.21.100', 'minecraft:entity': {
        'description': {'identifier': f'{NS}:{e}', 'is_spawnable': True, 'is_summonable': True}, 'components': c}})
    nm(f'entity.{NS}:{e}.name', f'entity.{MOD}.{e}')
    names[f'item.spawn_egg.entity.{NS}:{e}.name'] = 'Ovo: ' + names[f'entity.{NS}:{e}.name']
    mobs_done.append(e); previews[e] = (geo, tex)

# ---------------- RECEITAS ----------------
have = {f'{NS}:{x}' for x in items_done} | {f'{NS}:{x}' for x in blocks_done}
TAGS = {'minecraft:planks': 'minecraft:oak_planks', 'minecraft:logs': 'minecraft:oak_log', 'forge:string': 'minecraft:string'}
def rid(x):
    if isinstance(x, list): x = x[0]
    if isinstance(x, str): x = {'item': x}
    n = x.get('item') or TAGS.get(x.get('tag'))
    if not n: return None
    ns_, i = n.split(':')
    if ns_ == MOD: n = f'{NS}:{i}'; return n if n in have else None
    return n if ns_ == 'minecraft' else None
rec = 0
for f in glob.glob(D + '/recipes/**/*.json', recursive=True):
    r = jl(f); t = r.get('type', ''); name = os.path.basename(f)[:-5]
    res = r.get('result')
    if not res: continue
    res = {'item': res} if isinstance(res, str) else res
    out = rid({'item': res.get('item') or res.get('id')}) if (res.get('item') or res.get('id')) else None
    if not out: continue
    d = {'description': {'identifier': f'{NS}:{name}'}}
    if name == 'conduit_sword': r['pattern'] = [' P ', ' P ', ' A ']; r['key'].pop('S', None)
    if out == 'minecraft:tipped_arrow': out = 'minecraft:arrow'; res = dict(res, data=26)
    if t.endswith('crafting_shaped'):
        key = {k: rid(v) for k, v in r['key'].items()}
        if not all(key.values()): continue
        d.update({'tags': ['crafting_table'], 'pattern': r['pattern'], 'key': {k: {'item': v} for k, v in key.items()},
                  'unlock': [{'item': next(iter(key.values()))}], 'result': {'item': out, 'count': res.get('count', 1), **({'data': res['data']} if 'data' in res else {})}})
        o = {'format_version': '1.20.10', 'minecraft:recipe_shaped': d}
    elif t.endswith('crafting_shapeless'):
        ing = [rid(x) for x in r['ingredients']]
        if not all(ing): continue
        d.update({'tags': ['crafting_table'], 'ingredients': [{'item': x} for x in ing], 'unlock': [{'item': ing[0]}],
                  'result': {'item': out, 'count': res.get('count', 1)}})
        o = {'format_version': '1.20.10', 'minecraft:recipe_shapeless': d}
    elif t.endswith(('smelting', 'campfire_cooking', 'smoking', 'blasting')):
        i = rid(r['ingredient'])
        if not i: continue
        tag = {'smelting': 'furnace', 'campfire_cooking': 'campfire', 'smoking': 'smoker', 'blasting': 'blast_furnace'}[t.split(':')[-1]]
        d.update({'tags': [tag], 'input': i, 'output': out, 'unlock': [{'item': i}]})
        o = {'format_version': '1.20.10', 'minecraft:recipe_furnace': d}
    else: continue
    w(f'{BP}/recipes/{name}.json', o); rec += 1

# receitas próprias do port, para dar para jogar no sobrevivência
def shapeless(name, ing, out, n=1):
    global rec
    w(f'{BP}/recipes/port_{name}.json', {'format_version': '1.20.10', 'minecraft:recipe_shapeless': {
        'description': {'identifier': f'{NS}:port_{name}'}, 'tags': ['crafting_table'], 'ingredients': [{'item': i} for i in ing],
        'unlock': [{'item': ing[0]}], 'result': {'item': out, 'count': n}}}); rec += 1
shapeless('spore', ['minecraft:brown_mushroom', 'minecraft:rotten_flesh', 'minecraft:wheat_seeds'], NS + ':spore')
shapeless('cure', ['minecraft:glass_bottle', 'minecraft:red_mushroom', 'minecraft:sugar'], NS + ':cure_draught')
shapeless('wither', ['minecraft:glass_bottle', 'minecraft:fermented_spider_eye', 'minecraft:bone_meal'], NS + ':wither_draught')

# ---------------- CAPA, MANIFESTOS, TEXTOS ----------------
src_ = Image.open(HERE + '/capa_usuario.png').convert('RGB'); W_, H_ = src_.size
os.makedirs(f'{RP}/textures/ui', exist_ok=True); src_.resize((64, 64), Image.LANCZOS).save(f'{RP}/textures/ui/ovbu_credits.png')
os.makedirs(OUT, exist_ok=True); src_.save(OUT + '/capa.png')
bg_ = src_.crop(((W_-H_)//2, 0, (W_+H_)//2, H_)).resize((W_, W_)).filter(ImageFilter.GaussianBlur(28))
bg_ = ImageEnhance.Brightness(bg_).enhance(.45); bg_.paste(src_, (0, (W_-H_)//2))
for p in (BP, RP): os.makedirs(p, exist_ok=True); bg_.resize((256, 256), Image.LANCZOS).save(p + '/pack_icon.png')

u = lambda n: str(uuid.uuid5(uuid.NAMESPACE_URL, 'ovbu/' + n))
META = {'authors': ['yayuy (mod original)', 'Hkfatal (port não oficial)'], 'url': 'https://github.com/yayuy-01/overgrown-vegetation'}
desc = '§aPort não oficial§r de Overgrown Vegetation, criado por §eyayuy§r. Feito com permissão. v' + '.'.join(map(str, VER))
w(f'{BP}/manifest.json', {'format_version': 2, 'metadata': META, 'header': {'name': 'Overgrown Vegetation: Bedrock Unofficial [BP]', 'description': desc,
    'uuid': u('bp'), 'version': VER, 'min_engine_version': [1, 21, 100]},
    'modules': [{'type': 'data', 'uuid': u('bpd'), 'version': VER}, {'type': 'script', 'language': 'javascript', 'uuid': u('bps'), 'entry': 'scripts/main.js', 'version': VER}],
    'dependencies': [{'uuid': u('rp'), 'version': VER}, {'module_name': '@minecraft/server', 'version': '2.0.0'}, {'module_name': '@minecraft/server-ui', 'version': '2.0.0'}]})
w(f'{RP}/manifest.json', {'format_version': 2, 'metadata': META, 'header': {'name': 'Overgrown Vegetation: Bedrock Unofficial [RP]', 'description': desc,
    'uuid': u('rp'), 'version': VER, 'min_engine_version': [1, 21, 100]},
    'modules': [{'type': 'resources', 'uuid': u('rpm'), 'version': VER}]})
w(f'{RP}/textures/terrain_texture.json', {'resource_pack_name': NS, 'texture_name': 'atlas.terrain', 'padding': 8, 'num_mip_levels': 4, 'texture_data': terrain})
w(f'{RP}/textures/item_texture.json', {'resource_pack_name': NS, 'texture_name': 'atlas.items', 'texture_data': item_tex})
w(f'{RP}/blocks.json', rpblocks)
def first(rules, x):
    return next(g for g, rx in rules if re.search(rx, x))
B_RULES = [('Minérios', r'_ore$|root_crystal'), ('Folhas', r'leaves|canopy'),
    ('Madeira', r'log|wood|plank|trunk|branch|_stem|buttress|stigmaria|prototaxites|medullosa|horsetail|_rib$'),
    ('Solo e pedra', r'grass_block|dirt|stone|deepslate|netherrack|soul|crust|peat|brick|soil|nylium|overgrown_block|cambium|band|frame'),
    ('Órgãos e casulos', r'organ|sac|egg|cocoon|sleeping|husk|web|cave_blister|corrupted'),
    ('Cogumelos e fungos', r'fungus|bloom|mushroom|mycel|foxfire|caps|lichen|spore'),
    ('Cipós e raízes', r'vine|root|hang|tendril|liana|moss|tassel|hedge|weeping'), ('Plantas', r'')]
M_RULES = [('Parasitas iniciais', r'^parasitized_'), ('Parasitas desenvolvidos', r'^developed_'),
    ('Parasitas enraizados', r'^rooted_|root_guardian'), ('Ninhos', r'^nursery_|hive_node'),
    ('Caçadores', r'mnes$|arbora|gregaria|strobila|phyllosens|blight|gestatrix|vesicaria|seminaria|velophyll|pedicula|drift'), ('Criaturas', r'')]
I_RULES = [('equipment', 'Ferramentas e armas', r'conduit_(sword|pickaxe|axe|shovel|hoe|crossbow)$'),
    ('equipment', 'Armaduras e proteção', r'conduit_(helmet|chestplate|leggings|boots)$|mask|mouth_cloth|belt|sash'),
    ('items', 'Comidas e poções', r'berry|fruit|beef|porkchop|mutton|chicken|flesh|meat|eye$|roasted|draught'),
    ('items', 'Infecção e cura', r'spore|seed|probe|meter|filter|lime|sac'),
    ('items', 'Partes de criaturas', r'plate|gland|membrane|wing|scythe|bone|rib|hide|slime|shard|cone|tendon|spine|pulvinus|shield|core|feather|leather|wool|pearl'),
    ('items', 'Materiais', r'')]
groups = collections.OrderedDict()
def add_group(cat, title, ident, icon):
    g = groups.setdefault((cat, title), {'icon': icon, 'items': []}); g['items'].append(ident)
for title, _ in B_RULES:
    for b_ in blocks_done:
        if first(B_RULES, b_) == title: add_group('nature', title, f'{NS}:{b_}', f'{NS}:{b_}')
for title, _ in M_RULES:
    for e in mobs_done:
        if first(M_RULES, e) == title: add_group('items', title, f'{NS}:{e}_spawn_egg', f'{NS}:{e}_spawn_egg')
for cat, title, rx in I_RULES:
    for i in items_done:
        if next(t for c_, t, r_ in I_RULES if re.search(r_, i)) == title:
            add_group(cat, title, f'{NS}:{i}', f'{NS}:{i}')
            p_ = f'{BP}/items/{i}.json'; o_ = jl(p_); o_['minecraft:item']['description']['menu_category'] = {'category': cat}; w(p_, o_)
cats = collections.OrderedDict()
for n_, ((cat, title), g) in enumerate(groups.items()):
    key = f'{NS}:itemGroup.name.g{n_}'; names[key] = title
    cats.setdefault(cat, []).append({'group_identifier': {'name': key, 'icon': g['icon']}, 'items': g['items']})
w(f'{BP}/item_catalog/crafting_item_catalog.json', {'format_version': '1.21.60', 'minecraft:crafting_items_catalog': {
    'categories': [{'category_name': c_, 'groups': gs} for c_, gs in cats.items()]}})
print('grupos', [(t, len(g['items'])) for (_, t), g in groups.items()])

# ---------------- SCRIPT ----------------
MAP = {'grass_block': 'overgrown_grass_block', 'dirt': 'overgrown_dirt', 'coarse_dirt': 'overgrown_dirt', 'podzol': 'overgrown_dirt',
       'stone': 'overgrown_stone', 'andesite': 'overgrown_stone', 'diorite': 'overgrown_stone', 'granite': 'overgrown_stone',
       'deepslate': 'overgrown_deepslate', 'cobbled_deepslate': 'overgrown_cobbled_deepslate', 'netherrack': 'overgrown_netherrack',
       'end_stone': 'overgrown_end_stone', 'soul_sand': 'overgrown_soul_sand', 'soul_soil': 'overgrown_soul_soil'}
for o in ('coal', 'iron', 'copper', 'gold', 'diamond', 'emerald', 'lapis', 'redstone'):
    MAP[f'{o}_ore'] = f'overgrown_{o}_ore'; MAP[f'deepslate_{o}_ore'] = f'overgrown_deepslate_{o}_ore'
for t_ in ('oak', 'birch', 'spruce', 'jungle', 'acacia', 'dark_oak', 'mangrove', 'cherry'):
    MAP[f'{t_}_log'] = 'overgrown_log'; MAP[f'{t_}_leaves'] = 'overgrown_leaves'
MAP.update({'mycelium': 'overgrown_grass_block', 'grass_path': 'overgrown_dirt', 'farmland': 'overgrown_dirt', 'mud': 'overgrown_dirt',
    'rooted_dirt': 'overgrown_dirt', 'moss_block': 'overgrown_grass_block', 'sand': 'overgrown_dirt', 'red_sand': 'overgrown_dirt', 'gravel': 'overgrown_dirt',
    'sandstone': 'overgrown_stone', 'clay': 'overgrown_dirt', 'tuff': 'overgrown_stone', 'cobblestone': 'overgrown_bricks',
    'stone_bricks': 'overgrown_bricks', 'oak_planks': 'overgrown_planks', 'spruce_planks': 'overgrown_planks', 'birch_planks': 'overgrown_planks'})
for t_ in ('pale_oak',): MAP[f'{t_}_log'] = 'overgrown_log'; MAP[f'{t_}_leaves'] = 'overgrown_leaves'
MAP.update({k: 'overgrown_leaves' for k in ('azalea_leaves', 'azalea_leaves_flowered')})
MAP = {f'minecraft:{k}': f'{NS}:{v}' for k, v in MAP.items() if v in blocks_done}
PLANTS = [f'{NS}:{p}' for p in ('overgrown_growth', 'overgrown_bush', 'selaginella', 'clubmoss', 'overgrown_tall_fern',
          'overgrown_curled_fern', 'overgrown_spore_reed', 'overgrown_zenmai', 'overgrown_spore_bloom') if p in blocks_done]
cfg = {'map': MAP, 'plants': PLANTS,
       'hosts': {f'minecraft:{h}': f'{NS}:parasitized_{h}' for h in ('cow', 'sheep', 'pig', 'chicken', 'zombie', 'villager', 'skeleton', 'enderman', 'creeper', 'spider', 'iron_golem', 'warden') if f'parasitized_{h}' in mobs_done},
       'stage': {}, 'spawnEarly': [], 'spawnLate': [], 'sounds': [k for k in sd if '.scary.' in k]}
cfg['hosts']['minecraft:villager_v2'] = f'{NS}:parasitized_villager'
for h in ('cow', 'sheep', 'pig', 'chicken', 'zombie', 'villager', 'skeleton', 'enderman', 'creeper', 'spider', 'baby_zombie'):
    chain = [f'parasitized_{h}', f'developed_parasitized_{h}', f'rooted_parasitized_{h}', f'nursery_parasitized_{h}']
    for a_, b_ in zip(chain, chain[1:]):
        if a_ in mobs_done and b_ in mobs_done: cfg['stage'][f'{NS}:{a_}'] = f'{NS}:{b_}'
cfg['spawnEarly'] = [f'{NS}:{x}' for x in ('parasitized_zombie', 'parasitized_cow', 'parasitized_pig', 'parasitized_sheep', 'parasitized_chicken', 'parasitized_spider', 'hylonomus', 'stenodictya_nymph') if x in mobs_done]
cfg['spawnLate'] = [f'{NS}:{x}' for x in ('parasitized_skeleton', 'parasitized_creeper', 'gregaria', 'venamnes', 'saltimnes', 'clipeimnes', 'pulmonoscorpius', 'meganeura', 'arbora') if x in mobs_done]
SPECIAL = {}
for e in mobs_done:
    k = ('nest' if e.startswith('nursery_') or e in ('hive_node', 'gestatrix') else
         'ranged' if re.search(r'vesicaria|seminaria|strobila|blight_fern|phyllosens|skeleton|root_guardian|^rooted_|velophyll', e) else
         'leap' if re.search(r'spider|saltimnes|venamnes|gregaria|falcimnes|pedicula', e) else None)
    if k: SPECIAL[f'{NS}:{e}'] = k
cfg['special'] = SPECIAL
LABEL = {k_: k_ for k_ in ('nest', 'ranged', 'leap')}
best = []
for title, _ in M_RULES:
    ms = []
    for e in mobs_done:
        if first(M_RULES, e) != title: continue
        ent = jl(f'{BP}/entities/{e}.json')['minecraft:entity']['components']
        ms.append({'id': f'{NS}:{e}', 'icon': f'textures/items/{NS}_egg_{e}', 'hp': ent['minecraft:health']['max'],
                   'dmg': ent.get('minecraft:attack', {}).get('damage', 0), 'special': LABEL.get(SPECIAL.get(f'{NS}:{e}'), 'none')})
    if ms: best.append({'g': 8 + [t_ for t_, _ in M_RULES].index(title), 'mobs': ms})
cfg['bestiary'] = best
src = open(HERE + '/main.js', encoding='utf-8').read()
w(f'{BP}/scripts/main.js', 'const CFG = ' + json.dumps(cfg) + ';\n' + src)

lang = ''.join(f'{k}={v}\n' for k, v in names.items())
for l in ('en_US', 'pt_BR'): w(f'{RP}/texts/{l}.lang', lang)
w(f'{RP}/texts/languages.json', ['en_US', 'pt_BR'])
def img(name, size, fill, edge, inner):
    im = Image.new('RGBA', size, edge); d_ = ImageDraw.Draw(im)
    d_.rectangle([1, 1, size[0]-2, size[1]-2], fill=inner); d_.rectangle([3, 3, size[0]-4, size[1]-4], fill=fill)
    os.makedirs(f'{RP}/textures/ui', exist_ok=True); im.save(f'{RP}/textures/ui/{name}.png')
    w(f'{RP}/textures/ui/{name}.json', {'nineslice_size': 4, 'base_size': list(size)})
# interface pintada com as texturas do próprio mod (nada gerado)
def tile(name, size, src, shade, border, light=None):
    t_ = Image.open(f'{HERE}/jar/assets/overgrown_vegetation/textures/block/{src}.png').convert('RGB').crop((0, 0, 16, 16))
    t_ = t_.point(lambda v: int(v * shade))
    im = Image.new('RGBA', size)
    for x in range(0, size[0], 16):
        for y in range(0, size[1], 16): im.paste(t_, (x, y))
    d_ = ImageDraw.Draw(im); W_, H_ = size
    d_.rectangle([0, 0, W_-1, H_-1], outline=(8, 10, 6, 255))
    d_.line([1, 1, W_-2, 1], fill=border); d_.line([1, 1, 1, H_-2], fill=border)
    d_.line([1, H_-2, W_-2, H_-2], fill=(16, 22, 10, 255)); d_.line([W_-2, 1, W_-2, H_-2], fill=(16, 22, 10, 255))
    if light: d_.rectangle([2, 2, W_-3, H_-3], outline=light)
    os.makedirs(f'{RP}/textures/ui', exist_ok=True); im.save(f'{RP}/textures/ui/{name}.png')
tile('ovbu_panel', (260, 200), 'overgrown_block', 0.34, (122, 150, 70, 255), (48, 66, 30, 255))
tile('ovbu_button', (236, 30), 'overgrown_planks', 0.62, (116, 140, 70, 255))
tile('ovbu_hover', (236, 30), 'overgrown_planks', 1.0, (206, 236, 120, 255), (206, 236, 120, 255))
def state(tex):
    return {'type': 'image', 'texture': f'textures/ui/{tex}', 'size': ['100%', '100%'], 'controls': [
        {'ic': {'type': 'image', 'size': [24, 24], 'anchor_from': 'left_middle', 'anchor_to': 'left_middle', 'offset': [4, 0], 'layer': 2,
            'bindings': [{'binding_name': '#form_button_texture', 'binding_name_override': '#texture', 'binding_type': 'collection', 'binding_collection_name': 'form_buttons'},
                         {'binding_name': '#form_button_texture_file_system', 'binding_name_override': '#texture_file_system', 'binding_type': 'collection', 'binding_collection_name': 'form_buttons'},
                         {'binding_type': 'view', 'source_property_name': "(not ((#texture = '') or (#texture = 'loading')))", 'target_property_name': '#visible'}]}},
        {'tx': {'type': 'label', 'text': '#form_button_text', 'color': [0.92, 1.0, 0.85], 'layer': 2, 'size': ['100% - 36px', 'default'],
            'anchor_from': 'left_middle', 'anchor_to': 'left_middle', 'offset': [32, 0],
            'bindings': [{'binding_name': '#form_button_text', 'binding_type': 'collection', 'binding_collection_name': 'form_buttons'}]}}]}
marker = '§o§v§r'
w(f'{RP}/ui/server_form.json', {
  'namespace': 'server_form',
  'long_form': {'modifications': [{'array_name': 'bindings', 'operation': 'insert_back', 'value': [
      {'binding_name': '#title_text'},
      {'binding_type': 'view', 'source_property_name': f"((#title_text - '{marker}') = #title_text)", 'target_property_name': '#visible'}]}]},
  'main_screen_content': {'modifications': [{'array_name': 'controls', 'operation': 'insert_back', 'value': [
      {'ovbu_factory': {'type': 'panel', 'size': ['100%', '100%'], 'factory': {'name': 'server_form_factory', 'control_ids': {'long_form': '@server_form.ovbu_form'}}}}]}]},
  'ovbu_button@common_buttons.light_text_button': {'$pressed_button_name': 'button.form_button_click', 'size': ['100%', 30],
      'controls': [{'default': state('ovbu_button')}, {'hover': state('ovbu_hover')}, {'pressed': state('ovbu_hover')}, {'locked': state('ovbu_button')}],
      'default_control': 'default', 'hover_control': 'hover', 'pressed_control': 'pressed', 'locked_control': 'locked',
      'bindings': [{'binding_type': 'collection_details', 'binding_collection_name': 'form_buttons'}]},
  'ovbu_row': {'type': 'panel', 'size': ['100%', 32], 'controls': [{'b@server_form.ovbu_button': {}}]},
  'ovbu_content': {'type': 'stack_panel', 'orientation': 'vertical', 'size': ['100%', '100%c'], 'anchor_from': 'top_left', 'anchor_to': 'top_left', 'controls': [
      {'banner': {'type': 'image', 'texture': 'textures/ui/ovbu_banner', 'size': [228, 32], 'layer': 3,
          'bindings': [{'binding_name': '#title_text'},
                       {'binding_type': 'view', 'source_property_name': "(not ((#title_text - '§o§h§r') = #title_text))", 'target_property_name': '#visible'}]}},
      {'body_wrap': {'type': 'panel', 'size': ['100%', '100%c + 8px'], 'controls': [
          {'body': {'type': 'label', 'text': '#form_text', 'size': ['100% - 8px', 'default'], 'color': [0.9, 0.96, 0.85], 'bindings': [{'binding_name': '#form_text'}]}}]}},
      {'list': {'type': 'stack_panel', 'orientation': 'vertical', 'size': ['100%', '100%c'], 'factory': {'name': 'buttons', 'control_name': 'server_form.ovbu_row'},
          'collection_name': 'form_buttons', 'bindings': [{'binding_name': '#form_button_length', 'binding_name_override': '#collection_length'}]}}]},
  'ovbu_form': {'type': 'panel', 'size': ['100%', '100%'], 'bindings': [{'binding_name': '#title_text'}], 'controls': [
      {'window': {'type': 'image', 'texture': 'textures/ui/ovbu_panel', 'size': [260, 200], 'layer': 2,
          'bindings': [{'binding_type': 'view', 'source_control_name': 'ovbu_form', 'source_property_name': f"(not ((#title_text - '{marker}') = #title_text))", 'target_property_name': '#visible'}],
          'controls': [
            {'title': {'type': 'label', 'text': '#title_text', 'color': [0.75, 0.95, 0.45], 'font_scale_factor': 1.2, 'anchor_from': 'top_middle', 'anchor_to': 'top_middle', 'offset': [0, 9], 'layer': 3,
                'bindings': [{'binding_type': 'view', 'source_control_name': 'ovbu_form', 'source_property_name': '#title_text', 'target_property_name': '#title_text'}]}},
            {'close@common.close_button': {'anchor_from': 'top_right', 'anchor_to': 'top_right', 'offset': [-5, 5], 'layer': 4}},
            {'scroll@common.scrolling_panel': {'size': [244, '100% - 34px'], 'anchor_from': 'bottom_middle', 'anchor_to': 'bottom_middle', 'offset': [0, -6], 'layer': 3,
                '$scrolling_content': 'server_form.ovbu_content', '$show_background': False}}]}}]}})

def patch(path, fn):
    d_ = json.load(open(path, encoding='utf-8')); fn(d_); w(path, d_)
def crossbow(d_):
    c_ = d_['minecraft:item']['components']
    c_.update({'minecraft:max_stack_size': 1, 'minecraft:hand_equipped': True, 'minecraft:durability': {'max_durability': 465},
        'minecraft:enchantable': {'slot': 'crossbow', 'value': 14},
        'minecraft:use_modifiers': {'use_duration': 72000, 'movement_modifier': 0.35},
        'minecraft:shooter': {'ammunition': [{'item': 'minecraft:arrow', 'use_offhand': True, 'search_inventory': True, 'use_in_creative': True}],
            'charge_on_draw': True, 'max_draw_duration': 1.25, 'scale_power_by_draw_duration': True}})
patch(f'{BP}/items/conduit_crossbow.json', crossbow)
for i_ in ('spore_meter', 'storage_belt'):
    patch(f'{BP}/items/{i_}.json', lambda d_: d_['minecraft:item']['components'].update({'minecraft:max_stack_size': 1}))
bp_h = json.load(open(f'{BP}/manifest.json', encoding='utf-8'))['header']
def mutual(d_):
    d_['dependencies'] = [{'uuid': bp_h['uuid'], 'version': bp_h['version']}]
patch(f'{RP}/manifest.json', mutual)
tile('ovbu_banner', (228, 32), 'overgrown_grass_block_side' if os.path.exists(f'{HERE}/jar/assets/overgrown_vegetation/textures/block/overgrown_grass_block_side.png') else 'overgrown_block', 1.0, (30, 44, 16, 255))

credit = ('Overgrown Vegetation: Bedrock Unofficial Port\nMod original, modelos, texturas e sons: yayuy\n'
          'https://github.com/yayuy-01/overgrown-vegetation\nPort feito por Hkfatal com permissão da autoria original (Discord, 28/12/2026).\n'
          'Não é oficial. Sairá do ar quando o port oficial for lançado.\nCódigo original sob licença MIT; assets usados com permissão.\n')
for p in (BP, RP): w(f'{p}/CREDITOS.txt', credit)
json.dump({'blocks': len(blocks_done), 'items': len(items_done), 'mobs': len(mobs_done), 'recipes': rec, 'sounds': len(sd),
           'anims': animations_count, 'has_pt': bool(lang_pt), 'skipped': skipped, 'mobs_list': mobs_done}, open(OUT + '/report.json', 'w'), indent=1)
print(len(blocks_done), 'blocos', len(items_done), 'itens', len(mobs_done), 'mobs', rec, 'receitas', len(sd), 'sons', animations_count, 'anims pt', bool(lang_pt))
print({k: len(v) for k, v in skipped.items()}, skipped.get('mobs'), skipped.get('itens'))
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "extras.py"), encoding="utf-8").read(), os.path.abspath("extras.py"), "exec"), {"__file__": os.path.abspath("extras.py")})
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n.py"), encoding="utf-8").read(), os.path.abspath("i18n.py"), "exec"), {"__file__": os.path.abspath("i18n.py")})
