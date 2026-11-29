"""請求書OCR 承認アプリ（Streamlit in Snowflake）

AI_EXTRACT の score（確信度）と citation（抽出元の位置）を使い、担当者が抽出結果を確認・修正して承認する。
- 左：請求書の画像に抽出元の位置を枠で表示（基準以上=緑 / 未満=赤、選んだ項目=青の太枠）
- 右：項目ごとの抽出値とスコア。値は修正でき、承認・差戻しの結果を INVOICE_APPROVAL に保存する
"""
import io
import json

import pandas as pd
import pypdfium2 as pdfium
import streamlit as st
from PIL import ImageDraw
from snowflake.snowpark.context import get_active_session

SCHEMA = "OCR_HANDSON_DB.INVOICE"
STAGE = f"@{SCHEMA}.INVOICE_STAGE"

HEADER_FIELDS = {
    "vendor_name": ("取引先名", "請求元（発行者）の会社名"),
    "invoice_number": ("請求書番号", "請求書番号"),
    "invoice_date": ("請求日", "請求日（発行日）。YYYY-MM-DD形式"),
    "due_date": ("支払期限", "支払期限。YYYY-MM-DD形式"),
    "subtotal": ("小計（税抜）", "小計（税抜）の金額（数値のみ）"),
    "tax": ("消費税", "消費税額（数値のみ）"),
    "total_amount": ("請求金額（税込）", "税込の請求金額合計（数値のみ）"),
    "registration_number": ("登録番号", "インボイス登録番号（Tから始まる13桁）"),
}
LINE_COLS = {
    "category": ("区分", "区分（従量制・軒建・早朝便・幹線・中継料など）"),
    "route": ("地区・便", "地区・便"),
    "quantity": ("数量", "数量（数値のみ）"),
    "unit": ("単位", "単位（kg・軒・台日・便・回など）"),
    "unit_price": ("単価", "単価（数値のみ）"),
    "amount": ("金額", "金額（数値のみ）"),
}
LINES_KEY = "line_items"
STATUS_ICON = {"未確認": "⬜", "承認済": "✅", "差戻し": "↩️"}


def sql_str(s):
    return "'" + s.replace("\\", "\\\\").replace("'", "''") + "'"


def response_format_sql():
    props = [f"'{k}': {{'type': 'string', 'description': {sql_str(d)}}}" for k, (_, d) in HEADER_FIELDS.items()]
    cols = ", ".join(f"'{k}'" for k in LINE_COLS)
    col_props = ", ".join(f"'{k}': {{'type': 'array', 'description': {sql_str(d)}}}" for k, (_, d) in LINE_COLS.items())
    props.append(f"'{LINES_KEY}': {{'type': 'object', 'description': '請求明細の表（小計・消費税・合計の行は含めない）', "
                 f"'column_ordering': [{cols}], 'properties': {{{col_props}}}}}")
    return "{'schema': {'type': 'object', 'properties': {" + ", ".join(props) + "}}}"


st.set_page_config(page_title="請求書OCR 承認", layout="wide")
session = get_active_session()

session.sql(f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.INVOICE_EXTRACT_SCORED (
  FILE_NAME STRING, EXTRACTED_AT TIMESTAMP_LTZ, RESULT VARIANT)""").collect()
session.sql(f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.INVOICE_APPROVAL (
  FILE_NAME STRING, STATUS STRING, HEADER VARIANT, LINE_ITEMS VARIANT,
  CORRECTED_FIELDS ARRAY, COMMENT STRING, REVIEWER STRING, REVIEWED_AT TIMESTAMP_LTZ)""").collect()


def run_extraction():
    """ステージ上の未抽出ファイルを AI_EXTRACT（scores / citation 付き）で抽出して保存する。"""
    session.sql(f"""INSERT INTO {SCHEMA}.INVOICE_EXTRACT_SCORED
SELECT d.RELATIVE_PATH, CURRENT_TIMESTAMP(),
  AI_EXTRACT(file => TO_FILE('{STAGE}', d.RELATIVE_PATH),
             responseFormat => {response_format_sql()},
             scores => TRUE, citation => TRUE)
FROM DIRECTORY({STAGE}) d
WHERE d.RELATIVE_PATH NOT IN (SELECT FILE_NAME FROM {SCHEMA}.INVOICE_EXTRACT_SCORED)""").collect()


