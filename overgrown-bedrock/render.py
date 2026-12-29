# Renderizador simples de geometria Bedrock (prévia, ovos e capa)
import json, math
import numpy as np
from PIL import Image

def rot(rx, ry, rz):
    rx, ry, rz = map(math.radians, (-rx, -ry, rz))
    X = np.array([[1,0,0],[0,math.cos(rx),-math.sin(rx)],[0,math.sin(rx),math.cos(rx)]])
    Y = np.array([[math.cos(ry),0,math.sin(ry)],[0,1,0],[-math.sin(ry),0,math.cos(ry)]])
    Z = np.array([[math.cos(rz),-math.sin(rz),0],[math.sin(rz),math.cos(rz),0],[0,0,1]])
    return Z @ Y @ X

def around(p, R):
    M = np.eye(4); M[:3,:3] = R; M[:3,3] = np.array(p) - R @ np.array(p)
    return M

def quads(geo, pose=None, only=None):
    g = geo['minecraft:geometry'][0]
    bones = {b['name']: b for b in g.get('bones', [])}
    cache = {}
    def mat(n):
        if n not in cache:
            b = bones[n]; p = list(b.get('pivot', [0,0,0])); p[0] = -p[0]
            r = b.get('rotation', [0,0,0])
            a = (pose or {}).get(n, {})
            r = [r[i] + a.get('rotation', [0,0,0])[i] for i in range(3)]
            t = np.eye(4); q = a.get('position', [0,0,0]); t[:3,3] = [-q[0], q[1], q[2]]
            M = t @ around(p, rot(*r))
            par = b.get('parent')
            cache[n] = (mat(par) if par in bones else np.eye(4)) @ M
        return cache[n]
    out = []
    for n, b in bones.items():
        if only and n not in only: continue
        M = mat(n)
        for c in b.get('cubes', []):
            o = c['origin']; s = c['size']; inf = c.get('inflate', 0)
            x0, x1 = -(o[0]+s[0]) - inf, -o[0] + inf
            y0, y1 = o[1]-inf, o[1]+s[1]+inf
            z0, z1 = o[2]-inf, o[2]+s[2]+inf
            C = M
            if 'rotation' in c:
                p = list(c.get('pivot', [0,0,0])); p[0] = -p[0]
                C = M @ around(p, rot(*c['rotation']))
            # cantos: sup-esq, sup-dir, inf-dir, inf-esq vistos de fora
            F = {'north': [(x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0)],
                 'south': [(x1,y1,z1),(x0,y1,z1),(x0,y0,z1),(x1,y0,z1)],
                 'east':  [(x0,y1,z1),(x0,y1,z0),(x0,y0,z0),(x0,y0,z1)],
                 'west':  [(x1,y1,z0),(x1,y1,z1),(x1,y0,z1),(x1,y0,z0)],
                 'up':    [(x0,y1,z1),(x1,y1,z1),(x1,y1,z0),(x0,y1,z0)],
                 'down':  [(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)]}
            uv = c.get('uv', [0,0])
            if isinstance(uv, list):
                u, v = uv; w, h, d = [math.floor(k) for k in s]
                uv = {'east': ([u, v+d], [d, h]), 'north': ([u+d, v+d], [w, h]),
                      'west': ([u+d+w, v+d], [d, h]), 'south': ([u+2*d+w, v+d], [w, h]),
                      'up': ([u+d, v], [w, d]), 'down': ([u+d+w, v+d], [w, -d])}
            else:
                uv = {k: (f['uv'], f['uv_size']) for k, f in uv.items()}
            for face, pts in F.items():
                if face not in uv: continue
                (u, v), (du, dv) = uv[face]
                P = [(C @ np.array([*p,1.0]))[:3] for p in pts]
                out.append((P, [(u,v),(u+du,v),(u+du,v+dv),(u,v+dv)], face))
    tw = g['description'].get('texture_width', 64); th = g['description'].get('texture_height', 64)
    return out, tw, th

def render(geo, tex, size=(512,512), yaw=35, pitch=20, pose=None, only=None, ss=2, margin=.92):
    Q, tw, th = quads(geo, pose, only)
    W, H = size[0]*ss, size[1]*ss
    img = np.zeros((H,W,4), np.uint8); zb = np.full((H,W), 1e18)
    if not Q: return Image.fromarray(img).resize(size)
    T = np.array(tex.convert('RGBA')); sx, sy = T.shape[1]/tw, T.shape[0]/th
    a, b = math.radians(yaw), math.radians(pitch)
    Y = np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])
    X = np.array([[1,0,0],[0,math.cos(b),-math.sin(b)],[0,math.sin(b),math.cos(b)]])
    V = X @ Y
    proj = []
    for P, uv, face in Q:
        R = [V @ p for p in P]
        proj.append((R, uv, face))
    pts = np.array([p for R,_,_ in proj for p in R])
    lo, hi = pts.min(0), pts.max(0)
    # camera em -z olhando para +z: x da tela = x
    sc = margin*min(W/max(hi[0]-lo[0],1e-3), H/max(hi[1]-lo[1],1e-3))
    cx, cy = (lo[0]+hi[0])/2, (lo[1]+hi[1])/2
    shade = {'up':1.12,'down':.6,'north':1.0,'south':.75,'east':.82,'west':.82}
    for R, uv, face in proj:
        S = [((p[0]-cx)*sc+W/2, H/2-(p[1]-cy)*sc, p[2]) for p in R]
        for tri in ((0,1,2),(0,2,3)):
            (x0,y0,z0),(x1,y1,z1),(x2,y2,z2) = [S[i] for i in tri]
            den = (y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
            if abs(den) < 1e-6: continue
            mx, Mx = max(int(min(x0,x1,x2)),0), min(int(max(x0,x1,x2))+1,W-1)
            my, My = max(int(min(y0,y1,y2)),0), min(int(max(y0,y1,y2))+1,H-1)
            if mx > Mx or my > My: continue
            gx, gy = np.meshgrid(np.arange(mx,Mx+1)+.5, np.arange(my,My+1)+.5)
            l0 = ((y1-y2)*(gx-x2)+(x2-x1)*(gy-y2))/den
            l1 = ((y2-y0)*(gx-x2)+(x0-x2)*(gy-y2))/den
            l2 = 1-l0-l1
            inside = (l0>=-1e-4)&(l1>=-1e-4)&(l2>=-1e-4)
            if not inside.any(): continue
            z = l0*z0+l1*z1+l2*z2
            U = l0*uv[tri[0]][0]+l1*uv[tri[1]][0]+l2*uv[tri[2]][0]
            Vv = l0*uv[tri[0]][1]+l1*uv[tri[1]][1]+l2*uv[tri[2]][1]
            ti = np.clip((U*sx).astype(int),0,T.shape[1]-1); tj = np.clip((Vv*sy).astype(int),0,T.shape[0]-1)
            col = T[tj,ti]
            sub = zb[my:My+1,mx:Mx+1]
            ok = inside & (col[...,3]>25) & (z < sub)
            sub[ok] = z[ok]
            c = col[ok].astype(float); c[:,:3] = np.clip(c[:,:3]*shade[face],0,255); c[:,3] = 255
            img[my:My+1,mx:Mx+1][ok] = c.astype(np.uint8)
    return Image.fromarray(img).resize(size, Image.LANCZOS)
