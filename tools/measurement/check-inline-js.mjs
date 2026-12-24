import { readFileSync } from "node:fs";
import vm from "node:vm";

const path = new URL("./index.html", import.meta.url);
const html = readFileSync(path, "utf8");
const blocks = [...html.matchAll(/<script>([\\s\\S]*?)<\\/script>/g)];

if (blocks.length !== 1) {
  throw new Error(`Expected exactly one inline script block; found ${blocks.length}`);
}

new vm.Script(blocks[0][1], { filename: "tools/measurement/index.html:inline-script" });
console.log("Measurement harness inline JavaScript syntax: PASS");
