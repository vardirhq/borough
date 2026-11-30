"""Borough's surface textures, drawn in code: grass, asphalt, paving, brick,
plaster, roof tiles and concrete.

Each is greyscale detail around white, so the GLB multiplies it by the
material's own colour: the palette in buildings.py stays the one place
colours live, and one brick texture serves every brick wall.

They are deliberately soft and low-contrast. The engine does not mipmap
model textures yet, so fine, contrasty detail would shimmer as the camera
pulls back.

PNGs are written by a few lines here with *stored* (uncompressed) deflate
blocks, so the bytes are the same on every machine and every Python: the
committed models are compared byte for byte, and a compressor's version
must not change them.
"""
import math
import random
import struct
import zlib

SIZE = 64


def png(pixels, size=SIZE):
    """An RGB PNG from rows of (r, g, b) bytes, byte-identical everywhere."""
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for r, g, b in row:
            raw += bytes((r, g, b))
    # zlib stream of stored blocks: header, blocks of at most 65535 bytes, adler.
    stream = bytearray(b"\x78\x01")
    for start in range(0, len(raw), 65535):
        block = raw[start:start + 65535]
        last = 1 if start + 65535 >= len(raw) else 0
        stream += struct.pack("<BHH", last, len(block), 0xFFFF ^ len(block))
        stream += block
    stream += struct.pack(">I", zlib.adler32(bytes(raw)))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", bytes(stream)) + chunk(b"IEND", b"")


def value_noise(rng, cells):
    """A tiling field of smooth noise, `cells` blobs across."""
    grid = [[rng.random() for _ in range(cells)] for _ in range(cells)]

    def at(u, v):
        x, y = u * cells, v * cells
        x0, y0 = int(x) % cells, int(y) % cells
        x1, y1 = (x0 + 1) % cells, (y0 + 1) % cells
        fx, fy = x - int(x), y - int(y)
        sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        top = grid[y0][x0] * (1 - sx) + grid[y0][x1] * sx
        bottom = grid[y1][x0] * (1 - sx) + grid[y1][x1] * sx
        return top * (1 - sy) + bottom * sy
    return at


def image(shade, seed, size=SIZE):
    """Pixels from a function of (u, v) giving brightness in 0..1."""
    rng = random.Random(seed)
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            value = max(0.0, min(1.0, shade(x / size, y / size, rng)))
            g = int(round(value * 255))
            row.append((g, g, g))
        rows.append(row)
    return png(rows, size)


def grass():
    blobs = value_noise(random.Random("grass-blobs"), 4)
    fine = value_noise(random.Random("grass-fine"), 16)
    return image(lambda u, v, r: 0.92 + 0.05 * blobs(u, v) + 0.03 * fine(u, v), "grass")


def asphalt():
    fine = value_noise(random.Random("asphalt"), 16)
    return image(lambda u, v, r: 0.88 + 0.08 * fine(u, v) + 0.03 * r.random(), "asphalt")


def paving():
    def shade(u, v, r):
        edge = min(u % 0.25, v % 0.25)
        joint = 0.84 if edge < 0.02 else 1.0
        return joint * (0.95 + 0.04 * r.random())
    return image(shade, "paving")


def brick():
    jitter = random.Random("brick-shades")
    shades = [0.82 + 0.14 * jitter.random() for _ in range(64)]

    def shade(u, v, r):
        row = int(v * 8)
        offset = 0.125 if row % 2 else 0.0
        column = int((u + offset) * 4) % 4
        mortar = (v * 8) % 1 < 0.14 or ((u + offset) * 4) % 1 < 0.06
        if mortar:
            return 1.0
        return shades[(row * 4 + column) % 64] + 0.03 * r.random()
    return image(shade, "brick")


def plaster():
    blobs = value_noise(random.Random("plaster"), 6)
    return image(lambda u, v, r: 0.93 + 0.06 * blobs(u, v) + 0.015 * r.random(), "plaster")


def roof():
    def shade(u, v, r):
        row = (v * 8) % 1
        # Each course is lit at its lower edge and shadowed under the next.
        return 0.8 + 0.18 * row + 0.03 * r.random()
    return image(shade, "roof")


def timber():
    # Broad, soft clapboard courses stay legible when a cottage is small.
    def shade(u, v, r):
        seam = (v * 5) % 1
        return 0.88 + min(1, seam * 3) * 0.095 + r.random() * 0.02
    return image(shade, "timber")


def concrete():
    blobs = value_noise(random.Random("concrete"), 5)

    def shade(u, v, r):
        seam = 0.86 if (u % 0.5) < 0.015 or (v % 0.5) < 0.015 else 1.0
        return seam * (0.88 + 0.1 * blobs(u, v) + 0.02 * r.random())
    return image(shade, "concrete")


def planar(repeats):
    """UVs from the face's dominant axis: tops from x and z, walls from the
    wall's own across and up. `repeats` is texture tiles per world unit."""
    def project(position, normal):
        x, y, z = position
        ax, ay, az = (abs(n) for n in normal)
        if ay >= ax and ay >= az:
            return (x * repeats, z * repeats)
        if ax >= az:
            return (z * repeats, -y * repeats)
        return (x * repeats, -y * repeats)
    return project


def library():
    """Each material that carries a texture: its picture and how it tiles."""
    pictures = {
        "grass": grass(), "asphalt": asphalt(), "paving": paving(), "brick": brick(),
        "plaster": plaster(), "roof": roof(), "concrete": concrete(), "timber": timber(),
    }
    uses = {
        "grass": ("grass", 0.5), "park-grass": ("grass", 1.5), "lot-homes": ("grass", 1.5),
        "asphalt": ("asphalt", 2.0), "kerb": ("paving", 2.0), "path": ("paving", 4.0),
        "wall-brick": ("brick", 4.0),
        **dict.fromkeys(("timber-red", "timber-ochre", "timber-sage"), ("timber", 1.3)),
        "wall-cream": ("plaster", 2.0), "wall-sand": ("plaster", 2.0), "wall-rose": ("plaster", 2.0),
        "wall-white": ("plaster", 2.0), "wall-stone": ("plaster", 2.0), "plant-wall": ("plaster", 2.0),
        "roof-terracotta": ("roof", 5.0), "roof-slate": ("roof", 5.0), "roof-plum": ("roof", 5.0),
        "concrete": ("concrete", 2.0), "concrete-dark": ("concrete", 2.0), "roof-flat": ("concrete", 2.0),
        "lot-shops": ("paving", 3.0), "lot-works": ("concrete", 2.0),
    }
    return {material: ({"baseColorTexture": pictures[picture]}, planar(repeats))
            for material, (picture, repeats) in uses.items()}
