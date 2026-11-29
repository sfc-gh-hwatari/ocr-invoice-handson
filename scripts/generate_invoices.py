"""ハンズオン用ダミー請求書（運送会社 → 株式会社トーハン）を生成する。
会社名・住所・登録番号・金額はすべて架空。
抽出が安定するよう、項目はすべて埋め、明細の列（区分／地区・便／数量／単位／単価／金額）は全社共通にしている。
書式の違いは色とレイアウトのみ。HTML → Chrome headless で PDF を出力。"""
import subprocess, pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
NOTE = "※本書類はハンズオン用のサンプルです。記載の会社名・番号・金額はすべて架空のものです。"

INVOICES = [
    dict(file="invoice_01_minato_kyuso", style="a", vendor="みなと急送株式会社",
         addr="〒135-0064 東京都江東区青海9-9-9", tel="03-0000-4444", reg="T1111222233334",
         no="MT-2611-0193", date="2026年11月30日", due="2026年12月31日",
         bank="りそな銀行 豊洲支店 普通 1112223 ミナトキユウソウ（カ",
         items=[("従量制", "城東地区 1便", 18500, "kg", 6, 111000),
                ("従量制", "城東地区 2便", 12100, "kg", 6, 72600),
                ("従量制", "城南地区 1便", 9300, "kg", 7, 65100),
                ("中継料", "王子中継センター", 4, "回", 15000, 60000)]),
    dict(file="invoice_02_aozora_unyu", style="b", vendor="青空運輸株式会社",
         addr="〒330-0854 埼玉県さいたま市大宮区桜木町8-8-8", tel="048-000-5555", reg="T2222333344445",
         no="AU-202611-007", date="2026年11月30日", due="2026年12月25日",
         bank="埼玉りそな銀行 大宮支店 普通 2223334 アオゾラウンユ（カ",
         items=[("軒建", "大宮地区 1便", 620, "軒", 450, 279000),
                ("軒建", "浦和地区 1便", 480, "軒", 450, 216000),
                ("軒建", "川越地区 2便", 350, "軒", 500, 175000)]),
    dict(file="invoice_03_hokuto_butsuryu", style="c", vendor="北斗物流株式会社",
         addr="〒060-0042 北海道札幌市中央区大通西6-6-6", tel="011-000-6666", reg="T3333444455556",
         no="HB-26-1128", date="2026年11月28日", due="2027年1月10日",
         bank="北洋銀行 大通支店 普通 3334445 ホクトブツリユウ（カ",
         items=[("早朝便", "札幌中央地区 CVS早朝便", 30, "台日", 22000, 660000),
                ("早朝便", "札幌北地区 CVS早朝便", 26, "台日", 22000, 572000),
                ("従量制", "札幌東地区 1便", 7800, "kg", 8, 62400)]),
    dict(file="invoice_04_sakura_kansen", style="d", vendor="さくら幹線輸送株式会社",
         addr="〒114-0002 東京都北区王子5-5-5", tel="03-0000-7777", reg="T4444555566667",
         no="SK-1130-04", date="2026年11月30日", due="2026年12月31日",
         bank="三井住友銀行 王子支店 普通 4445556 サクラカンセンユソウ（カ",
         items=[("幹線", "桶川 → 大阪 幹線便", 8, "便", 185000, 1480000),
                ("幹線", "桶川 → 名古屋 幹線便", 8, "便", 120000, 960000),
                ("幹線", "桶川 → 仙台 幹線便", 4, "便", 110000, 440000)]),
]

CSS = {
    "a": "h1{text-align:center;letter-spacing:.6em;border-bottom:3px double #333} th{background:#dfe8f5}",
    "b": "h1{background:#1f6f8b;color:#fff;padding:8px 14px;letter-spacing:.3em} th{background:#1f6f8b;color:#fff}",
    "c": "h1{text-align:center;letter-spacing:.6em;color:#3a5a40;border-bottom:3px solid #3a5a40} th{background:#e3ede4}",
    "d": "h1{text-align:center;letter-spacing:.6em;background:#f3e9e9;padding:6px} th{background:#f3e9e9}",
}


def yen(n): return f"{n:,}"


def html(inv):
    rows = ""
    for i, (kind, area, qty, unit, price, amt) in enumerate(inv["items"], 1):
        assert qty * price == amt, (inv["file"], i)
        rows += (f"<tr><td class=c>{i}</td><td>{kind}</td><td>{area}</td><td class=r>{yen(qty)}</td>"
                 f"<td class=c>{unit}</td><td class=r>{yen(price)}</td><td class=r>{yen(amt)}</td></tr>")
    sub = sum(i[5] for i in inv["items"]); tax = sub // 10; total = sub + tax
    return f"""<html><head><meta charset=utf-8><style>@page{{size:A4;margin:16mm}}
body{{font-family:'Hiragino Sans','Hiragino Kaku Gothic ProN',sans-serif;font-size:11pt;color:#222}}
table{{border-collapse:collapse;width:100%}} td,th{{border:1px solid #888;padding:5px 7px}} .r{{text-align:right}} .c{{text-align:center}}
.hdr{{display:flex;justify-content:space-between;margin-top:14px}} .to{{font-size:14pt;border-bottom:1px solid #333}}
.total{{font-size:16pt;font-weight:bold;border-bottom:2px solid #333;display:inline-block;padding:4px 12px;white-space:nowrap}}
.meta td{{border:none;padding:2px 6px;font-size:10pt;white-space:nowrap}} table.items{{margin-top:18px}}
table.sum{{width:45%;margin:12px 0 0 auto}} {CSS[inv['style']]}</style></head><body>
<h1>請 求 書</h1>
<div class=hdr><div><div class=to>株式会社トーハン 御中</div>
<p>2026年11月分の運送料を下記の通りご請求申し上げます。</p>
<div class=total>ご請求金額　¥{yen(total)}（税込）</div></div>
<table class=meta style="width:auto"><tr><td>請求書番号</td><td>{inv['no']}</td></tr>
<tr><td>請求日</td><td>{inv['date']}</td></tr><tr><td>支払期限</td><td>{inv['due']}</td></tr>
<tr><td colspan=2 style="padding-top:10px"><b>{inv['vendor']}</b><br>{inv['addr']}<br>TEL {inv['tel']}<br>登録番号 {inv['reg']}</td></tr></table></div>
<table class=items><tr><th>No</th><th>区分</th><th>地区・便</th><th>数量</th><th>単位</th><th>単価(円)</th><th>金額(円)</th></tr>{rows}</table>
<table class=sum><tr><td>小計（税抜）</td><td class=r>{yen(sub)}</td></tr><tr><td>消費税（10%）</td><td class=r>{yen(tax)}</td></tr>
<tr><td><b>合計（税込）</b></td><td class=r><b>{yen(total)}</b></td></tr></table>
<p style="margin-top:24px">お振込先：{inv['bank']}</p>
<p style="font-size:9pt;color:#666">{NOTE}</p></body></html>"""


for old in OUT.glob("invoice_*"):
    old.unlink()
for inv in INVOICES:
    h = OUT / f"{inv['file']}.html"
    h.write_text(html(inv), encoding="utf-8")
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT / (inv['file'] + '.pdf')}", h.as_uri()], check=True, capture_output=True)
    h.unlink()
    print("created", inv["file"] + ".pdf")
