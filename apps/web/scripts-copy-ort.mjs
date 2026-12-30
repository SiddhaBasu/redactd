// Copies ONNX Runtime and pdf.js data files into public/ so the app never loads code or fonts from a CDN.
import { cpSync, mkdirSync, readdirSync } from "node:fs";
const jobs = [
  ["node_modules/@huggingface/transformers/dist", "public/ort", (f) => f.startsWith("ort-wasm")],
  ["node_modules/gliner/node_modules/onnxruntime-web/dist", "public/ort-gliner", (f) => /^ort-wasm.*\.(wasm|mjs)$/.test(f)],
];
for (const [src, dst, keep] of jobs) {
  mkdirSync(dst, { recursive: true });
  for (const f of readdirSync(src).filter(keep)) cpSync(`${src}/${f}`, `${dst}/${f}`);
  console.log(dst, readdirSync(dst).length, "files");
}
for (const d of ["cmaps", "standard_fonts", "wasm"]) cpSync(`node_modules/pdfjs-dist/${d}`, `public/pdfjs/${d}`, { recursive: true });
// OCR for screenshots and scans (tesseract.js): worker, WebAssembly core and English data, all served from here.
mkdirSync("public/tesseract", { recursive: true });
cpSync("node_modules/tesseract.js/dist/worker.min.js", "public/tesseract/worker.min.js");
for (const f of readdirSync("node_modules/tesseract.js-core").filter((f) => /lstm/.test(f))) cpSync(`node_modules/tesseract.js-core/${f}`, `public/tesseract/${f}`);
cpSync("node_modules/@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz", "public/tesseract/eng.traineddata.gz");
