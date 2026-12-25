#!/usr/bin/env python3
"""enslaved-nx (2026-12-25): adds the shaders of a small shader_cache.cpp (XenosRecomp run on a few new containers, a title
update's for example) to a big one, so that the 20,000 others are not translated again.

  python tools/shader_cache_merge.py BIG/shader_cache.cpp SMALL/shader_cache.cpp OUT/shader_cache.cpp
Reads and writes the .dxil.zst / .spirv.zst beside each (Python 3.14's compression.zstd). A shader both have stays BIG's.
"""
import os
import re
import sys
from compression import zstd

ENTRY = re.compile(r'^\t\{ 0x([0-9A-F]+), (\d+), (\d+), (\d+), (\d+), (.*), (\d+), (\d+), (\d+), (\d+), (0x[0-9A-F]+) \},$')


def read(path):
    text = open(path, encoding='utf-8').read()
    arrays = {}
    for name in ('g_shaderCacheEntries', 'g_shaderVertexInputs', 'g_shaderLiterals'):
        m = re.search(r'^\w+ %s\[\] = \{\n(.*?)^\};' % name, text, re.S | re.M)
        if not m:
            sys.exit(f'{path}: no {name}')
        arrays[name] = [l for l in m[1].splitlines() if l.strip()]
    blobs = {k: bytearray(zstd.decompress(open(f'{path}.{k}.zst', 'rb').read())) for k in ('dxil', 'spirv')}
    return text, arrays, blobs


def main():
    big, small, out = sys.argv[1:4]
    text, a, blobs = read(big)
    _, b, more = read(small)
    entries = {}
    for l in a['g_shaderCacheEntries']:
        entries[int(ENTRY.match(l)[1], 16)] = l
    vi, ip = len(a['g_shaderVertexInputs']), len(a['g_shaderLiterals'])
    added = 0
    for l in b['g_shaderCacheEntries']:
        m = ENTRY.match(l)
        h, dx, dn, so, sn, mid, v0, vn, i0, i_n, last = m.groups()
        if int(h, 16) in entries:
            continue
        nd, ns = len(blobs['dxil']), len(blobs['spirv'])
        blobs['dxil'] += more['dxil'][int(dx):int(dx) + int(dn)]
        blobs['spirv'] += more['spirv'][int(so):int(so) + int(sn)]
        entries[int(h, 16)] = (f'\t{{ 0x{h}, {nd}, {dn}, {ns}, {sn}, {mid}, {int(v0) + vi if int(vn) else 0}, {vn}, '
                               f'{int(i0) + ip if int(i_n) else 0}, {i_n}, {last} }},')
        added += 1
    lines = {'g_shaderCacheEntries': [entries[h] for h in sorted(entries)],
             'g_shaderVertexInputs': a['g_shaderVertexInputs'] + b['g_shaderVertexInputs'],
             'g_shaderLiterals': a['g_shaderLiterals'] + b['g_shaderLiterals']}
    for name, l in lines.items():
        text = re.sub(r'(^\w+ %s\[\] = \{\n).*?(^\};)' % name, lambda m: m[1] + '\n'.join(l) + '\n' + m[2], text, count=1,
                      flags=re.S | re.M)
    for k, var in (('dxil', 'Dxil'), ('spirv', 'Spirv')):
        packed = zstd.compress(bytes(blobs[k]), level=6)
        open(f'{out}.{k}.zst', 'wb').write(packed)
        low = var.lower()
        text = re.sub(rf'(g_{low}CacheCompressedSize = )\d+', rf'\g<1>{len(packed)}', text)
        text = re.sub(rf'(g_{low}CacheDecompressedSize = )\d+', rf'\g<1>{len(blobs[k])}', text)
        path = os.path.abspath(f'{out}.{k}.zst').replace('\\', '/')
        text = re.sub(rf'#embed "[^"]*\.{k}\.zst"', lambda _: f'#embed "{path}"', text)
    text = re.sub(r'(g_shaderCacheEntryCount = )\d+', rf'\g<1>{len(entries)}', text)
    open(out, 'w', encoding='utf-8', newline='\n').write(text)
    assert added and len(lines['g_shaderCacheEntries']) == len(entries)
    print(f'{added} added, {len(entries)} shaders')


main()
