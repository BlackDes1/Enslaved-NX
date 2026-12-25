#!/usr/bin/env bash
# Builds wasm/renut_hlsl.mjs + .wasm: kameo-nx's Renut shader translator (app/thirdparty/reblue-XenosRecomp, RENUT_RECOMP)
# (enslaved-nx: with RENUT_VERTEX_INPUTS_MORPH, Unreal's morph targets, as the port's CMakeLists.txt)
# with wasm/src/translator/renut_hlsl_frontend.cpp (translation only; DXC is its own module). As bejeweled3-nx-installer's
# wasm/src/deko3d/build_wasm_deko3d.sh, with banjo-nx's sources.
#   BANJO_NX   the kameo-nx checkout                  (default: ../banjo-nx next to the installer)
#   EMSDK      an emsdk folder with Emscripten 6.0.11 (default: D:/sonic adventure 2/_tools/emsdk)
#   OUT        output folder                          (default: the installer's wasm/)
set -eu
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
INSTALLER=$(cd "$HERE/../../.." && pwd)
BANJO_NX=${BANJO_NX:-$INSTALLER/../kameo-nx}
BANJO_NX=$(cd "$BANJO_NX" && pwd)
OUT=${OUT:-$INSTALLER/wasm}
mkdir -p "$OUT"
if ! command -v em++ >/dev/null 2>&1; then
  EMSDK=${EMSDK:-"D:/sonic adventure 2/_tools/emsdk"}
  command -v cygpath >/dev/null 2>&1 && EMSDK=$(cygpath -u "$EMSDK")
  [ -f "$EMSDK/.emscripten" ] || { echo "em++ not found and no emsdk at $EMSDK: set EMSDK" >&2; exit 1; }
  export EM_CONFIG="$EMSDK/.emscripten"
  for d in "$EMSDK"/python/*/ "$EMSDK"/node/*/; do PATH="$d:$PATH"; done
  PATH="$EMSDK/upstream/emscripten:$PATH"
fi
echo "em++: $(em++ --version | head -1)"
XENOS=$BANJO_NX/app/thirdparty/reblue-XenosRecomp/XenosRecomp
XXHASH_DIR=$BANJO_NX/sdk/thirdparty/xxHash
FMT_DIR=$BANJO_NX/sdk/thirdparty/fmt/include
# enslaved-nx (2026-12-25): built with Emscripten 3.1.6 (Ubuntu's package). Its callMain does not find the main of a newer
# clang, so the front end's main is renut_run here, and callMain is written into the module.
F=(-w -std=c++20 -O2 -I"$XENOS/.." -I"$XENOS" -I"$FMT_DIR" -I"$XXHASH_DIR" -include "$HERE/renut_hlsl_pch.h" -fms-extensions
   -DFMT_HEADER_ONLY -DXXH_INLINE_ALL -DRENUT_RECOMP -DRENUT_VERTEX_INPUTS_MORPH)
T=$(mktemp -d)
echo 'int renut_main(int, char**); extern "C" int renut_run(int c, char** v) { return renut_main(c, v); }' > "$T/run.cpp"
em++ "${F[@]}" -Dmain=renut_main -c "$HERE/renut_hlsl_frontend.cpp" -o "$T/a.o"
em++ "${F[@]}" -c "$XENOS/shader_recompiler.cpp" -o "$T/b.o"
em++ -O2 "$T/a.o" "$T/b.o" "$T/run.cpp" -o "$OUT/renut_hlsl.mjs" --no-entry -sEXPORT_NAME=createRenutHlslModule \
  -sEXPORT_ES6=1 -sMODULARIZE=1 -sALLOW_MEMORY_GROWTH=1 -sTOTAL_STACK=4MB -sEXPORTED_RUNTIME_METHODS=FS,allocateUTF8 \
  -sEXPORTED_FUNCTIONS=_renut_run,_malloc,_free -sENVIRONMENT=web,worker,node
python3 - "$OUT/renut_hlsl.mjs" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read(); a = 'return createRenutHlslModule.ready'; assert s.count(a) == 1
s = s.replace(a, 'Module["callMain"]=function(args){var all=["renut_hlsl"].concat(args||[]);var argv=stackAlloc((all.length+1)*4);all.forEach(function(x,i){HEAP32[(argv>>2)+i]=Module["allocateUTF8"](x)});HEAP32[(argv>>2)+all.length]=0;return Module["_renut_run"](all.length,argv)};\n' + a)
open(p, 'w').write(s)
PY
ls -la "$OUT/renut_hlsl.mjs" "$OUT/renut_hlsl.wasm"
