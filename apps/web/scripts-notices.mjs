// Writes public/third-party-notices.txt from the installed production dependencies.
//   node scripts-notices.mjs      (re-run after changing dependencies, and commit the result)
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const dirs = execFileSync("npm", ["ls", "--omit=dev", "--all", "--parseable"], { encoding: "utf8" }).split("\n").slice(1).filter(Boolean);
const seen = new Map();
for (const dir of dirs) {
  if (!existsSync(join(dir, "package.json"))) continue;
  const p = JSON.parse(readFileSync(join(dir, "package.json"), "utf8"));
  const key = `${p.name}@${p.version}`;
  if (seen.has(key) || p.name.startsWith("@img/") || p.name.startsWith("@fontsource")) continue;   // not sent to users / listed separately
  const files = readdirSync(dir).filter((f) => /^(licen[cs]e|notice|copying)/i.test(f)).sort();
  const text = files.map((f) => readFileSync(join(dir, f), "utf8").trim()).join("\n\n");
  const author = typeof p.author === "string" ? p.author : p.author?.name;
  seen.set(key, `${key} (${p.license ?? "see below"})${author ? `\nAuthor: ${author}` : ""}\n\n${text || "The package ships no licence file."}`);
}
// Full Apache-2.0 text, which also covers the Apache-licensed models listed on /licences.
const apache = readFileSync("node_modules/@huggingface/transformers/LICENSE", "utf8").trim();
const mit = `MIT License, DeBERTa (https://github.com/microsoft/DeBERTa)
Copyright (c) Microsoft Corporation.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.`;
const rule = `\n\n${"-".repeat(78)}\n\n`;
writeFileSync("public/third-party-notices.txt", ["Third-party software and model notices", ...seen.values(), mit, `Apache License 2.0 (full text)\n\n${apache}`].join(rule) + "\n");
console.log(`${seen.size} packages`);
