// Capacitor'in urettigi Android projesini JARVIS icin hazirlar:
// izinler, cleartext HTTP (Wi-Fi baglantisi), surum kodu/adi, imza yapilandirmasi ve ikonlar.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const androidDir = path.join(root, "android");
if (!fs.existsSync(androidDir)) {
  console.error("android/ klasoru yok. Once 'npx cap add android' calistir.");
  process.exit(1);
}

/* ---------------- Manifest ---------------- */
const manifestPath = path.join(androidDir, "app", "src", "main", "AndroidManifest.xml");
let xml = fs.readFileSync(manifestPath, "utf8");

const perms = [
  "android.permission.RECORD_AUDIO",
  "android.permission.MODIFY_AUDIO_SETTINGS",
  "android.permission.INTERNET",
  "android.permission.ACCESS_NETWORK_STATE",
  "android.permission.VIBRATE"
];
let permBlock = "";
for (const p of perms) {
  if (xml.indexOf(p) === -1) permBlock += "    <uses-permission android:name=\"" + p + "\" />\n";
}
if (permBlock) xml = xml.replace("</manifest>", permBlock + "</manifest>");

if (xml.indexOf("usesCleartextTraffic") === -1) {
  xml = xml.replace(
    "<application",
    "<application\n        android:usesCleartextTraffic=\"true\""
  );
}
fs.writeFileSync(manifestPath, xml);

/* ---------------- build.gradle: surum + imza ---------------- */
const gradlePath = path.join(androidDir, "app", "build.gradle");
let g = fs.readFileSync(gradlePath, "utf8");

const pkg = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
const versionName = pkg.version || "1.0.0";
const versionCode = Math.floor(Date.now() / 1000) % 100000;
g = g.replace(/versionCode\s+\d+/, "versionCode " + versionCode);
g = g.replace(/versionName\s+"[^"]*"/, 'versionName "' + versionName + '"');

if (g.indexOf("jarvisRelease") === -1) {
  // Capacitor 7 sablonunda signingConfigs blogu yoktur; android{} icine ekliyoruz.
  const signingBlock = [
    "    signingConfigs {",
    "        jarvisRelease {",
    "            def props = new Properties()",
    "            def pf = file('keystore.properties')",
    "            if (pf.exists()) {",
    "                props.load(new FileInputStream(pf))",
    "                storeFile file(props.getProperty('storeFile', 'jarvis-release.keystore'))",
    "                storePassword props.getProperty('storePassword', '')",
    "                keyAlias props.getProperty('keyAlias', 'jarvis')",
    "                keyPassword props.getProperty('keyPassword', '')",
    "            } else {",
    "                storeFile file('debug.keystore')",
    "                storePassword 'android'",
    "                keyAlias 'androiddebugkey'",
    "                keyPassword 'android'",
    "            }",
    "        }",
    "    }",
    ""
  ].join("\n");
  g = g.replace("    buildTypes {", signingBlock + "    buildTypes {");
}
if (!/release \{[\s\S]{0,200}signingConfig/.test(g)) {
  g = g.replace(
    /(\n\s*release \{)/,
    "$1\n            signingConfig signingConfigs.jarvisRelease"
  );
}
fs.writeFileSync(gradlePath, g);

/* ---------------- ikonlar ---------------- */
const icons = path.join(root, "assets", "icons");
const res = path.join(androidDir, "app", "src", "main", "res");
const densities = [
  ["mipmap-mdpi", 48],
  ["mipmap-hdpi", 72],
  ["mipmap-xhdpi", 96],
  ["mipmap-xxhdpi", 144],
  ["mipmap-xxxhdpi", 192]
];
for (const pair of densities) {
  const dir = pair[0], size = pair[1];
  const target = path.join(res, dir);
  fs.mkdirSync(target, { recursive: true });
  const icon = path.join(icons, "icon-" + size + ".png");
  const fg = path.join(icons, "foreground-" + size + ".png");
  if (fs.existsSync(icon)) {
    fs.copyFileSync(icon, path.join(target, "ic_launcher.png"));
    fs.copyFileSync(icon, path.join(target, "ic_launcher_round.png"));
  }
  if (fs.existsSync(fg)) fs.copyFileSync(fg, path.join(target, "ic_launcher_foreground.png"));
}

/* ---------------- renkler ---------------- */
const bgColor = path.join(res, "values", "ic_launcher_background.xml");
if (fs.existsSync(bgColor)) {
  fs.writeFileSync(
    bgColor,
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#03080F</color>\n</resources>\n'
  );
}

console.log("Android projesi JARVIS icin hazirlandi (surum " + versionName + " / " + versionCode + ")");
