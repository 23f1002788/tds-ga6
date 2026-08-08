import numpy as np
from PIL import Image

img_path = '/Users/shristiupadhyay/Downloads/q-rotated-image-grid-forensics-server.bmp'
img = Image.open(img_path)
img_arr = np.array(img)

H, W, C = img_arr.shape
tile_size = 100
N_rows, N_cols = H // tile_size, W // tile_size

tiles = [img_arr[r*100:(r+1)*100, c*100:(c+1)*100] for r in range(6) for c in range(6)]

def get_d4(tile):
    res = []
    curr = tile
    for _ in range(4):
        res.append(curr)
        res.append(np.fliplr(curr))
        curr = np.rot90(curr, -1)
    return res

all_oriented = {}
for i, t in enumerate(tiles):
    for j, ori in enumerate(get_d4(t)):
        all_oriented[(i, j)] = ori

# Outer frame borders are solid dark (mean RGB < 35)
def is_top_frame(t): return np.mean(t[0, :, :]) < 35
def is_bottom_frame(t): return np.mean(t[-1, :, :]) < 35
def is_left_frame(t): return np.mean(t[:, 0, :]) < 35
def is_right_frame(t): return np.mean(t[:, -1, :]) < 35

def match_h(tA, tB):
    return np.array_equal(tA[:, -1, :], tB[:, 0, :])

def match_v(tA, tB):
    return np.array_equal(tA[-1, :, :], tB[0, :, :])

grid = [None] * 36
used = set()
solutions = []

def solve(pos):
    if pos == 36:
        solutions.append(list(grid))
        print(f"Found valid solution #{len(solutions)}!")
        return len(solutions) >= 5 # search up to 5 solutions
        
    r, c = pos // 6, pos % 6
    
    for i in range(36):
        if i in used:
            continue
        for j in range(8):
            k = (i, j)
            t = all_oriented[k]
            
            # Strict frame borders
            if r == 0 and not is_top_frame(t): continue
            if r == 5 and not is_bottom_frame(t): continue
            if c == 0 and not is_left_frame(t): continue
            if c == 5 and not is_right_frame(t): continue
            
            # Exact 0-error pixel match with top neighbor
            if r > 0:
                top_neighbor = all_oriented[grid[(r-1)*6 + c]]
                if not match_v(top_neighbor, t):
                    continue
                    
            # Exact 0-error pixel match with left neighbor
            if c > 0:
                left_neighbor = all_oriented[grid[r*6 + (c-1)]]
                if not match_h(left_neighbor, t):
                    continue
                    
            grid[pos] = k
            used.add(i)
            if solve(pos + 1):
                if len(solutions) >= 5: return True
            used.remove(i)
            grid[pos] = None
            
    return False

solve(0)
print(f"Total zero-mismatch 6x6 layout solutions found: {len(solutions)}")
