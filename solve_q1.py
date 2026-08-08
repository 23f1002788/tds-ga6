import sys
import numpy as np
from PIL import Image, ImageEnhance

def get_d4_orientations(tile):
    """
    Returns all 8 D4 transformations of a 2D tile:
    4 rotations x (original, mirrored)
    """
    orientations = []
    # 4 rotations
    curr = tile
    for _ in range(4):
        orientations.append(curr)
        orientations.append(np.fliplr(curr)) # Mirrored horizontally
        curr = np.rot90(curr, -1) # 90 deg clockwise
    return orientations

def edge_signature(tile, side, width=16):
    """
    Extracts narrow 16-sample edge signature for tile matching.
    side: 'top', 'bottom', 'left', 'right'
    """
    if side == 'top':
        return tile[:width, :].astype(np.float32)
    elif side == 'bottom':
        return tile[-width:, :].astype(np.float32)
    elif side == 'left':
        return tile[:, :width].astype(np.float32)
    elif side == 'right':
        return tile[:, -width:].astype(np.float32)

def match_score(sig1, sig2):
    """Calculates Mean Squared Error (MSE) between two edge signatures."""
    return np.mean((sig1 - sig2) ** 2)

def solve_grid(image_path):
    img = Image.open(image_path)
    img_arr = np.array(img)
    
    h, w = img_arr.shape[:2]
    tile_size = 100
    rows, cols = h // tile_size, w // tile_size
    
    print(f"Loaded image {w}x{h}, grid size {cols}x{rows} tiles of {tile_size}x{tile_size}")
    
    tiles = []
    for r in range(rows):
        for c in range(cols):
            t = img_arr[r*tile_size:(r+1)*tile_size, c*tile_size:(c+1)*tile_size]
            tiles.append(t)
            
    print(f"Extracted {len(tiles)} tiles.")
    print("Run matching and assembly algorithm to reconstruct full image...")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        solve_grid(sys.argv[1])
    else:
        print("Usage: python3 solve_q1.py <path_to_scrambled_image.bmp>")