@st.cache_data(ttl=60)
def load_extractions():
    rows = session.sql(f"""SELECT FILE_NAME, RESULT FROM {SCHEMA}.INVOICE_EXTRACT_SCORED
QUALIFY ROW_NUMBER() OVER (PARTITION BY FILE_NAME ORDER BY EXTRACTED_AT DESC) = 1
ORDER BY FILE_NAME""").collect()
    return {r["FILE_NAME"]: json.loads(r["RESULT"]) for r in rows}


def load_status():
    rows = session.sql(f"""SELECT FILE_NAME, STATUS, HEADER, LINE_ITEMS, COMMENT, REVIEWER, REVIEWED_AT
FROM {SCHEMA}.INVOICE_APPROVAL""").collect()
    return {r["FILE_NAME"]: r.as_dict() for r in rows}


@st.cache_data
def load_page_image(file_name):
    with session.file.get_stream(f"{STAGE}/{file_name}") as f:
        data = f.read()
    if file_name.lower().endswith(".pdf"):
        return pdfium.PdfDocument(data)[0].render(scale=2).to_pil().convert("RGB")
    from PIL import Image
    return Image.open(io.BytesIO(data)).convert("RGB")


def draw_boxes(img, citations, scores, threshold, focus):
    img = img.copy()
    draw = ImageDraw.Draw(img)
    w, h = img.size
    pad = w * 0.008
    for field, boxes in citations.items():
        score = scores.get(field, {}).get("score", 0)
        color = "#2e7d32" if score >= threshold else "#d32f2f"
        width = 3
        if field == focus:
            color, width = "#1565c0", 6
        for b in boxes:
            if b.get("page", 1) != 1:
                continue
            x1, y1 = b["upper_left"]
            x2, y2 = b["lower_right"]
            draw.rectangle([x1 / 100 * w - pad, y1 / 100 * h - pad, x2 / 100 * w + pad, y2 / 100 * h + pad],
                           outline=color, width=width)
    return img


# ------------------------------------------------------------------ サイドバー
with st.sidebar:
    st.header("請求書OCR 承認")
    threshold = st.slider("スコアの基準値（未満は要確認）", 0.50, 1.00, 0.90, 0.01)
    if st.button("未抽出の請求書を抽出する", use_container_width=True):
        with st.spinner("AI_EXTRACT で抽出しています…"):
            run_extraction()
        load_extractions.clear()
        st.rerun()

extractions = load_extractions()
status = load_status()
if not extractions:
    st.info("抽出結果がまだありません。サイドバーの「未抽出の請求書を抽出する」を押してください。")
    st.stop()

with st.sidebar:
    def label(f):
        s = status.get(f, {}).get("STATUS", "未確認")
        low = sum(1 for v in extractions[f].get("scoring", {}).get("scores", {}).values() if v.get("score", 0) < threshold)
        warn = f" ⚠{low}" if low and s == "未確認" else ""
        return f"{STATUS_ICON[s]} {extractions[f]['response'].get('vendor_name', f)}{warn}"
    file_name = st.radio("請求書", list(extractions), format_func=label)
    done = sum(1 for f in extractions if status.get(f, {}).get("STATUS") == "承認済")
    st.progress(done / len(extractions), text=f"承認済 {done} / {len(extractions)}")

result = extractions[file_name]
resp = result.get("response", {})
scores = result.get("scoring", {}).get("scores", {})
citations = result.get("citations", {}).get("bounding_boxes", {})
current = status.get(file_name)

if current:
    st.caption(f"{STATUS_ICON[current['STATUS']]} {current['STATUS']}（{current['REVIEWER']}・{current['REVIEWED_AT']:%Y-%m-%d %H:%M}）"
               + (f"　コメント：{current['COMMENT']}" if current.get("COMMENT") else ""))

left, right = st.columns([1, 1])

