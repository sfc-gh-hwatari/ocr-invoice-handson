"""ハンズオン用ダミー請求書（運送会社・外部業者 → 株式会社トーハン）を生成する。
会社名・住所・登録番号・金額はすべて架空。書式をあえてバラバラにしている。
HTML → Chrome headless で PDF / PNG を出力。"""
import subprocess, pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
NOTE = "※本書類はハンズオン用のサンプルです。記載の会社名・番号・金額はすべて架空のものです。"


def yen(n): return f"{n:,}"


def lines_html(items, cols):
    return "".join("<tr>" + "".join(f"<td class='{c[2]}'>{c[1](it)}</td>" for c in cols) + "</tr>" for it in items)


# ---------- 1. 運送会社（縦型・標準的な表、西暦） ----------
def inv_transport():
    items = [  # 日付, 発地, 着地, 個口, 重量kg, 運賃
        ("11/04", "桶川流通センター", "大阪支店", 120, 1850, 98000),
        ("11/11", "桶川流通センター", "名古屋支店", 80, 1210, 64500),
        ("11/18", "桶川流通センター", "福岡支店", 60, 930, 88000),
        ("11/25", "王子流通センター", "仙台支店", 45, 640, 52000),
    ]
    sub = sum(i[5] for i in items); fuel = 18000; tax = int((sub + fuel) * 0.1); total = sub + fuel + tax
    cols = [("日付", lambda i: i[0], ""), ("発地", lambda i: i[1], ""), ("着地", lambda i: i[2], ""),
            ("個口", lambda i: i[3], "r"), ("重量(kg)", lambda i: yen(i[4]), "r"), ("運賃(円)", lambda i: yen(i[5]), "r")]
    head = "".join(f"<th>{c[0]}</th>" for c in cols)
    return f"""<style>h1{{text-align:center;letter-spacing:.6em;border-bottom:3px double #333}} th{{background:#dfe8f5}}</style>
<h1>請 求 書</h1>
<div class=hdr><div><div class=to>株式会社トーハン 御中</div><p>2026年11月分の運送料を下記の通りご請求いたします。</p>
<div class=total>ご請求金額　¥{yen(total)}-</div></div>
<table class=meta><tr><td>請求番号</td><td>MT-202611-0193</td></tr><tr><td>発行日</td><td>2026年11月30日</td></tr>
<tr><td colspan=2 style='padding-top:10px'><b>みなと急送株式会社</b><br>〒135-0064 東京都江東区青海9-9-9<br>TEL 03-0000-4444<br>登録番号 T1111222233334</td></tr></table></div>
<table class=items><tr>{head}</tr>{lines_html(items, cols)}</table>
<table class=sum><tr><td>運賃小計</td><td class=r>{yen(sub)}</td></tr><tr><td>燃料サーチャージ</td><td class=r>{yen(fuel)}</td></tr>
<tr><td>消費税(10%)</td><td class=r>{yen(tax)}</td></tr><tr><td><b>合計</b></td><td class=r><b>{yen(total)}</b></td></tr></table>
<p>お支払期限：2026年12月31日<br>お振込先：りそな銀行 豊洲支店 普通 1112223 ミナトキユウソウ（カ</p>"""


# ---------- 2. 倉庫会社（青帯・項目名が独自、スラッシュ日付） ----------
def inv_warehouse():
    items = [  # 内容, 数量, 単位, 単価, 金額
        ("保管料（1期）", 1200, "坪", 3500), ("保管料（2期）", 1200, "坪", 3500),
        ("入庫荷役料", 8400, "ケース", 45), ("出庫荷役料", 9100, "ケース", 50), ("返品検品作業", 3200, "冊", 12),
    ]
    items = [(*i, i[1] * i[3]) for i in items]
    sub = sum(i[4] for i in items); tax = int(sub * 0.1); total = sub + tax
    cols = [("作業内容", lambda i: i[0], ""), ("数量", lambda i: yen(i[1]), "r"), ("単位", lambda i: i[2], ""),
            ("単価", lambda i: yen(i[3]), "r"), ("金額", lambda i: yen(i[4]), "r")]
    head = "".join(f"<th>{c[0]}</th>" for c in cols)
    return f"""<style>h1{{background:#1f6f8b;color:#fff;padding:8px 14px}} th{{background:#1f6f8b;color:#fff}}</style>
<h1>INVOICE ／ ご請求書</h1>
<table class=meta style='margin-left:auto'><tr><td>Invoice No.</td><td>KL-2611-007</td></tr><tr><td>Date</td><td>2026/11/30</td></tr>
<tr><td>支払期日</td><td>2026/12/20</td></tr></table>
<div class=hdr><div><b>Bill To:</b><div class=to>株式会社トーハン 物流本部 御中</div></div>
<div style='text-align:right'><b>関東ロジパーク株式会社</b><br>埼玉県桶川市川田谷8-8-8<br>TEL 048-000-5555<br>適格請求書発行事業者 T2222333344445</div></div>
<table class=items><tr>{head}</tr>{lines_html(items, cols)}</table>
<table class=sum><tr><td>Subtotal</td><td class=r>¥{yen(sub)}</td></tr><tr><td>Tax 10%</td><td class=r>¥{yen(tax)}</td></tr>
<tr><td><b>TOTAL</b></td><td class=r><b>¥{yen(total)}</b></td></tr></table>
<p>振込先：埼玉りそな銀行 桶川支店 普通 2223334 カントウロジパーク（カ</p>"""


