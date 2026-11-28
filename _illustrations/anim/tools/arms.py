import json, sys, numpy as np
sys.path.insert(0, 'tools')
from seg import components, cut
from PIL import Image
# joints in sheet pixels: shoulder, elbow, wrist, fingertip
J = {
 'armN': {1: ('N_hang',   [(148,95),(142,300),(152,420),(158,515)], 'free'),
          0: ('N_pocket', [(450,100),(420,290),(510,395),(550,470)], 'free'),
          2: ('N_chest',  [(745,105),(745,305),(885,240),(925,185)], 'phone'),
          4: ('N_half',   [(135,615),(140,800),(275,790),(330,745)], 'phone'),
          3: ('N_low',    [(500,590),(495,790),(515,905),(540,960)], 'phone'),
          5: ('N_thumb',  [(745,620),(745,800),(895,765),(935,715)], 'thumb')},
 'armF': {1: ('F_hang',   [(165,110),(165,320),(175,440),(185,545)], 'open'),
          0: ('F_cheer',  [(435,450),(500,250),(515,130),(515,70)], 'fist'),
          2: ('F_pump',   [(708,292),(840,388),(880,215),(880,160)], 'fist'),
          3: ('F_wave',   [(88,852),(262,872),(275,700),(270,610)], 'open'),
          5: ('F_wave2',  [(388,832),(520,882),(580,710),(560,625)], 'open'),
          4: ('F_startle',[(708,642),(805,792),(900,880),(962,935)], 'open')},
}
RIG_SHOULDER = {'armN': (40, 66), 'armF': (204, 84)}
out = {}
for sheet, mp in J.items():
    im, L, bg, comps = components(f'v2/{sheet}.png')
    hang = mp[1][1]
    s = 291.0 / np.hypot(hang[2][0]-hang[0][0], hang[2][1]-hang[0][1])
    for ci, (name, pts, group) in mp.items():
        img, off = cut(im, L, bg, comps[ci])
        img.save(f'v2/pieces/{name}.png')
        local = [[int(p[0]-off[0]), int(p[1]-off[1])] for p in pts]
        out[name] = dict(arm=sheet, group=group, scale=round(float(s), 4), joints=local, shoulder=RIG_SHOULDER[sheet], size=list(img.size))
        print(name, img.size, 'scale', round(s, 3))
json.dump(out, open('v2/arms.json', 'w'), indent=1)
