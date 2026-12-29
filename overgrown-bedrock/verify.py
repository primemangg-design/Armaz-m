import re,json
R='out/OVBU_RP/texts/'; base=None
for l in json.load(open(R+'languages.json')):
    d=dict(x.split('=',1) for x in open(R+l+'.lang',encoding='utf-8').read().splitlines())
    base=base or d
    assert set(d)==set(base),l
    assert all(v for v in d.values()),l
    for k in d: assert d[k].count('%1')==base[k].count('%1'),(l,k)
s=open('out/OVBU_BP/scripts/main.js',encoding='utf-8').read()
keys={k[8:] for k in base if k.startswith('ovbu.ui.')}
used=set(re.findall(r'tr\("(\w+)"',s))
used-={"ph","g"}; assert used<=keys,used-keys
cfg=s.split('\n')[0]
for m in re.findall(r'"id": ?"(ovbu:\w+)"',cfg): assert f'entity.{m}.name' in base,m
code=s.split('\n',1)[1]
print('ok; textos fixos restantes:',[x for x in re.findall(r'["`\'][^"`\'\n]*[áéíóúãõçê][^"`\'\n]*["`\']',code)])
