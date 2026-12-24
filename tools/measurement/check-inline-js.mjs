import { readFileSync } from "node:fs";
import vm from "node:vm";

const path = new URL("./index.html", import.meta.url);
const html = readFileSync(path, "utf8");
const open = html.indexOf("<script>");
const close = html.indexOf("</script>", open + 8);

if (open < 0 || close < 0 || html.indexOf("<script>", open + 8) >= 0) {
  throw new Error("Expected exactly one inline script block");
}

new vm.Script(html.slice(open + 8, close), {
  filename: "tools/measurement/index.html:inline-script"
});
console.log("Measurement harness inline JavaScript syntax: PASS");
