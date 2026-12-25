// enslaved-nx (2026-12-25): the zstd dictionaries made on the page. A trained one in release/ is made of pieces of the
// game's own shaders; a release with build.own_dicts ships none, and the page takes the pieces from the shaders it has just
// made from the player's copy. zstd takes any bytes as a dictionary (raw content), the NRO too. 128 pieces of 4 KB, spread
// over the shaders and over each one's length: Enslaved's 685 MB of GLSL become 62 MB (65 MB with the trained 128 KB).
// The pieces depend on the shaders and their order alone, so the shader files stay the same from one run to the next.
export function sampleDictionary(shaders, pieces = 128, size = 4096) {
  const parts = [];
  for (let i = 0; i < Math.min(pieces, shaders.length); i++) {
    const s = shaders[Math.floor(i * shaders.length / Math.min(pieces, shaders.length))];
    const at = Math.floor(Math.max(0, s.length - size) * (i % 8) / 7);
    parts.push(s.subarray(at, at + size));
  }
  const dict = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) { dict.set(p, at); at += p.length; }
  return dict;
}
