import numpy as np
from PIL import Image
import sys, re

IMAGE_PATH = "/Users/shristiupadhyay/Downloads/q-rotated-image-grid-forensics-server.bmp"

im = Image.open(IMAGE_PATH).convert("RGB")
arr = np.array(im)
assert arr.shape[0] % 6 == 0 and arr.shape[1] % 6 == 0
TS = arr.shape[0] // 6

tiles = []
for i in range(6):
    for j in range(6):
        tiles.append(arr[i*TS:(i+1)*TS, j*TS:(j+1)*TS].copy())
tiles = np.array(tiles, dtype=np.int32)

def orient(t, o):
    r = o % 4
    m = o >= 4
    x = t[:, ::-1, :] if m else t
    return np.rot90(x, r)

def edges(x):
    return x[0, :, :], x[-1, :, :], x[:, 0, :], x[:, -1, :]

def is_frame(e):
    return e.mean() < 60 and e.std() < 40

info = {}
edge_arrs = {}
N = len(tiles)
for ti in range(N):
    for o in range(8):
        x = orient(tiles[ti], o)
        top, bottom, left, right = edges(x)
        sides = []
        if is_frame(top): sides.append("top")
        if is_frame(bottom): sides.append("bottom")
        if is_frame(left): sides.append("left")
        if is_frame(right): sides.append("right")
        info[(ti, o)] = frozenset(sides)
        edge_arrs[(ti, o)] = (top, bottom, left, right)

def required_frame(r, c, size=6):
    s = set()
    if r == 0: s.add("top")
    if r == size - 1: s.add("bottom")
    if c == 0: s.add("left")
    if c == size - 1: s.add("right")
    return frozenset(s)

positions = [(r, c) for r in range(6) for c in range(6)]
cand = {}
for pos in positions:
    req = required_frame(*pos)
    cand[pos] = [(ti, o) for ti in range(N) for o in range(8) if info[(ti, o)] == req]

def score(eA, eB):
    return np.mean((eA.astype(np.float64) - eB.astype(np.float64)) ** 2)

grid = {}
used = set()
sys.setrecursionlimit(10000)

def solve(idx, threshold=2000):
    if idx == 36:
        return True
    pos = positions[idx]
    r, c = pos
    options = []
    for (ti, o) in cand[pos]:
        if ti in used:
            continue
        top, bottom, left, right = edge_arrs[(ti, o)]
        s = 0.0
        if c > 0:
            ltile, lo = grid[(r, c - 1)]
            _, _, _, lright = edge_arrs[(ltile, lo)]
            s += score(lright, left)
        if r > 0:
            ttile, to = grid[(r - 1, c)]
            _, tbottom, _, _ = edge_arrs[(ttile, to)]
            s += score(tbottom, top)
        options.append((s, ti, o))
    options.sort(key=lambda x: x[0])
    for s, ti, o in options:
        if s > threshold:
            break
        grid[pos] = (ti, o)
        used.add(ti)
        if solve(idx + 1, threshold):
            return True
        used.remove(ti)
        del grid[pos]
    return False

ok = solve(0)
if not ok:
    grid.clear(); used.clear()
    ok = solve(0, threshold=1e9)

out = np.zeros_like(arr)
for (r, c), (ti, o) in grid.items():
    x = orient(tiles[ti].astype(np.uint8), o)
    out[r*TS:(r+1)*TS, c*TS:(c+1)*TS] = x

result_img = Image.fromarray(out)
result_img.save("/Users/shristiupadhyay/Documents/tds-6/nb_reconstructed.png")

# Crop band as in notebook
h, w, _ = out.shape
cx = w // 2
band = result_img.crop((cx - TS//2 - 15, 0, cx + TS//2 - 15, h))
band_rot = band.rotate(-90, expand=True)
band_big = band_rot.resize((band_rot.width * 5, band_rot.height * 5), Image.NEAREST).convert("L")
arr_b = np.array(band_big)
bw = np.where(arr_b > 128, 255, 0).astype("uint8")
Image.fromarray(bw).save("/Users/shristiupadhyay/Documents/tds-6/nb_token_band_bw.png")

print("Saved nb_reconstructed.png and nb_token_band_bw.png!")
