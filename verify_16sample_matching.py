import numpy as np
from PIL import Image

img_path = '/Users/shristiupadhyay/Downloads/q-rotated-image-grid-forensics-server.bmp'
img = Image.open(img_path)
img_arr = np.array(img)

H, W, C = img_arr.shape
tile_size = 100
N_rows, N_cols = H // tile_size, W // tile_size

tiles = []
for r in range(N_rows):
    for c in range(N_cols):
        t = img_arr[r*tile_size:(r+1)*tile_size, c*tile_size:(c+1)*tile_size]
        tiles.append(t)

def get_d4_orientations(tile):
    orientations = []
    curr = tile
    for _ in range(4):
        orientations.append(curr)
        orientations.append(np.fliplr(curr))
        curr = np.rot90(curr, -1)
    return orientations

all_oriented = {}
for i, t in enumerate(tiles):
    oris = get_d4_orientations(t)
    for j, ori in enumerate(oris):
        all_oriented[(i, j)] = ori

# 16-sample edge signatures (16 pixels deep along border)
SIG_LEN = 16

def get_signatures(tile):
    # top, right, bottom, left
    top = tile[:SIG_LEN, :, :]
    right = tile[:, -SIG_LEN:, :]
    bottom = tile[-SIG_LEN:, :, :]
    left = tile[:, :SIG_LEN, :]
    return top, right, bottom, left

# For horizontal adjacent (Tile A on left, Tile B on right):
# Right border of A (100 x 16 x 3) matches Left border of B (100 x 16 x 3)
def match_h(tileA, tileB):
    rightA = tileA[:, -SIG_LEN:, :]
    leftB = tileB[:, :SIG_LEN, :]
    return np.mean((rightA.astype(float) - leftB.astype(float))**2)

# For vertical adjacent (Tile A on top, Tile B on bottom):
# Bottom border of A (16 x 100 x 3) matches Top border of B (16 x 100 x 3)
def match_v(tileA, tileB):
    botA = tileA[-SIG_LEN:, :, :]
    topB = tileB[:SIG_LEN, :, :]
    return np.mean((botA.astype(float) - topB.astype(float))**2)

# Outside frame border check (solid dark border + light dashed sentinel)
def is_top_frame(tile):
    return np.mean(tile[0, :, :]) < 30

def is_bottom_frame(tile):
    return np.mean(tile[-1, :, :]) < 30

def is_left_frame(tile):
    return np.mean(tile[:, 0, :]) < 30

def is_right_frame(tile):
    return np.mean(tile[:, -1, :]) < 30

grid = [None] * 36
used = set()

def solve(pos):
    if pos == 36:
        return True
    r, c = pos // 6, pos % 6
    
    for i in range(36):
        if i in used:
            continue
        for j in range(8):
            k = (i, j)
            t = all_oriented[k]
            
            # Frame constraints
            if r == 0 and not is_top_frame(t): continue
            if r == 5 and not is_bottom_frame(t): continue
            if c == 0 and not is_left_frame(t): continue
            if c == 5 and not is_right_frame(t): continue
            
            # Match top neighbor (16-sample MSE)
            if r > 0:
                top_neighbor = all_oriented[grid[(r-1)*6 + c]]
                if match_v(top_neighbor, t) > 1.0: # strict low MSE threshold
                    continue
                    
            # Match left neighbor (16-sample MSE)
            if c > 0:
                left_neighbor = all_oriented[grid[r*6 + (c-1)]]
                if match_h(left_neighbor, t) > 1.0: # strict low MSE threshold
                    continue
                    
            grid[pos] = k
            used.add(i)
            if solve(pos + 1):
                return True
            used.remove(i)
            grid[pos] = None
            
    return False

if solve(0):
    print("16-SAMPLE MSE STRICT SOLVER SUCCESS!")
    out = np.zeros((600, 600, 3), dtype=np.uint8)
    for idx, k in enumerate(grid):
        r, c = idx // 6, idx % 6
        out[r*100:(r+1)*100, c*100:(c+1)*100] = all_oriented[k]
    res_img = Image.fromarray(out)
    res_img.save('/Users/shristiupadhyay/Documents/tds-6/grid_strict_16.png')
else:
    print("Strict 16-sample solver failed to find zero-mismatch path, relaxing threshold slightly...")
