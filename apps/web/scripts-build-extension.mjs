// Builds apps/extension into apps/extension/dist and zips it for the Chrome Web Store.   npm run extension
import { build } from "esbuild";
import { cpSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { zip } from "./lib/zip.ts";

const src = "../extension", dist = `${src}/dist`;
rmSync(dist, { recursive: true, force: true }); mkdirSync(`${dist}/icons`, { recursive: true });
await build({
  entryPoints: [`${src}/src/background.ts`, `${src}/src/popup.ts`], outdir: dist, bundle: true, format: "iife", target: "chrome116", minify: false,
  define: { "process.env.NEXT_PUBLIC_API_URL": JSON.stringify(process.env.EXTENSION_API_URL || "https://redactd-api.fly.dev"), "process.env.NEXT_PUBLIC_API_KEY": '""' },
});
for (const f of ["manifest.json", "popup.html", "popup.css", "icons"]) cpSync(`${src}/${f}`, `${dist}/${f}`, { recursive: true });
const files = readdirSync(dist, { recursive: true, withFileTypes: true }).filter((e) => e.isFile())
  .map((e) => join(e.parentPath, e.name)).sort().map((path) => ({ name: path.slice(join(dist).length + 1), text: readFileSync(path) }));
writeFileSync(`${src}/redactd-extension.zip`, zip(files));
console.log(`built ${files.length} files into ${dist}`);
