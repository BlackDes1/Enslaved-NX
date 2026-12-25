#!/usr/bin/env python3
"""enslaved-nx (2026-12-25): the Switch button pictures for the game's prompts, as DXT5 blocks in a C++ header.

  python tools/enslaved_button_pictures.py <Kenney's "Input Prompts" folder> <out .inc> [<preview.png>]

The pictures are Kenney's Input Prompts 1.5 (www.kenney.nl, CC0). The game's textures are not touched and nothing of them
is here: PATCHES says where in each one its buttons are, and only those cells are replaced at upload
(app/src/renut_engine/gpu/render/enslaved_button_pictures.h). Needs cairosvg, Pillow and numpy.
"""
import io
import os
import sys

import cairosvg
import numpy as np
from PIL import Image, ImageFilter

SS = 4  # drawn this much larger, then reduced

ABXY = [('button_a', 64, 136, 105, 178), ('button_b', 112, 136, 153, 178), ('button_x', 160, 136, 201, 178),
        ('button_y', 208, 136, 249, 178)]
PAGE = ABXY + [('button_l', 3, 185, 101, 224), ('button_r', 106, 185, 204, 224), ('button_zr', 254, 119, 289, 189),
               ('button_zl', 292, 119, 327, 189), ('dpad_left', 332, 119, 417, 191), ('dpad_right', 423, 119, 508, 191),
               ('stick_l', 252, 40, 313, 114), ('stick_r_press', 318, 34, 379, 114), ('stick_l_up', 383, 32, 444, 114),
               ('stick_l_down', 449, 30, 510, 113)]
SMALL = [('button_a', 2, 1, 28, 27), ('button_b', 31, 1, 57, 27), ('button_x', 2, 30, 28, 56), ('button_y', 31, 30, 57, 56)]
# name: (FNV-1a 64 of the level 0 blocks, width, height, the cells (blocks' multiples), what is drawn, whether with mips)
PATCHES = {
    'text page': (['cdea39f975a8175a'], 512, 256, [(60, 132, 252, 184)], ABXY, False),
    'buttons page': (['0faa06e8aab63070', '477189cf9e6aafe0'], 512, 256,
                     [(0, 132, 252, 228), (252, 116, 512, 192), (248, 28, 512, 116)], PAGE, False),
    'small': (['5931f770d16de5c1'], 128, 128, [(0, 0, 60, 60)], SMALL, False),
    'A 64': (['be5762d8185e236c'], 64, 64, [(0, 0, 64, 64)], [('button_a', 3, 2, 61, 60)], False),
    'B 64': (['0c130002c9717132'], 64, 64, [(0, 0, 64, 64)], [('button_b', 3, 2, 61, 60)], False),
    'A 32': (['4d924ac1974a5a25'], 32, 32, [(0, 0, 32, 32)], [('button_a', 2, 1, 30, 29)], True),
    'B 32': (['6863f6d91d7897da'], 32, 32, [(0, 0, 32, 32)], [('button_b', 2, 1, 30, 29)], True),
}


