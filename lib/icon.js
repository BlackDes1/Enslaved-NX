// enslaved-nx (2026-12-25): the NRO's icon from the player's own game. The release's NRO carries a drawing of ours and no
// picture of the game; game.json "icon" { file, width, height, crop: [x, y, size] } names a file of the game that holds a
// JPEG of that size (Enslaved: nxeart, the disc's dashboard art), and its square, at 256 x 256, takes the icon's place.
// Without the file, the picture or a canvas (the Node tests) the NRO stays as it is.

// nro: the NRO's bytes, jpeg: a 256 x 256 baseline JPEG. Returns the NRO with it as its icon (the asset section, which
// follows the program: "ASET", version, then offset and size of the icon, the NACP and the RomFS).
export function withIcon(nro, jpeg) {
  const at = new DataView(nro.buffer, nro.byteOffset).getUint32(0x18, true);
  const aset = nro.subarray(at);
  if (String.fromCharCode(...aset.subarray(0, 4)) !== 'ASET') return nro;
  const old = new DataView(aset.buffer, aset.byteOffset);
  const part = (i) => {
    const offset = Number(old.getBigUint64(8 + i * 16, true)), size = Number(old.getBigUint64(16 + i * 16, true));
    return aset.subarray(offset, offset + size);
  };
  const parts = [jpeg, part(1), part(2)];
  const out = new Uint8Array(at + 56 + parts.reduce((n, p) => n + p.length, 0));
  out.set(nro.subarray(0, at + 8));
  const view = new DataView(out.buffer, at);
  let offset = 56;
  parts.forEach((p, i) => {
    view.setBigUint64(8 + i * 16, BigInt(p.length ? offset : 0), true);
    view.setBigUint64(16 + i * 16, BigInt(p.length), true);
    out.set(p, at + offset);
    offset += p.length;
  });
  return out;
}

export async function gameIcon(files, spec) {
  if (!spec || typeof OffscreenCanvas === 'undefined') return null;
  const file = files.find((f) => f.path.replace(/\\/g, '/').toLowerCase() === spec.file.toLowerCase());
  if (!file) return null;
  const bytes = await file.read(0, file.size);
  for (let i = 0; i + 3 < bytes.length; i++) {
    if (bytes[i] !== 0xff || bytes[i + 1] !== 0xd8 || bytes[i + 2] !== 0xff) continue;
    let picture;
    try { picture = await createImageBitmap(new Blob([bytes.subarray(i)], { type: 'image/jpeg' })); } catch { continue; }
    if (picture.width !== spec.width || picture.height !== spec.height) continue;
    const canvas = new OffscreenCanvas(256, 256);
    const context = canvas.getContext('2d');
    context.imageSmoothingQuality = 'high';
    const [x, y, size] = spec.crop;
    context.drawImage(picture, x, y, size, size, 0, 0, 256, 256);
    return new Uint8Array(await (await canvas.convertToBlob({ type: 'image/jpeg', quality: 0.92 })).arrayBuffer());
  }
  return null;
}