# ------------------------------------------------------------------ 右：抽出結果の確認・修正
with right:
    st.subheader("抽出結果の確認")
    focus = st.selectbox("位置を表示する項目", list(HEADER_FIELDS) + [LINES_KEY],
                         format_func=lambda k: HEADER_FIELDS.get(k, ("明細",))[0])
    saved_header = json.loads(current["HEADER"]) if current else {}
    edited = {}
    for key, (name, _) in HEADER_FIELDS.items():
        score = scores.get(key, {}).get("score")
        ok = score is not None and score >= threshold
        badge = f"{'🟢' if ok else '🔴 要確認'}  score {score:.2f}" if score is not None else "🔴 スコアなし"
        c1, c2 = st.columns([3, 2])
        edited[key] = c1.text_input(name, value=saved_header.get(key, str(resp.get(key, ""))),
                                    key=f"{file_name}:{key}")
        c2.markdown(f"<div style='padding-top:34px'>{badge}</div>", unsafe_allow_html=True)

    line_score = scores.get(LINES_KEY, {}).get("score")
    st.markdown(f"**明細**　{'🟢' if line_score and line_score >= threshold else '🔴 要確認'}  "
                f"score {line_score:.2f}（表全体のスコア）" if line_score is not None else "**明細**")
    raw_lines = resp.get(LINES_KEY, {})
    lines_df = pd.DataFrame({LINE_COLS[k][0]: raw_lines.get(k, []) for k in LINE_COLS})
    if current:
        lines_df = pd.DataFrame(json.loads(current["LINE_ITEMS"]))
    edited_lines = st.data_editor(lines_df, num_rows="dynamic", use_container_width=True, key=f"{file_name}:lines")

    # 金額の検算
    def num(v):
        try:
            return float(str(v).replace(",", "").replace("¥", ""))
        except ValueError:
            return None
    line_sum = sum(num(v) or 0 for v in edited_lines["金額"])
    sub, tax, total = num(edited["subtotal"]), num(edited["tax"]), num(edited["total_amount"])
    checks = [("明細合計 = 小計", sub is not None and line_sum == sub),
              ("小計 + 消費税 = 請求金額", None not in (sub, tax, total) and sub + tax == total)]
    st.markdown("　".join(f"{'✅' if ok else '❌'} {n}" for n, ok in checks))

    comment = st.text_input("コメント（差戻しの理由など）", value=(current or {}).get("COMMENT") or "",
                            key=f"{file_name}:comment")
    b1, b2 = st.columns(2)
    action = None
    if b1.button("✅ 承認する", type="primary", use_container_width=True):
        action = "承認済"
    if b2.button("↩️ 差し戻す", use_container_width=True):
        action = "差戻し"
    if action:
        corrected = [k for k in HEADER_FIELDS if edited[k] != str(resp.get(k, ""))]
        original_lines = pd.DataFrame({LINE_COLS[k][0]: raw_lines.get(k, []) for k in LINE_COLS})
        if not edited_lines.astype(str).reset_index(drop=True).equals(original_lines.astype(str)):
            corrected.append(LINES_KEY)
        session.sql(f"""MERGE INTO {SCHEMA}.INVOICE_APPROVAL t
USING (SELECT ? AS FILE_NAME, ? AS STATUS, PARSE_JSON(?) AS HEADER, PARSE_JSON(?) AS LINE_ITEMS,
              PARSE_JSON(?)::ARRAY AS CORRECTED_FIELDS, ? AS COMMENT) s
ON t.FILE_NAME = s.FILE_NAME
WHEN MATCHED THEN UPDATE SET STATUS = s.STATUS, HEADER = s.HEADER, LINE_ITEMS = s.LINE_ITEMS,
  CORRECTED_FIELDS = s.CORRECTED_FIELDS, COMMENT = s.COMMENT, REVIEWER = CURRENT_USER(), REVIEWED_AT = CURRENT_TIMESTAMP()
WHEN NOT MATCHED THEN INSERT VALUES (s.FILE_NAME, s.STATUS, s.HEADER, s.LINE_ITEMS, s.CORRECTED_FIELDS, s.COMMENT,
  CURRENT_USER(), CURRENT_TIMESTAMP())""",
                    params=[file_name, action, json.dumps(edited, ensure_ascii=False),
                            edited_lines.astype(str).to_json(orient="records", force_ascii=False),
                            json.dumps(corrected), comment]).collect()
        st.toast(f"{action}にしました" + (f"（修正：{len(corrected)}項目）" if corrected else ""))
        st.rerun()

# ------------------------------------------------------------------ 左：元の請求書＋抽出元の位置
with left:
    st.subheader("元の請求書")
    st.caption("枠：🟩 基準以上　🟥 基準未満　🟦 選んだ項目")
    img = draw_boxes(load_page_image(file_name), citations, scores, threshold, focus)
    st.image(img, use_container_width=True)

# ------------------------------------------------------------------ 承認結果の一覧
with st.expander("承認結果の一覧（INVOICE_APPROVAL）"):
    st.dataframe(session.table(f"{SCHEMA}.INVOICE_APPROVAL").sort("FILE_NAME").to_pandas(), use_container_width=True)
