// PRIVENCY.md dosyasini GitHub Pages icin HTML'e cevirir.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const md = fs.readFileSync(path.join(root, "PRIVACY.md"), "utf8");

const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

const body = md
  .split("\n")
  .map((line) => {
    if (line.startsWith("### ")) return "<h3>" + esc(line.slice(4)) + "</h3>";
    if (line.startsWith("## ")) return "<h2>" + esc(line.slice(3)) + "</h2>";
    if (line.startsWith("# ")) return "<h1>" + esc(line.slice(2)) + "</h1>";
    if (line.trim() === "") return "";
    if (line.startsWith("- ")) return "<li>" + esc(line.slice(2)) + "</li>";
    return "<p>" + esc(line) + "</p>";
  })
  .join("\n")
  .replace(/<li>/g, "<ul><li>")
  .replace(/<\/li>/g, "</li></ul>");

const head = [
  "<!doctype html>",
  '<html lang="tr"><head><meta charset="utf-8"/>',
  '<meta name="viewport" content="width=device-width,initial-scale=1"/>',
  "<title>JARVIS - Gizlilik Politikasi</title>",
  "<style>",
  "body{background:#03080f;color:#dff6ff;font-family:system-ui,sans-serif;margin:0;padding:40px 20px;line-height:1.7}",
  ".wrap{max-width:780px;margin:0 auto;background:rgba(6,20,33,.72);border:1px solid rgba(53,230,255,.25);border-radius:16px;padding:28px 32px}",
  "h1{color:#35e6ff;letter-spacing:.06em;font-size:28px}",
  "h2{color:#35e6ff;font-size:20px;margin-top:26px}",
  "h3{color:#8ff4ff;font-size:16px;margin-top:18px}",
  "p,li{color:#bfe3f0;font-size:15px}",
  "ul{padding-left:20px}",
  "a{color:#8ff4ff}",
  "</style></head><body><div class=\"wrap\">"
].join("\n");

const page = head + "\n" + body + "\n</div></body></html>\n";

const out = path.join(root, "site");
fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(path.join(out, "index.html"), page);
fs.writeFileSync(path.join(out, "privacy.html"), page);
console.log("Gizlilik sayfasi uretildi: site/index.html");
