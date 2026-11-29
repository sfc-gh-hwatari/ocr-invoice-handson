# 請求書OCR ハンズオン（Snowflake Cortex AI）

運送会社・倉庫会社・資材業者・清掃業者などから届く **書式がバラバラな請求書** を、
Snowflake の AI 関数（`AI_PARSE_DOCUMENT` / `AI_EXTRACT`）で読み取り、テーブルとして活用するハンズオンです。

- 取引先名・請求日・金額などのヘッダー項目の抽出
- 表形式の明細（内容・数量・単位・単価・金額）の抽出
- 元の請求書と抽出結果の並列表示、金額の整合性チェック

## リポジトリ構成

```
.
├── data/                         # サンプル請求書（すべて架空）
│   ├── invoice_01_minato_kyuso.pdf        運送会社（標準的な表、燃料サーチャージあり）
│   ├── invoice_02_kanto_logipark.pdf      倉庫会社（英日混在の書式）
│   ├── invoice_03_hokko_package.pdf       梱包資材業者（和暦、罫線なし）
│   └── invoice_04_sakura_bisou_scan.png   清掃業者（傾いたスキャン画像、請求書番号なし）
├── setup/
│   ├── 00_deploy_from_github.sql # ★これ1本で環境一式を作成（推奨）
│   ├── 01_setup.sql              # （手動で構築する場合）DB・ステージ等の作成
│   ├── 02_streamlit_app.sql      # （手動で構築する場合）Streamlit アプリ作成
│   └── 99_cleanup.sql            # 後片付け
├── notebooks/
│   └── invoice_ocr_handson.ipynb # ハンズオン本体（Snowflake Notebook）
├── streamlit/
│   └── streamlit_app.py          # 確認画面アプリ（Streamlit in Snowflake）
└── scripts/
    └── generate_invoices.py      # サンプル請求書の生成スクリプト（再生成したい場合のみ）
```

## 前提条件

- Snowflake アカウントと `ACCOUNTADMIN` ロール（GitHub 連携用の API 統合の作成に必要。以降は `SYSADMIN` で作成）
- Cortex AI 関数（`AI_PARSE_DOCUMENT`, `AI_EXTRACT`）が利用できること
  - アカウントのリージョンで未提供の場合は、管理者が
    `ALTER ACCOUNT SET CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION';` を設定してください
  - トライアルアカウントでは AI 関数が制限されている場合があります

## 手順

### 1. デプロイ SQL を実行する（これだけで準備完了）

1. Snowsight の **プロジェクト → ワークスペース** で新しい SQL ファイルを作成
2. [`setup/00_deploy_from_github.sql`](setup/00_deploy_from_github.sql) の内容を貼り付けて **すべて実行**
3. 最後のクエリで請求書ファイルが4件表示されれば完了です

この SQL は GitHub のリポジトリを Snowflake に取り込み、以下を自動で作成します。

| 作成されるもの | 場所 |
|---|---|
| サンプル請求書 | ステージ `OCR_HANDSON_DB.INVOICE.INVOICE_STAGE` |
| ハンズオン用ノートブック | 共有ワークスペース `OCR_HANDSON_WS` |
| 確認用 Streamlit アプリ | `OCR_HANDSON_DB.INVOICE.INVOICE_OCR_VIEWER` |

### 2. ノートブックを実行する

1. Snowsight の **プロジェクト → ワークスペース** で `OCR_HANDSON_WS` を選択
2. `invoice_ocr_handson.ipynb` を開き、上のセルから順に実行

ステップ5では、ドロップダウンで請求書を切り替えて元の請求書と抽出結果を見比べられます。

### 3. （任意）Streamlit アプリで確認する

Snowsight の **プロジェクト → Streamlit → 請求書OCR 確認画面** から開けます。
（ノートブックのステップ4まで実行し、抽出結果のテーブルを作成しておく必要があります）

### コンテンツの更新を取り込む

リポジトリが更新された場合は、`ALTER GIT REPOSITORY OCR_HANDSON_DB.INVOICE.HANDSON_REPO FETCH;` を実行してから
デプロイ SQL を再実行してください。
`There is already a live version` と表示された場合は、ワークスペースに未公開の変更があります。
`ALTER WORKSPACE OCR_HANDSON_DB.INVOICE.OCR_HANDSON_WS ABORT;` で破棄してから再実行してください。

### 4. 後片付け

`setup/99_cleanup.sql` を実行すると、作成したデータベースとウェアハウスを削除します。

## 費用について

AI 関数は処理したページ数・トークン数に応じて AI クレジットを消費します。
本ハンズオン（4ファイル・各1ページ）での消費はごく少量ですが、最新の単価は以下を確認してください。

- [Snowflake AI pricing](https://docs.snowflake.com/en/user-guide/snowflake-cortex/pricing)
- [Cost considerations for Cortex AI Functions](https://docs.snowflake.com/en/user-guide/snowflake-cortex/aisql-cost)

## 参考

- [AI_EXTRACT](https://docs.snowflake.com/en/sql-reference/functions/ai_extract)
- [AI_PARSE_DOCUMENT](https://docs.snowflake.com/en/sql-reference/functions/ai_parse_document)

## 注意事項

`data/` 内の請求書はハンズオン用に作成した架空のものです。記載の会社名・住所・登録番号・口座・金額はすべて実在しません。
