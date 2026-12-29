// A minimal ZIP writer: stored (uncompressed) entries with UTF-8 names. PDFs are already compressed, so this is enough.
const TABLE = Uint32Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
export function crc32(data: Uint8Array): number {
  let c = 0xffffffff;
  for (let i = 0; i < data.length; i++) c = TABLE[(c ^ data[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

export function zip(files: { name: string; text: string | Uint8Array }[], date = new Date()): Uint8Array {
  const enc = new TextEncoder(), parts: Uint8Array[] = [], central: Uint8Array[] = [];
  const time = (date.getHours() << 11) | (date.getMinutes() << 5) | (date.getSeconds() >> 1);
  const day = ((date.getFullYear() - 1980) << 9) | ((date.getMonth() + 1) << 5) | date.getDate();
  const record = (size: number, fields: [number, number, 2 | 4][]) => {
    const b = new Uint8Array(size), v = new DataView(b.buffer);
    for (const [at, value, width] of fields) width === 2 ? v.setUint16(at, value, true) : v.setUint32(at, value, true);
    return b;
  };
  let offset = 0;
  for (const f of files) {
    const name = enc.encode(f.name), data = typeof f.text === "string" ? enc.encode(f.text) : f.text, crc = crc32(data);
    const local = record(30, [[0, 0x04034b50, 4], [4, 20, 2], [6, 0x800, 2], [10, time, 2], [12, day, 2], [14, crc, 4], [18, data.length, 4], [22, data.length, 4], [26, name.length, 2]]);
    central.push(record(46, [[0, 0x02014b50, 4], [4, 20, 2], [6, 20, 2], [8, 0x800, 2], [12, time, 2], [14, day, 2], [16, crc, 4], [20, data.length, 4], [24, data.length, 4], [28, name.length, 2], [42, offset, 4]]), name);
    parts.push(local, name, data);
    offset += local.length + name.length + data.length;
  }
  const size = central.reduce((a, b) => a + b.length, 0);
  const end = record(22, [[0, 0x06054b50, 4], [8, files.length, 2], [10, files.length, 2], [12, size, 4], [16, offset, 4]]);
  const all = [...parts, ...central, end], out = new Uint8Array(offset + size + end.length);
  let at = 0;
  for (const p of all) { out.set(p, at); at += p.length; }
  return out;
}
