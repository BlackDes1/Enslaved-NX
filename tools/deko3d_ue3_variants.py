#!/usr/bin/env python3
"""enslaved-nx (2026-12-25): the shader variants an Unreal Engine 3 game asks for the first time it draws a shader.

tools/deko3d_variant_predict.py guesses whole pipelines from the drawn ones nearest to a shader. What the console still
compiled in a chapter nobody had recorded (Pigsy's Perfect 10: 230 variants, 31 of them with a draw waiting) was simple:
  - vertex shaders: their packed vertex layout (constants 1430 up), alone (the generic form a draw waits for) or with the
    outputs the pixel shader reads (905). Unreal's vertex factories fix the layout: shaders with the same attribute
    locations share it (26 location sets, 1 to 3 layouts each), so a shader never drawn takes its set's layouts;
  - pixel shaders: the output mask alone (901), with and without the early depth test (909).
Those are written here for every shader, in the form of the console's own log, so one tool still does the compiling:

  python tools/deko3d_ue3_variants.py --list pipeline_list.bin [--list ...] --out ue3_variants.log
  python tools/deko3d_variant_cache.py ... --runtime-log ue3_variants.log --runtime-log <the console's logs>

--check LOG...: how many of the variants those logs name are in the set. Lists and logs hold no game data but hashes.
"""
import argparse
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deko3d_variant_cache as cache  # noqa: E402

ZERO = '0' * 16
RV_RE = re.compile(r'const uint g_rv(\d+) = ')
LOG_RE = re.compile(r'run-time variant \(stage (\d+), \d+ bytes, base (\d+) bytes ([0-9a-f]{16})\): ([\d u;]*)')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--list', action='append', required=True)
    ap.add_argument('--glsl', default=os.path.join(cache.ROOT, 'out', 'deko3d_shaders', 'glsl_opt'))
    ap.add_argument('--masks', type=int, default=12, help='the output sets (905) a vertex shader gets, most common first')
    ap.add_argument('--waited-for', action='store_true',
                    help='only the ones a draw waits for (the vertex layouts alone): a small set for the installer page')
    ap.add_argument('--check', action='append', default=[])
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    text, ids = {}, {}
    for name in sorted(os.listdir(a.glsl)):
        if re.fullmatch(r'(vs|ps)_[0-9A-F]{16}\.glsl', name):
            text[name[:-5]] = t = open(os.path.join(a.glsl, name), encoding='utf-8', newline='').read()
            ids[name[:-5]] = {int(i) for i, _ in cache.DEFINE_RE.findall(t)}
    place = {n: tuple(sorted(int(x) for x in RV_RE.findall(t))) for n, t in text.items() if n[0] == 'v'}

    # the layouts of each set of attribute locations, the most common first
    by_place = collections.defaultdict(collections.Counter)
    for path in a.list:
        for vs, layouts in cache.read_raw_inputs(path, a.glsl).items():
            for layout in layouts:
                # (1470 up, the attributes themselves, are the pipeline's: no shader text has them)
                by_place[place['vs_' + vs]][tuple(sorted((k, v) for k, v in layout.items() if k < 1470))] += 1
    # what else a vertex shader's variants hold beside 905 and the layout, and the pixel shaders' masks (901)
    rest, masks901 = collections.Counter(), collections.Counter()
    for path in a.list:
        for (vs, ps), spec in cache.read_list(path, False, primary_only=True):
            if 'vs_' + vs in ids:
                rest[tuple((k, spec[k]) for k in (929, 932, 1403) if k in spec and k in ids['vs_' + vs])] += 1
            if ps != ZERO and 901 in spec:
                masks901[spec[901]] += 1
    rest = [r for r, n in rest.most_common(4)]
    masks901 = [m for m, n in masks901.most_common(2)]
    inputs = collections.Counter(cache.location_mask(t, cache.LOC_IN_RE) for n, t in text.items() if n[0] == 'p')

    wanted, unknown = {}, 0  # shader: {tuple of (id, value)}
    for name, has in ids.items():
        sets = wanted[name] = set()
        if name[0] == 'p':
            if 901 in has and not a.waited_for:
                for m in masks901:
                    sets.add(((901, m),))
                    if 909 in has:
                        sets.add(((901, m), (909, 1)))
            continue
        layouts = list(by_place.get(place[name], {(): 1}))
        unknown += bool(place[name]) and place[name] not in by_place
        outs = cache.location_mask(text[name], cache.LOC_OUT_RE)
        read = collections.Counter({0: 1})
        for mask, n in inputs.items():
            read[mask & outs] += n
        for layout in layouts:
            sets.add(layout)
            if a.waited_for:
                continue
            for mask, _ in read.most_common(a.masks):
                for r in rest:
                    spec = dict(r) | dict(layout)
                    if 905 in has and mask != outs:
                        spec[905] = mask
                    sets.add(tuple(sorted((k, v) for k, v in spec.items() if k in has)))
        sets.discard(())
    print(f'deko3d_ue3_variants: {len(ids)} shaders; {len(by_place)} location sets with layouts, {unknown} vertex '
          f'shaders with a set not in the lists; vertex {sum(len(s) for n, s in wanted.items() if n[0] == "v")}, pixel '
          f'{sum(len(s) for n, s in wanted.items() if n[0] == "p")} variants; extra vertex constants {rest}, 901 {masks901}')

    base = {n: cache.fnv1a64(t.encode('utf-8')) for n, t in text.items()}
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        for name, sets in wanted.items():
            size = len(text[name].encode('utf-8'))
            for s in sorted(sets):
                f.write(f'uam: predicted run-time variant (stage {0 if name[0] == "v" else 4}, 0 bytes, base {size} bytes '
                        f'{base[name]:016x}): ' + ''.join(f'{k} {v}u;' for k, v in s) + '\n')
    of = {v: n for n, v in base.items()}
    for path in a.check:
        have, lack = 0, collections.Counter()
        for m in LOG_RE.finditer(open(path, encoding='utf-8', errors='replace').read()):
            s = tuple((int(x.split()[0]), int(x.split()[1][:-1])) for x in m[4].split(';') if x.strip())
            name = of.get(int(m[3], 16))
            if name and s in wanted[name]:
                have += 1
            else:
                lack[(m[1], ' '.join(str(k) for k, _ in s if k < 1430) if name else 'another shader package')] += 1
        print(f'{path}: {have} of {have + sum(lack.values())} in the set; not: {lack.most_common(12)}')


if __name__ == '__main__':
    main()
