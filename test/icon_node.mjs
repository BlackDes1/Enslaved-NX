// node test/icon_node.mjs <NRO>: lib/icon.js puts a picture into the release's NRO and leaves the rest as it is
import assert from 'node:assert';
import { readFileSync, writeFileSync } from 'node:fs';
import { withIcon } from '../lib/icon.js';
const nro = new Uint8Array(readFileSync(process.argv[2]));
const at = new DataView(nro.buffer).getUint32(0x18, true);
const section = (b, i) => {
  const v = new DataView(b.buffer, at), o = Number(v.getBigUint64(8 + i * 16, true));
  return Buffer.from(b.subarray(at + o, at + o + Number(v.getBigUint64(16 + i * 16, true))));
};
const picture = process.argv[3] ? new Uint8Array(readFileSync(process.argv[3])) : new Uint8Array(12345).fill(7);
const out = withIcon(nro, picture);
assert(section(out, 0).equals(Buffer.from(picture)));
assert(section(out, 1).equals(section(nro, 1)) && section(out, 1).length === 0x4000);
assert(Buffer.from(out.subarray(0, at)).equals(Buffer.from(nro.subarray(0, at))));
if (process.argv[4]) writeFileSync(process.argv[4], out);
console.log('icon ok');
