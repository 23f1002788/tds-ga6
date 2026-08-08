import numpy as np
from PIL import Image

img_path = '/Users/shristiupadhyay/Downloads/q-rotated-image-grid-forensics-server.bmp'
img = Image.open(img_path)
img_arr = np.array(img)

H, W, C = img_arr.shape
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
        print(f"Found solution #{len(solutions)}!")
        return True
        
    r, c = pos // 6, pos % 6
    
    for i in range(36):
        if i in used:
            continue
        for j in range(8):
            k = (i, j)
            t = all_oriented[k]
            
            if r > 0:
                top_neighbor = all_oriented[grid[(r-1)*6 + c]]
                if not match_v(top_neighbor, t):
                    continue
                    
            if c > 0:
                left_neighbor = all_oriented[grid[r*6 + (c-1)]]
                if not match_h(left_neighbor, t):
                    continue
                    
            grid[pos] = k
            used.add(i)
            if solve(pos + 1):
                return True
            used.remove(i)
            grid[pos] = None
            
    return False

solve(0)

if solutions:
    sol = solutions[0]
    out = np.zeros((600, 600, 3), dtype=np.uint8)
    for idx, k in enumerate(sol):
        r, c = idx // 6, idx % 6
        out[r*100:(r+1)*100, c*100:(c+1)*100] = all_oriented[k]
    img_out = Image.fromarray(out)
    img_out.save('/Users/shristiupadhyay/Documents/tds-6/grid_exact_0.png')
    print("Saved grid_exact_0.png!")
