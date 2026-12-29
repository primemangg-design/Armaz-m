# Escadas e lajes do mod (roda depois do build.py, antes do i18n.py)
import json, os
H = os.path.dirname(os.path.abspath(__file__)); RP = H + '/out/OVBU_RP'; BP = H + '/out/OVBU_BP'
J = H + '/jar'; A = J + '/assets/overgrown_vegetation'
def w(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(d, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
EN = json.load(open(A + '/lang/en_us.json', encoding='utf-8'))
TT = json.load(open(RP + '/textures/terrain_texture.json'))['texture_data']
def box(x, y, z, sx, sy, sz): return {'origin': [x, y, z], 'size': [sx, sy, sz]}
LOW, UP = box(-8, 0, -8, 16, 8, 16), box(-8, 8, -8, 16, 8, 16)
SHAPES = {'slab_bottom': [LOW], 'slab_top': [UP],
          'stairs_bottom': [LOW, box(-8, 8, -8, 16, 8, 8)], 'stairs_top': [UP, box(-8, 0, -8, 16, 8, 8)]}
for n, boxes in SHAPES.items():
    cubes = [{**b, 'uv': {f: {'uv': [0, 0], 'uv_size': [b['size'][0 if f not in ('east', 'west') else 2], b['size'][2 if f in ('up', 'down') else 1]]}
                          for f in ('north', 'south', 'east', 'west', 'up', 'down')}} for b in boxes]
    w(f'{RP}/models/blocks/{n}.geo.json', {'format_version': '1.21.0', 'minecraft:geometry': [{
        'description': {'identifier': f'geometry.ovbu.{n}', 'texture_width': 16, 'texture_height': 16},
        'bones': [{'name': 'block', 'pivot': [0, 0, 0], 'cubes': cubes}]}]})
lines = []
for bid, tex in (('overgrown_stairs', 'overgrown_planks'), ('overgrown_stone_stairs', 'overgrown_block'),
                 ('overgrown_slab', 'overgrown_planks'), ('overgrown_block_slab', 'overgrown_block')):
    stairs = 'stairs' in bid; kind = 'stairs' if stairs else 'slab'
    key = f'ovbu_{tex}'; assert key in TT, key
    def shape(half):
        b = SHAPES[f'{kind}_{half}']
        return {'minecraft:geometry': f'geometry.ovbu.{kind}_{half}', 'minecraft:collision_box': b if stairs else b[0],
                'minecraft:selection_box': box(-8, 0, -8, 16, 16, 16) if stairs else b[0]}
    traits = {'minecraft:placement_position': {'enabled_states': ['minecraft:vertical_half']}}
    perms = [{'condition': f"q.block_state('minecraft:vertical_half') == '{h}'", 'components': shape(h)} for h in ('bottom', 'top')]
    if stairs:
        traits['minecraft:placement_direction'] = {'enabled_states': ['minecraft:cardinal_direction']}
        perms += [{'condition': f"q.block_state('minecraft:cardinal_direction') == '{d}'",
                   'components': {'minecraft:transformation': {'rotation': [0, r, 0]}}} for d, r in (('north', 0), ('west', 90), ('south', 180), ('east', -90))]
    w(f'{BP}/blocks/{bid}.json', {'format_version': '1.21.130', 'minecraft:block': {
        'description': {'identifier': f'ovbu:{bid}', 'menu_category': {'category': 'construction'}, 'traits': traits},
        'components': {**shape('bottom'), 'minecraft:material_instances': {'*': {'texture': key, 'render_method': 'opaque'}},
                       'minecraft:destructible_by_mining': {'seconds_to_destroy': 1.5},
                       'minecraft:destructible_by_explosion': {'explosion_resistance': 3}, 'minecraft:light_dampening': 0},
        'permutations': perms}})
    rec = json.load(open(f'{J}/data/overgrown_vegetation/recipes/{bid}.json'))
    wd = max(map(len, rec['pattern'])); ing = f'ovbu:{tex}'
    w(f'{BP}/recipes/{bid}.json', {'format_version': '1.21.100', 'minecraft:recipe_shaped': {
        'description': {'identifier': f'ovbu:{bid}'}, 'tags': ['crafting_table'], 'pattern': [r.ljust(wd) for r in rec['pattern']],
        'key': {'A': {'item': ing}}, 'unlock': [{'item': ing}], 'result': {'item': f'ovbu:{bid}', 'count': rec['result']['count']}}})
    lines.append(f'tile.ovbu:{bid}.name={EN["block.overgrown_vegetation." + bid]}\n')
# bancada de pesquisa e instrumentos (texturas do jogo base, como no Java)
TT_ = json.load(open(RP + '/textures/terrain_texture.json'))
def tex(n, p):
    TT_['texture_data'][n] = {'textures': 'textures/blocks/' + p}; return {'texture': n, 'render_method': 'alpha_test'}
top, side, bot = tex('ovbu_bench_top', 'fletcher_table_top'), tex('ovbu_bench_side', 'fletcher_table_side1'), tex('ovbu_bench_bottom', 'planks_birch')
cop, gla = tex('ovbu_lens_end', 'copper_block'), tex('ovbu_lens_side', 'glass')
cal, ame = tex('ovbu_res_end', 'calcite'), tex('ovbu_res_side', 'budding_amethyst')
w(RP + '/textures/terrain_texture.json', TT_)
for bid, mats, comp in (('research_bench', {'*': side, 'up': top, 'down': bot}, {'ovbu:bench': {}}),
                        ('research_lens', {'*': gla, 'up': cop, 'down': cop}, {}), ('ley_resonator', {'*': ame, 'up': cal, 'down': cal}, {})):
    w(f'{BP}/blocks/{bid}.json', {'format_version': '1.21.130', 'minecraft:block': {
        'description': {'identifier': f'ovbu:{bid}', 'menu_category': {'category': 'construction'}},
        'components': {'minecraft:geometry': 'minecraft:geometry.full_block', 'minecraft:material_instances': mats,
                       'minecraft:destructible_by_mining': {'seconds_to_destroy': 1.5}, 'minecraft:destructible_by_explosion': {'explosion_resistance': 3}, **comp}}})
    rec = json.load(open(f'{J}/data/overgrown_vegetation/recipes/{bid}.json'))
    wd = max(map(len, rec['pattern']))
    keys = {k: ({'tag': v['tag']} if 'tag' in v else {'item': v['item'].replace('overgrown_vegetation:', 'ovbu:')}) for k, v in rec['key'].items()}
    w(f'{BP}/recipes/{bid}.json', {'format_version': '1.21.100', 'minecraft:recipe_shaped': {
        'description': {'identifier': f'ovbu:{bid}'}, 'tags': ['crafting_table'], 'pattern': [r.ljust(wd) for r in rec['pattern']],
        'key': keys, 'unlock': [{'item': next(v['item'] for v in keys.values() if 'item' in v)}], 'result': {'item': f'ovbu:{bid}'}}})
    lines.append(f'tile.ovbu:{bid}.name={EN["block.overgrown_vegetation." + bid]}\n')
# criaturas em horda passam a perseguir jogadores de longe
for f_ in os.listdir(BP + '/entities'):
    e_ = json.load(open(f'{BP}/entities/{f_}', encoding='utf-8')); m_ = e_['minecraft:entity']
    if 'minecraft:behavior.nearest_attackable_target' not in m_['components']: continue
    m_.setdefault('component_groups', {})['ovbu:horde'] = {'minecraft:follow_range': {'value': 48, 'max': 48},
        'minecraft:behavior.nearest_attackable_target': {'priority': 2, 'must_see': False, 'within_radius': 48,
            'entity_types': [{'filters': {'test': 'is_family', 'subject': 'other', 'value': 'player'}, 'max_dist': 48}]}}
    m_.setdefault('events', {})['ovbu:horde'] = {'add': {'component_groups': ['ovbu:horde']}}
    w(f'{BP}/entities/{f_}', e_)
# energia ley: bomba e estaca, com as texturas do mod
import shutil
TT_ = json.load(open(RP + '/textures/terrain_texture.json'))
for n_ in ('side', 'top', 'bottom'):
    os.makedirs(RP + '/textures/blocks', exist_ok=True)
    shutil.copy(f'{A}/textures/block/ley_pump_{n_}.png', f'{RP}/textures/blocks/ovbu_ley_pump_{n_}.png')
    TT_['texture_data'][f'ovbu_ley_pump_{n_}'] = {'textures': f'textures/blocks/ovbu_ley_pump_{n_}'}
TT_['texture_data']['ovbu_stake'] = {'textures': 'textures/blocks/stripped_dark_oak_log'}
TT_['texture_data']['ovbu_stake_cap'] = {'textures': 'textures/blocks/copper_block'}
w(RP + '/textures/terrain_texture.json', TT_)
uv_ = {f: {'uv': [5, 2], 'uv_size': [6, 6 if f in ('up', 'down') else 14], **({'material_instance': 'cap'} if f == 'up' else {})} for f in ('north', 'south', 'east', 'west', 'up', 'down')}
w(RP + '/models/blocks/ley_stake.geo.json', {'format_version': '1.21.0', 'minecraft:geometry': [{'description': {'identifier': 'geometry.ovbu.ley_stake', 'texture_width': 16, 'texture_height': 16},
    'bones': [{'name': 'block', 'pivot': [0, 0, 0], 'cubes': [{**box(-3, 0, -3, 6, 14, 6), 'uv': uv_}]}]}]})
def mi_(t): return {'texture': t, 'render_method': 'alpha_test'}
for bid, comp in (('ley_pump', {'minecraft:geometry': 'minecraft:geometry.full_block', 'minecraft:material_instances': {'*': mi_('ovbu_ley_pump_side'), 'up': mi_('ovbu_ley_pump_top'), 'down': mi_('ovbu_ley_pump_bottom')}}),
                  ('ley_stake', {'minecraft:geometry': 'geometry.ovbu.ley_stake', 'minecraft:material_instances': {'*': mi_('ovbu_stake'), 'cap': mi_('ovbu_stake_cap')},
                                 'minecraft:collision_box': box(-3, 0, -3, 6, 14, 6), 'minecraft:selection_box': box(-3, 0, -3, 6, 14, 6), 'minecraft:light_dampening': 0})):
    w(f'{BP}/blocks/{bid}.json', {'format_version': '1.21.130', 'minecraft:block': {'description': {'identifier': f'ovbu:{bid}', 'menu_category': {'category': 'construction'}},
        'components': {**comp, 'ovbu:ley': {}, 'minecraft:destructible_by_mining': {'seconds_to_destroy': 1.5}}}})
    rec = json.load(open(f'{J}/data/overgrown_vegetation/recipes/{bid}.json'))
    wd = max(map(len, rec['pattern']))
    keys = {k: {'item': v['item'].replace('overgrown_vegetation:', 'ovbu:')} for k, v in rec['key'].items()}
    w(f'{BP}/recipes/{bid}.json', {'format_version': '1.21.100', 'minecraft:recipe_shaped': {'description': {'identifier': f'ovbu:{bid}'}, 'tags': ['crafting_table'],
        'pattern': [r.ljust(wd) for r in rec['pattern']], 'key': keys, 'unlock': [{'item': 'minecraft:copper_ingot'}], 'result': {'item': f'ovbu:{bid}'}}})
    lines.append(f'tile.ovbu:{bid}.name={EN["block.overgrown_vegetation." + bid]}\n')
open(RP + '/texts/en_US.lang', 'a', encoding='utf-8').write(''.join(lines))
for p in (RP, BP):
    m = json.load(open(p + '/manifest.json', encoding='utf-8')); m['header']['min_engine_version'] = [1, 21, 130]; w(p + '/manifest.json', m)
print('extras', len(lines))
