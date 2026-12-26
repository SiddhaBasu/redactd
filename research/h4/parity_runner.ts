// Reads JSONL {text, variant, rule_spans} from argv[2], writes JSONL {fmt, mask, regions} to argv[3]. Offsets are UTF-16.
import { readFileSync, writeFileSync } from "node:fs";
import { analyse } from "./structure.ts";

const out: string[] = [];
for (const line of readFileSync(process.argv[2], "utf8").split("\n")) {
  if (!line) continue;
  const d = JSON.parse(line);
  const st = analyse(d.text, d.variant, d.rule_spans);
  out.push(JSON.stringify(st));
}
writeFileSync(process.argv[3], out.join("\n") + "\n");
