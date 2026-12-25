#!/usr/bin/env python3
"""enslaved-nx (2026-12-24): the calls of three functions of the game's second module (NTJobCode.xex) try the host code of
app/src/cpu/enslaved_morph_native.cpp first. The module is linked on its own with its symbols kept inside, so a REX_HOOK_RAW
in the app never replaces a function of it. Run again it changes nothing.

  python tools/ntjob_natives.py [--gen app/generated]"""
import argparse
import glob
import os
import re

FUNCS = ('88010920', '88011030', '880114B8')
CALL = re.compile(r'(?<!\w)(?:__imp__)?sub_(%s)\(ctx, base\);' % '|'.join(FUNCS))
MARK = '// enslaved-nx: tools/ntjob_natives.py\n'
# On Windows the module is a DLL without the app's symbols (and the natives are NEON only): the game's own there.
DECL = (MARK + '#if defined(__aarch64__)\n' +
        ''.join('extern "C" bool enslaved_native_%s(PPCContext& __restrict, uint8_t*);\n' % f for f in FUNCS) + '#else\n' +
        ''.join('#define enslaved_native_%s(ctx, base) false\n' % f for f in FUNCS) + '#endif\n')

ap = argparse.ArgumentParser()
ap.add_argument('--gen', default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app', 'generated'))
calls = 0
for path in glob.glob(os.path.join(ap.parse_args().gen, 'ntjobcode', '*_recomp.*.cpp')):
    text = open(path, encoding='utf-8', newline='').read()
    if MARK in text:
        continue
    text, n = CALL.subn(lambda m: 'if (!enslaved_native_%s(ctx, base)) %s' % (m[1], m[0]), text)
    if not n:
        continue
    first = re.search(r'^(?:REX_HOT_DECL|DEFINE_REX_FUNC)\(', text, re.M).start()
    open(path, 'w', encoding='utf-8', newline='').write(text[:first] + DECL + text[first:])
    calls += n
print(f'ntjob_natives: {calls} calls')
