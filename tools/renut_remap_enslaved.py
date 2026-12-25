"""Enslaved-NX (2026-12-23): moves Renut's Direct3D hooks, device offsets and guest data addresses from Beautiful
Katamari's (XDK 2.0.5632) to Enslaved's (XDK 2.0.9328, D3D9LTCG). Evidence: tools/renut_hook_map_enslaved.txt and
docs/Enslaved-NX-notes.md, "The device layout".

  python tools/renut_remap_enslaved.py [--dry-run]

Every line it changes gets the mark "enslaved-nx"; a marked line is skipped, so a second run changes nothing.
The hooks with dropped arguments are in app/src/renut_engine/gpu/d3d/hooks/draw.cpp and device.cpp, by hand.
"""
import os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GPU = os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu')
MARK = 'enslaved-nx'
RENDER, SAMPLER = 0x831A9B00, 0x831A9FC0  # {getter, setter, default} records; the first 10 render ones are placeholders

# Katamari's device offset -> this game's: (first, last, delta), each zone with offsets read from this game's functions.
ZONES = [
    (10880, 11087, 0),       # FenceTag 10908, CommandBufferTagMask 10912, Flags 10940-10943
    (11812, 11819, 180),     # VertexDeclaration 11992 (82A7F280, 829EF2C8)
    (11824, 13183, 184),     # blend 12024/12028, targets 12616, textures 12720, viewport 12824, tiling 12904-13364
    (13184, 13220, 192),     # the clear colour 13376, Z 13392, stencil 13396 (82A91350); InKickOff 13408
    (13428, 13428, 224),     # VerticesRingEnd 13652 (82A880A0, 82A88538, 829F0BE8)
    (13480, 21515, 232),     # CommandBuffer 13724, PresentInterval 13804, fences 15128-15148, SwapCount 16768, 21740
    (21516, 21600, 236),     # display mode 21752-21760, the -1 words 21768/21772, perf frequency 21796
    (21672, 21672, 1920),    # 23592 (82A928E0)
    (22244, 22248, 1920),    # 24164, 24168 (Swap)
    (22264, 22264, 1928),    # BehaviorFlags 24192 (82A7F0D8)
    (0x5700, 0x5700, 0x5F00 - 0x5700),  # the allocation, 24320 bytes (82A7F0D8)
]


def device_offset(v):
    for a, b, d in ZONES:
        if a <= v <= b:
            return v + d
    return None


def names():
    out = {}
    for line in open(os.path.join(ROOT, 'tools', 'renut_hook_map_enslaved.txt'), encoding='utf-8'):
        m = re.match(r'([0-9A-F]{8})\s+(\w+)', line)
        if m:
            assert m[2] not in out, m[2]
            out[m[2]] = m[1]
    return out


NUM = re.compile(r'(?<![\w.])(0x[0-9A-Fa-f]+|\d{5})(?![\w.])')


def offsets(line):
    """Rewrites the device offsets of a line katamari-nx rewrote (its comment names each one)."""
    code, _, comment = line.partition('//')
    data = re.sub(r'0x8[23][0-9A-F]{6}', lambda m: '0x%08X' % DATA.get(int(m[0], 0), int(m[0], 0)), code)
    if data != code:
        return data + '// %s; was: %s' % (MARK, comment.strip()) + '\n'
    kat = {int(x, 0) for x in re.findall(r'->\s*(0x[0-9A-Fa-f]+|\d{5})\b', comment)}
    if not kat or re.search(r'0x8[2-3][0-9A-F]{6}', code):
        return line
    def sub(m):
        v = int(m[1], 0)
        n = device_offset(v) if v in kat else None
        if n is None or n == v:
            return m[0]
        return '0x%X' % n if m[1].startswith('0x') else str(n)
    new = NUM.sub(sub, code)
    return line if new == code else new + '// %s; was: %s' % (MARK, comment.strip()) + '\n'


