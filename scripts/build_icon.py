"""Generate a multi-size Windows ICO from the same vector geometry as assets/focus-player.svg.

Only Python stdlib. No font, image download, PIL or editor dependency.
Each RGBA PNG in the ICO is generated with 2x2 supersampling for smooth edges.
The SVG and palette must be kept in sync (see tests/test_modern_policy.py).
"""
import binascii
import math
from pathlib import Path
import struct
import zlib


BASE = (21, 25, 34)       # #151922 · Qt panel
BORDER = (65, 74, 87)    # #414A57 · subtle outline
INNER = (17, 23, 32)     # #111720 · center
ACCENT = (215, 241, 120) # #D7F178 · Qt accent
PLAY = (242, 243, 245)   # #F2F3F5 · Qt text


def in_triangle(x, y):
    # Triangle centroid: ((112 + 160 + 112) / 3, (98 + 128 + 158) / 3) = (128, 128).
    ax, ay = 112, 98
    bx, by = 160, 128
    cx, cy = 112, 158
    d1 = (x-ax)*(by-ay) - (y-ay)*(bx-ax)
    d2 = (x-bx)*(cy-by) - (y-by)*(cx-bx)
    d3 = (x-cx)*(ay-cy) - (y-cy)*(ax-cx)
    return (d1 >= 0 and d2 >= 0 and d3 >= 0) or (d1 <= 0 and d2 <= 0 and d3 <= 0)


def gradient(x, y, first, middle, last):
    t = min(1.0, max(0.0, (x+y)/512))
    a, b, k = (first, middle, t*2) if t <= .5 else (middle, last, (t-.5)*2)
    return tuple(round(p+(q-p)*k) for p, q in zip(a, b))


def distance_to_segment(x, y, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx-ax, by-ay
    t = max(0.0, min(1.0, ((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
    return math.hypot(x-ax-t*dx, y-ay-t*dy)


def sample(x, y):
    if x < 9 or x >= 247 or y < 9 or y >= 247:
        return 0, 0, 0, 0
    # Outer rounded rectangle and 3px outline, matching the vector master.
    px = min(max(x, 61), 195)
    py = min(max(y, 61), 195)
    edge = math.hypot(px-x, py-y)
    if edge > 52:
        return 0, 0, 0, 0
    if edge >= 49:
        color = BORDER
    else:
        color = gradient(x, y, (40, 49, 61), BASE, (13, 17, 25))
    radius = math.hypot(x-128, y-128)
    if radius < 71:
        color = INNER
    elif radius <= 91:
        color = gradient(x, y, (239, 251, 191), ACCENT, (165, 212, 93))
    # 2px rounded outline gives the deliberately small triangle crisp edges.
    if radius < 43:
        vertices = ((112, 98), (160, 128), (112, 158))
        if in_triangle(x,y) or any(distance_to_segment(x,y,a,b) <= 1
                for a,b in zip(vertices, vertices[1:]+vertices[:1])):
            color = PLAY
    return *color, 255


def png_chunk(kind, data):
    return struct.pack(">I",len(data)) + kind + data + struct.pack(
        ">I",binascii.crc32(kind+data)&0xffffffff)


def make_png(size):
    rows=[]
    step=256/size
    offsets=(0.25,0.75)
    for y in range(size):
        row=bytearray(b"\x00")
        for x in range(size):
            total_r=total_g=total_b=total_a=0
            for oy in offsets:
                for ox in offsets:
                    r,g,b,a=sample((x+ox)*step,(y+oy)*step)
                    total_r+=r*a
                    total_g+=g*a
                    total_b+=b*a
                    total_a+=a
            a=round(total_a/4)
            if total_a:
                r=round(total_r/total_a)
                g=round(total_g/total_a)
                b=round(total_b/total_a)
            else:
                r=g=b=0
            row.extend((r,g,b,a))
        rows.append(bytes(row))
    raw=b"".join(rows)
    png=(b"\x89PNG\r\n\x1a\n"+
         png_chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,6,0,0,0))+
         png_chunk(b"IDAT",zlib.compress(raw,9))+
         png_chunk(b"IEND",b""))
    return png


def build_icon(target: Path):
    sizes=(16,24,32,48,64,128,256)
    images=[make_png(size) for size in sizes]
    header=struct.pack("<HHH",0,1,len(images))
    offset=6+16*len(images)
    entries=[]
    for size,data in zip(sizes,images):
        entries.append(struct.pack("<BBBBHHII",
            0 if size==256 else size,0 if size==256 else size,
            0,0,1,32,len(data),offset))
        offset+=len(data)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(header+b"".join(entries)+b"".join(images))
    return target


if __name__=="__main__":
    path=build_icon(Path("assets/focus-player.ico"))
    print(f"Generated {path}: {path.stat().st_size} bytes, sizes 16–256")
