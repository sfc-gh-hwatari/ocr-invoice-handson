# 請求書OCR ハンズオン（Snowflake Cortex AI）

運送会社から株式会社トーハンに届く **運送料の請求書**（4社分・架空）を題材に、
Snowflake の `AI_EXTRACT` 関数で必要な情報だけを抽出し、本当に正しく抽出できているかを確認するハンズオンです。

- 取引先名・請求日・金額などのヘッダー項目の抽出
- 表形式の明細（内容・数量・単位・単価・金額）の抽出
- 元の請求書と抽出結果を並べて目視確認し、金額の検算で抽出の正しさを確認

## リポジトリ構成

```
.
├── data/                         # サンプル請求書（すべて架空）
│   ├── invoice_01_minato_kyuso.pdf        みなと急送（従量制・中継料）
│   ├── invoice_02_aozora_unyu.pdf         青空運輸（軒建）
│   ├── invoice_03_hokuto_butsuryu.pdf     北斗物流（CVS早朝便・従量制）
│   └── invoice_04_sakura_kansen.pdf       さくら幹線輸送（幹線）
├── setup/
│   ├── 00_deploy_from_github.sql # ★これ1本で環境一式を作成（推奨）
│   ├── 01_setup.sql              # （手動で構築する場合）DB・ステージ等の作成
│   ├── 02_streamlit_app.sql      # （手動で構築する場合）Streamlit アプリ作成
│   └── 99_cleanup.sql            # 後片付け
├── notebooks/
│   └── invoice_ocr_handson.ipynb # ハンズオン本体（Snowflake Notebook）
├── streamlit/
│   └── streamlit_app.py          # 承認アプリ（Streamlit in Snowflake、score / citation を利用）
└── scripts/
    └── generate_invoices.py      # サンプル請求書の生成スクリプト（再生成したい場合のみ）
```

## 前提条件

- Snowflake アカウントと `ACCOUNTADMIN` ロール（GitHub 連携用の API 統合の作成に必要。以降は `SYSADMIN` で作成）
- Cortex AI 関数 `AI_EXTRACT` が利用できること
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
| 承認用 Streamlit アプリ | `OCR_HANDSON_DB.INVOICE.INVOICE_OCR_VIEWER` |

### 2. ノートブックを実行する

1. Snowsight の **プロジェクト → ワークスペース** で `OCR_HANDSON_WS` を選択
2. `invoice_ocr_handson.ipynb` を開き、上のセルから順に実行

ステップ5では、ドロップダウンで請求書を切り替えて元の請求書と抽出結果を見比べられます。

### 3. Streamlit 承認アプリで担当者が承認する

Snowsight の **プロジェクト → Streamlit → 請求書OCR 承認アプリ** から開きます（ノートブックとは独立して使えます）。

1. サイドバーの **「未抽出の請求書を抽出する」** を押すと、`AI_EXTRACT` を `scores => TRUE, citation => TRUE` 付きで実行します
2. 請求書を選ぶと、左に元の請求書（抽出元の位置を枠で表示）、右に項目ごとの抽出値とスコアが表示されます
   - スコアが基準値（サイドバーで変更、初期値 0.90）未満の項目は「🔴 要確認」、請求書上の枠も赤になります
   - 「位置を表示する項目」で選んだ項目は青い太枠で表示されます
3. 値が間違っていればその場で修正し、**承認** または **差し戻し** を押します
4. 結果は `INVOICE_APPROVAL` テーブルに、修正後の値・修正した項目・承認者・日時と一緒に保存されます

> citation（抽出元の位置）はプレビュー機能で、クロスリージョン推論（`CORTEX_ENABLED_CROSS_REGION`）の有効化が必要です。
> 明細表の score と citation は、行やセルごとではなく表全体に対して 1 つ返されます。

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

## 注意事項

`data/` 内の請求書はハンズオン用に作成した架空のものです。記載の会社名・住所・登録番号・口座・金額はすべて実在しません。
