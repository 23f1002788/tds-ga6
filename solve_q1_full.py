import numpy as np
from PIL import Image
import itertools

# Load image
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

print(f"Extracted {len(tiles)} tiles of size {tile_size}x{tile_size}.")

def get_d4_orientations(tile):
    orientations = []
    curr = tile
    for _ in range(4):
        orientations.append(curr)
        orientations.append(np.fliplr(curr))
        curr = np.rot90(curr, -1) # 90 deg CW
    return orientations

# Each tile has 8 orientations.
# We can index orientations as (tile_idx, ori_idx) -> transformed_tile
all_oriented_tiles = {}
for i, t in enumerate(tiles):
    oris = get_d4_orientations(t)
    for j, ori in enumerate(oris):
        all_oriented_tiles[(i, j)] = ori

# Edge extraction
# Top edge: top 1 row or top 16 rows?
# Adjacent original edges share exact border pixels or signature!
# Let's inspect difference between top row of one and bottom row of neighbor.
def get_edges(t):
    # top, right, bottom, left
    top = t[0, :, :]
    right = t[:, -1, :]
    bottom = t[-1, :, :]
    left = t[:, 0, :]
    return top, right, bottom, left

# Precompute edge profiles for all (tile_idx, ori_idx)
edge_profiles = {}
for k, t in all_oriented_tiles.items():
    edge_profiles[k] = get_edges(t)

def diff(e1, e2):
    return np.mean(np.abs(e1.astype(float) - e2.astype(float)))

# Solve layout
# Position grid 0..35: (r, c)
# Solve using backtracking / beam search
# Let's find corners / border tiles first by checking solid dark border / dashed sentinel
def is_top_border(e):
    # Dark border
    return np.mean(e) < 50

# Solve placement by backtracking with MRV / minimum edge difference
def solve():
    grid = [None] * 36 # Stores (tile_idx, ori_idx)
    used_tiles = set()

    def score_placement(r, c, k):
        top_e, right_e, bot_e, left_e = edge_profiles[k]
        score = 0.0
        
        # Check top neighbor
        if r > 0:
            top_neighbor = grid[(r-1)*6 + c]
            neighbor_bot = edge_profiles[top_neighbor][2]
            score += diff(top_e, neighbor_bot)
            
        # Check left neighbor
        if c > 0:
            left_neighbor = grid[r*6 + (c-1)]
            neighbor_right = edge_profiles[left_neighbor][1]
            score += diff(left_e, neighbor_right)
            
        return score

    def backtrack(pos):
        if pos == 36:
            return True
            
        r, c = pos // 6, pos % 6
        
        # Candidate tiles
        candidates = []
        for i in range(36):
            if i in used_tiles:
                continue
            for j in range(8):
                k = (i, j)
                s = score_placement(r, c, k)
                candidates.append((s, k))
                
        candidates.sort(key=lambda x: x[0])
        
        # Try best candidates
        for s, k in candidates[:10]: # beam of top 10
            if r > 0 or c > 0:
                if s > 30.0: # threshold for matching edges
                    continue
            grid[pos] = k
            used_tiles.add(k[0])
            if backtrack(pos + 1):
                return True
            used_tiles.remove(k[0])
            grid[pos] = None
            
        return False

    success = backtrack(0)
    print("Backtracking success:", success)
    
    if success:
        out = np.zeros((600, 600, 3), dtype=np.uint8)
        for idx, (tile_idx, ori_idx) in enumerate(grid):
            r, c = idx // 6, idx % 6
            out[r*100:(r+1)*100, c*100:(c+1)*100] = all_oriented_tiles[(tile_idx, ori_idx)]
        res_img = Image.fromarray(out)
        res_img.save('/Users/shristiupadhyay/Documents/tds-6/reconstructed_grid.png')
        print("Saved reconstructed_grid.png!")

solve()