def icon(folder, name, w, h):
    """The picture in a w x h box: white, its holes and a thin edge dark, so that it reads on any background."""
    svg = os.path.join(folder, 'Nintendo Switch', 'Vector', f'switch_{name}.svg')
    im = Image.open(io.BytesIO(cairosvg.svg2png(url=svg, output_width=1024, output_height=1024))).convert('RGBA')
    im = im.crop(im.getchannel('A').getbbox())
    k = min((w - 2) * SS / im.width, (h - 2) * SS / im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new('RGBA', (w * SS, h * SS))
    at = ((out.width - im.width) // 2, (out.height - im.height) // 2)
    out.paste(im, at)
    alpha = np.array(out)[:, :, 3]
    # the holes: what a flood from the border does not reach
    solid = Image.fromarray(np.where(alpha > 127, 255, 0).astype('u1')).copy()
    from PIL import ImageDraw
    grown = Image.new('L', (solid.width + 2, solid.height + 2))
    grown.paste(solid, (1, 1))
    ImageDraw.floodfill(grown, (0, 0), 128)
    filled = np.array(grown.crop((1, 1, solid.width + 1, solid.height + 1))) != 128
    edge = Image.fromarray((filled * 255).astype('u1')).filter(ImageFilter.MaxFilter(2 * SS - 1))
    under = Image.new('RGBA', out.size, (24, 26, 30, 0))
    under.putalpha(edge)
    return Image.alpha_composite(under, out)


def draw(folder, width, height, items):
    big = Image.new('RGBA', (width * SS, height * SS))
    for name, x0, y0, x1, y1 in items:
        big.alpha_composite(icon(folder, name, x1 - x0, y1 - y0), (x0 * SS, y0 * SS))
    a = np.array(big).astype(float)
    p = a[:, :, :3] * a[:, :, 3:] / 255  # reduced with its alpha, or dark edges bleed in
    full = np.dstack([p, a[:, :, 3]]).reshape(height, SS, width, SS, 4).mean((1, 3))
    al = full[:, :, 3:]
    rgb = np.where(al > 0, full[:, :, :3] * 255 / np.maximum(al, 1e-6), 24)
    return np.dstack([rgb, al]).round().clip(0, 255).astype('u1')


def half(a):
    h, w = max(1, a.shape[0] // 2), max(1, a.shape[1] // 2)
    f = a.astype(float)
    p = np.dstack([f[:, :, :3] * f[:, :, 3:] / 255, f[:, :, 3]])[:h * 2, :w * 2].reshape(h, a.shape[0] // h, w, a.shape[1] // w, 4).mean((1, 3))
    return np.dstack([np.where(p[:, :, 3:] > 0, p[:, :, :3] * 255 / np.maximum(p[:, :, 3:], 1e-6), 24), p[:, :, 3]]).round().clip(0, 255).astype('u1')


def block(b):
    """One 4x4 RGBA block as DXT5 (little endian)."""
    al = b[:, :, 3].reshape(16).astype(int)
    a0, a1 = al.max(), al.min()
    if a0 == a1:
        bits = 0
    else:
        table = [a0, a1] + [((7 - i) * a0 + i * a1) / 7 for i in range(1, 7)]
        bits = 0
        for i, v in enumerate(al):
            bits |= min(range(8), key=lambda j: abs(table[j] - v)) << (3 * i)
    seen = b.reshape(16, 4).astype(float)
    vis = seen[seen[:, 3] > 8] if (seen[:, 3] > 8).any() else seen
    c = vis[:, :3]
    axis = c.max(0) - c.min(0)
    t = c @ axis
    hi, lo = c[t.argmax()], c[t.argmin()]
    to565 = lambda v: (int(round(v[0] * 31 / 255)) << 11) | (int(round(v[1] * 63 / 255)) << 5) | int(round(v[2] * 31 / 255))
    c0, c1 = to565(hi), to565(lo)
    if c0 < c1:
        c0, c1, hi, lo = c1, c0, lo, hi
    idx = 0
    if c0 != c1:
        ramp = [hi, lo, (2 * hi + lo) / 3, (hi + 2 * lo) / 3]
        for i in range(16):
            idx |= min(range(4), key=lambda j: ((ramp[j] - seen[i, :3]) ** 2).sum()) << (2 * i)
    return bytes([a0, a1]) + bits.to_bytes(6, 'little') + c0.to_bytes(2, 'little') + c1.to_bytes(2, 'little') + idx.to_bytes(4, 'little')


def main():
    folder, out = sys.argv[1:3]
    data, cells, textures, sheets = bytearray(), [], [], []
    for name, (hashes, w, h, areas, items, mips) in PATCHES.items():
        level, a, first = 0, draw(folder, w, h, items), len(cells)
        sheets.append(Image.fromarray(a, 'RGBA'))
        while True:
            for x0, y0, x1, y1 in areas if not level else [(0, 0, max(4, w >> level), max(4, h >> level))]:
                cells.append((level, x0 // 4, y0 // 4, (x1 - x0) // 4, (y1 - y0) // 4, len(data)))
                for y in range(y0, y1, 4):
                    for x in range(x0, x1, 4):
                        b = a[y:y + 4, x:x + 4]
                        data += block(np.pad(b, ((0, 4 - b.shape[0]), (0, 4 - b.shape[1]), (0, 0)), 'edge'))
            level += 1
            if not mips or (w >> level) == 0:
                break
            a = half(a)
        for hh in hashes:
            textures.append((hh, w, h, first, len(cells) - first, name))
    with open(out, 'w', newline='\n') as f:
        f.write('// Made by tools/enslaved_button_pictures.py from Kenney\'s Input Prompts 1.5 (www.kenney.nl, CC0). Do not edit.\n')
        f.write('constexpr Cell kCells[] = {  // level, x, y, width, height (blocks), the first byte in kBlocks\n')
        f.write(''.join('    {%d, %d, %d, %d, %d, %d},\n' % c for c in cells) + '};\n')
        f.write('constexpr Picture kPictures[] = {  // FNV-1a 64 of level 0, width, height, first cell, cells\n')
        f.write(''.join('    {0x%sull, %d, %d, %d, %d},  // %s\n' % t for t in textures) + '};\n')
        f.write('constexpr uint8_t kBlocks[] = {\n')
        for i in range(0, len(data), 32):
            f.write(''.join('%d,' % b for b in data[i:i + 32]) + '\n')
        f.write('};\n')
    print(len(textures), 'textures,', len(cells), 'cells,', len(data), 'bytes')
    if len(sys.argv) > 3:
        W = Image.new('RGB', (1040, sum(s.height * 2 + 8 for s in sheets)), (60, 60, 90))
        y = 0
        for s in sheets:
            s = s.resize((s.width * 2, s.height * 2), Image.NEAREST)
            W.paste(s, (0, y), s)
            y += s.height + 8
        W.save(sys.argv[3])


if __name__ == '__main__':
    main()