# ---------- 3. 梱包資材業者（和暦・合計が上部、罫線なし） ----------
def inv_material():
    items = [("段ボール箱 A式 120サイズ", "W450×D350×H300", 3000, 98), ("段ボール箱 A式 100サイズ", "W400×D300×H250", 5000, 82),
             ("PPバンド 白", "15mm×2500m", 40, 2600), ("緩衝材 エアキャップ", "1200mm×42m", 60, 1850)]
    items = [(*i, i[2] * i[3]) for i in items]
    sub = sum(i[4] for i in items); tax = int(sub * 0.1); total = sub + tax
    cols = [("品名", lambda i: i[0], ""), ("規格", lambda i: i[1], ""), ("数量", lambda i: yen(i[2]), "r"),
            ("単価", lambda i: yen(i[3]), "r"), ("金額", lambda i: yen(i[4]), "r")]
    head = "".join(f"<th>{c[0]}</th>" for c in cols)
    return f"""<style>h1{{text-align:right;font-family:serif}} th{{background:#eee}} table.items td,table.items th{{border:none;border-bottom:1px solid #999}}</style>
<h1>御請求書</h1>
<p style='text-align:right'>令和8年11月28日<br>No. 26-1128-04</p>
<div class=to>株式会社トーハン 御中</div>
<p>毎度格別のお引き立てを賜り厚く御礼申し上げます。下記の通りご請求申し上げます。</p>
<table class=sum style='margin:0;width:60%'><tr><td>今回御請求額（税込）</td><td class=r style='font-size:16pt'><b>¥{yen(total)}</b></td></tr></table>
<p style='text-align:right'>北光パッケージ合同会社<br>〒060-0042 北海道札幌市中央区大通西6-6-6<br>TEL 011-000-6666　登録番号 T3333444455556</p>
<table class=items><tr>{head}</tr>{lines_html(items, cols)}</table>
<table class=sum><tr><td>税抜合計</td><td class=r>{yen(sub)}</td></tr><tr><td>消費税等</td><td class=r>{yen(tax)}</td></tr></table>
<p>お支払期日：令和9年1月10日<br>お振込先：北洋銀行 大通支店 普通 3334445 ホツコウパツケージ（ド</p>"""


# ---------- 4. 清掃業者（手書き風・スキャン画像 PNG、明細少なめ） ----------
def inv_cleaning():
    return """<style>body{background:#f6f3ea;transform:rotate(-1.2deg);font-family:'Klee','Hiragino Maru Gothic ProN',sans-serif}
h1{text-align:center} td,th{border:1px solid #555}</style>
<h1>請求書</h1>
<p>株式会社トーハン 王子流通センター 様</p>
<p style='text-align:right'>令和8年11月30日<br>さくら美装サービス<br>代表 架空 太郎<br>東京都北区王子5-5-5　TEL 03-0000-7777<br>登録番号 T4444555566667</p>
<table class=items><tr><th>内容</th><th>回数</th><th>単価</th><th>金額</th></tr>
<tr><td>定期清掃（倉庫床面）</td><td class=r>4</td><td class=r>45,000</td><td class=r>180,000</td></tr>
<tr><td>窓ガラス清掃</td><td class=r>1</td><td class=r>60,000</td><td class=r>60,000</td></tr>
<tr><td>廃棄物回収</td><td class=r>2</td><td class=r>15,000</td><td class=r>30,000</td></tr></table>
<p style='font-size:15pt'>合計　270,000円　消費税 27,000円　<u>ご請求額 297,000円</u></p>
<p>お振込期限 12月末日まで　ゆうちょ銀行 〇一八店 普通 4445556</p>"""


BASE = """<html><head><meta charset=utf-8><style>@page{size:A4;margin:16mm}
body{font-family:'Hiragino Sans','Hiragino Kaku Gothic ProN',sans-serif;font-size:11pt;color:#222;padding:10px}
table{border-collapse:collapse;width:100%} td,th{border:1px solid #888;padding:5px 7px} .r{text-align:right}
.hdr{display:flex;justify-content:space-between;margin-top:14px} .to{font-size:14pt;border-bottom:1px solid #333}
.total{font-size:16pt;font-weight:bold;border-bottom:2px solid #333;display:inline-block;padding:4px 12px;white-space:nowrap}
.meta{width:auto} .meta td{border:none;padding:2px 6px;font-size:10pt;white-space:nowrap} table.items{margin-top:18px}
table.sum{width:45%;margin:12px 0 0 auto}</style></head><body>{body}<p style='font-size:9pt;color:#666'>{note}</p></body></html>"""

DOCS = [("invoice_01_minato_kyuso", inv_transport, "pdf"), ("invoice_02_kanto_logipark", inv_warehouse, "pdf"),
        ("invoice_03_hokko_package", inv_material, "pdf"), ("invoice_04_sakura_bisou_scan", inv_cleaning, "png")]

for name, fn, kind in DOCS:
    h = OUT / f"{name}.html"
    h.write_text(BASE.replace("{body}", fn()).replace("{note}", NOTE), encoding="utf-8")
    out = OUT / f"{name}.{kind}"
    flag = f"--print-to-pdf={out}" if kind == "pdf" else f"--screenshot={out}"
    args = [CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--hide-scrollbars", flag]
    if kind == "png": args.append("--window-size=1000,1200")
    subprocess.run(args + [h.as_uri()], check=True, capture_output=True)
    h.unlink()
    print("created", out.name)