HOOK = re.compile(r'^(\s*)BANJO_RENUT_(?:UNHOOKED_)?HOOK(_RAW)?\((sub_[0-9A-F]{8})(.*)$')
# Raw hooks: the name is not on the line.
RAW = {'sub_824DB550': '82A7E2A8', 'sub_824DB5C8': '82A7E320', 'sub_824EFBC8': '82A91350', 'sub_824F0150': '82A916A8'}
# Katamari's data addresses -> this game's, each read in the function named.
DATA = {
    0x82AD8E48: 0x831A9B00, 0x82AD9308: 0x831A9FC0,  # the state tables
    0x820FA9D0: 0x821CD0C0,  # the format table (82A901B8, 82A85F80)
    0x820FAEB4: 0x821CD140,  # the full viewport (its bytes; the full scissor follows, 82A91350)
    0x820FC1F8: 0x821CD168,  # the device caps (82A7F4E8)
    0x82000750: 0x820007D4,  # VdGlobalDevice's import record (82A8AEF0)
    0x82AD93F8: 0x831C16B0,  # the qword CreateDevice copies to +10880 (82A7F0D8)
    0x8315E830: 0x831FDD98,  # the HiZ owner (82A7DB70)
    0x8315DFE0: 0x831D70DC,  # XPhysicalAlloc's no-large-pages flag (82E7D140)
}


def main():
    dry = '--dry-run' in sys.argv
    img = open(os.path.join(ROOT, 'out', 'renut_image.bin'), 'rb').read()
    word = lambda a: struct.unpack_from('>I', img, a - 0x82000000)[0]
    where, used = names(), set()
    states = {}
    for i in range(10, 101):
        states['SetRenderStateHook<%d>' % i], states['GetRenderStateHook<%d>' % i] = word(RENDER + i * 12 + 4), word(RENDER + i * 12)
    for i in range(20):
        states['SetSamplerStateHook<%d>' % i], states['GetSamplerStateHook<%d>' % i] = word(SAMPLER + i * 12 + 4), word(SAMPLER + i * 12)
    count = {'offset lines': 0, 'hooks': 0, 'state hooks': 0, 'left unhooked': 0}
    left = []
    for folder, _, files in os.walk(GPU):
        for f in files:
            if not f.endswith(('.cpp', '.h')):
                continue
            p = os.path.join(folder, f)
            text = open(p, encoding='utf-8', newline='').read()
            lines, out = text.splitlines(True), []
            for l in lines:
                if MARK in l:
                    out.append(l); continue
                m = HOOK.match(l)
                if m and 'hooks' in folder:
                    handler = re.match(r',\s*([\w<>]+)', m[4])
                    name = re.search(r'//\s*(\w+)', l)
                    name = name[1] if name else ''
                    unhooked = 'UNHOOKED' in l
                    if m[3] in RAW:
                        out.append(l.replace(m[3], 'sub_' + RAW[m[3]]).rstrip() + '  // %s\n' % MARK)
                        count['hooks'] += 1
                        continue
                    if handler and handler[1] in states:
                        l = l.replace(m[3], 'sub_%08X' % states[handler[1]]).rstrip() + '  // %s\n' % MARK
                        count['state hooks'] += 1
                    elif name in where:
                        l = l.replace('UNHOOKED_', '').replace(m[3], 'sub_' + where[name]).rstrip() + '  // %s\n' % MARK
                        used.add(name); count['hooks'] += 1
                    elif not unhooked:
                        l = l.replace('BANJO_RENUT_HOOK', 'BANJO_RENUT_UNHOOKED_HOOK', 1).rstrip() + '  // %s: not hooked\n' % MARK
                        left.append(name or m[3]); count['left unhooked'] += 1
                else:
                    n = offsets(l)
                    count['offset lines'] += n != l
                    l = n
                out.append(l)
            if ''.join(out) != text and not dry:
                open(p, 'w', encoding='utf-8', newline='').write(''.join(out))
    print(count); print('left unhooked:', ' '.join(left)); print('in the map, no hook line:', ' '.join(sorted(set(where) - used)))


if __name__ == '__main__':
    assert device_offset(0x3090) == 12616 and device_offset(0x4098) == 16768 and device_offset(22264) == 24192
    main()
