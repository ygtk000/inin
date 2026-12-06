# İNİN v2.6.2: telefon sekmeleri gruplandı. 11–14 sekme yerine üstte 6–7 ana sekme
# (Harita · İş · Şirket · Alışveriş · Sosyal (online) · Ben · Ayarlar); birden çok bölümü olan grubun
# alt sekmeleri hemen altında hap düğmeler olarak çıkar. Grup başına son açılan alt sekme hatırlanır;
# okunmamış/istek sayıları ana sekmede rozet olarak görünür.
# Kullanım: python3 kaynak/patch_v28_sekmeler.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'function PHNAV(' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(eski, yeni, n=1):
    global s
    if s.count(eski) != n:
        raise SystemExit('bulunamadı (%d): %s' % (s.count(eski), eski[:80]))
    s = s.replace(eski, yeni)


rep('<div class="tabs"></div><div class="ph-body"></div></div></div>`,',
    '<div class="tabs"></div><div class="subtabs"></div><div class="ph-body"></div></div></div>`,')
rep('        Vn.querySelectorAll(".tab").forEach((t) => t.classList.toggle("on", t.dataset.k === is)),\n        b.classList.remove("swap"),',
    '        PHNAV(),\n        b.classList.remove("swap"),')
rep('''    (e.forEach(([i, s]) => {
      let a = Bt(`<div class="tab ${i === is ? "on" : ""}" data-k="${i}">${s}</div>`);
      ((a.onclick = () => {
        ((is = i), ea());
      }),
        t.appendChild(a));
    }),
      C7(Vn.querySelector(".ph-body")));''',
    '''    ((PHE = e), PHNAV(), C7(Vn.querySelector(".ph-body")));''')

YENI = r'''
  var PHE = [],
    PHSON = {},
    PHG = [
      ["harita", "🗺️ Harita", ["map"]],
      ["is", "💼 İş", ["jobs", "goal", "race"]],
      ["sirket", "🏪 Şirket", ["biz", "fleet"]],
      ["alis", "🛒 Alışveriş", ["shop", "gar"]],
      ["sos", "💬 Sosyal", ["sohbet", "ark", "sira"]],
      ["ben", "👤 Ben", ["me", "ach"]],
      ["ayar", "⚙️ Ayarlar", ["set"]],
    ],
    PHCSS =
      ".phone .tabs{overflow-x:auto}.phone .tabs .tab{flex:1 1 auto;padding:10px 6px;font-size:14px}" +
      ".tbadge{display:inline-block;min-width:18px;padding:0 5px;margin-left:4px;border-radius:9px;background:#e5484d;color:#fff;font-size:11px;line-height:18px;text-shadow:none;font-style:normal}" +
      ".subtabs{display:flex;gap:6px;padding:8px 10px 2px;overflow-x:auto;scrollbar-width:none}.subtabs::-webkit-scrollbar{display:none}" +
      ".stab{flex:0 0 auto;padding:6px 14px;border-radius:16px;font-family:var(--hd);font-weight:700;font-size:13px;letter-spacing:.3px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.08);color:var(--muted);cursor:pointer;white-space:nowrap}" +
      ".stab.on{background:var(--acc);border-color:var(--acc);color:#06111f}";
  function PHNAV() {
    if (!Vn) return;
    if (!document.getElementById("phcss")) {
      let st = document.createElement("style");
      ((st.id = "phcss"), (st.textContent = PHCSS), document.head.appendChild(st));
    }
    let t = Vn.querySelector(".tabs"),
      u = Vn.querySelector(".subtabs"),
      L = new Map(PHE),
      gs = PHG.map(([g, ad, l]) => [g, ad, l.filter((k) => L.has(k))]).filter((x) => x[2].length),
      cur = gs.find((x) => x[2].includes(is)) || gs[0];
    (cur[2].includes(is) || (is = cur[2][0]), (PHSON[cur[0]] = is), (t.innerHTML = ""), (u.innerHTML = ""));
    gs.forEach(([g, ad, l]) => {
      let say = l.reduce((a, k) => a + (+((L.get(k).match(/\((\d+)\)$/) || [])[1] || 0)), 0),
        a = Bt(`<div class="tab ${g === cur[0] ? "on" : ""}" data-g="${g}">${ad}${say ? `<span class="tbadge">${say}</span>` : ""}</div>`);
      ((a.onclick = () => {
        ((is = PHSON[g] || l[0]), ea());
      }),
        t.appendChild(a));
    });
    ((u.style.display = cur[2].length > 1 ? "" : "none"),
      cur[2].forEach((k) => {
        let b = Bt(`<div class="stab ${k === is ? "on" : ""}" data-k="${k}">${L.get(k)}</div>`);
        ((b.onclick = () => {
          ((is = k), ea());
        }),
          u.appendChild(b));
      }));
  }'''
rep('\n  function Ts() {', YENI + '\n  function Ts() {')
open(F, 'w', encoding='utf8').write(s)
print('ok')
