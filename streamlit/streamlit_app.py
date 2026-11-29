"""請求書OCR 確認アプリ（Streamlit in Snowflake）
左に元の請求書、右に AI_EXTRACT の抽出結果を並べて表示する。
前提：ノートブックで INVOICE_EXTRACT_RAW / INVOICE_HEADER / INVOICE_LINES を作成済み。"""
import base64

import streamlit as st
from snowflake.snowpark.context import get_active_session

STAGE = "@OCR_HANDSON_DB.INVOICE.INVOICE_STAGE"
SCHEMA = "OCR_HANDSON_DB.INVOICE"

st.set_page_config(page_title="請求書OCR 確認", layout="wide")
session = get_active_session()


@st.cache_data
def load_header():
    return session.table(f"{SCHEMA}.INVOICE_HEADER").sort("FILE_NAME").to_pandas()


@st.cache_data
def load_lines(file_name):
    return (session.table(f"{SCHEMA}.INVOICE_LINES")
            .filter(f"FILE_NAME = '{file_name.replace(chr(39), '')}'")
            .sort("LINE_NO").to_pandas())


@st.cache_data
def load_file(file_name):
    with session.file.get_stream(f"{STAGE}/{file_name}") as f:
        return f.read()


st.title("請求書OCR 確認画面")
header = load_header()
if header.empty:
    st.warning("抽出結果がありません。先にノートブックのステップ4まで実行してください。")
    st.stop()

with st.sidebar:
    st.subheader("請求書一覧")
    file_name = st.radio("確認する請求書", header["FILE_NAME"],
                         format_func=lambda f: f"{header.set_index('FILE_NAME').loc[f, 'VENDOR_NAME']}（{f}）")

h = header.set_index("FILE_NAME").loc[file_name]
lines = load_lines(file_name)

left, right = st.columns(2)
with left:
    st.subheader("元の請求書")
    data = load_file(file_name)
    if file_name.lower().endswith(".pdf"):
        b64 = base64.b64encode(data).decode()
        st.markdown(f'<iframe src="data:application/pdf;base64,{b64}" width="100%" height="800"></iframe>',
                    unsafe_allow_html=True)
        st.download_button("PDFをダウンロード", data, file_name=file_name)
    else:
        st.image(data, use_container_width=True)

with right:
    st.subheader("抽出結果")
    c1, c2 = st.columns(2)
    c1.metric("取引先名", h["VENDOR_NAME"])
    c2.metric("請求金額（税込）", f"¥{h['TOTAL_AMOUNT']:,.0f}" if h["TOTAL_AMOUNT"] == h["TOTAL_AMOUNT"] else "-")
    st.table({
        "項目": ["請求書番号", "請求日", "支払期限", "税抜金額", "消費税", "登録番号"],
        "値": [h["INVOICE_NUMBER"] or "（なし）", str(h["INVOICE_DATE"]), str(h["DUE_DATE"]),
              f"{h['SUBTOTAL']:,.0f}", f"{h['TAX']:,.0f}", h["REGISTRATION_NUMBER"]],
    })
    st.markdown("**明細**")
    st.dataframe(lines.drop(columns=["FILE_NAME"]), hide_index=True, use_container_width=True)

    line_sum = lines["AMOUNT"].sum()
    if line_sum == h["SUBTOTAL"]:
        st.success(f"明細合計 {line_sum:,.0f} = 税抜金額")
    else:
        st.warning(f"明細合計 {line_sum:,.0f} ≠ 税抜金額 {h['SUBTOTAL']:,.0f}"
                   f"（差額 {h['SUBTOTAL'] - line_sum:,.0f}）明細外の加算がないか確認してください")
    if h["SUBTOTAL"] + h["TAX"] != h["TOTAL_AMOUNT"]:
        st.error("税抜金額 + 消費税 が請求金額と一致しません")
