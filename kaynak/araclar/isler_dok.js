// İş noktalarını (alış/teslim) ve eşya listesini oyundan döker -> kaynak/denge/isler.json
// Kullanım: (depo kökünde `python3 -m http.server 8765` açıkken) node kaynak/araclar/isler_dok.js
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto("http://localhost:8765/index.html");
  await p.waitForFunction(() => window.__POI && window.__POI().alis.length > 0, null, { timeout: 60000 });
  const v = await p.evaluate(() => window.__POI());
  await b.close();
  const F = path.join(__dirname, "..", "denge", "isler.json");
  fs.writeFileSync(F, "{\n" + Object.entries(v).map(([k, l]) => ` "${k}": [\n` + l.map((e) => "  " + JSON.stringify(e)).join(",\n") + "\n ]").join(",\n") + "\n}\n");
  console.log("alis", v.alis.length, "teslim", v.teslim.length, "esya", v.esya.length);
})();
