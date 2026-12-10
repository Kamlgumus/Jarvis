// ui/ klasorunu Capacitor'in www/ klasorune kopyalar (tek kaynak: ui/)
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const src = path.join(root, "ui");
const dst = path.join(root, "www");

if (!fs.existsSync(src)) {
  console.error("ui/ klasoru bulunamadi");
  process.exit(1);
}
fs.rmSync(dst, { recursive: true, force: true });
fs.mkdirSync(dst, { recursive: true });

const list = ["index.html", "styles.css", "app.js", "brain.js"];
for (const f of list) {
  const p = path.join(src, f);
  if (fs.existsSync(p)) fs.copyFileSync(p, path.join(dst, f));
}
const assets = path.join(src, "assets");
if (fs.existsSync(assets)) {
  fs.cpSync(assets, path.join(dst, "assets"), { recursive: true });
}
console.log("Arayuz www/ klasorune kopyalandi: " + list.join(", "));
