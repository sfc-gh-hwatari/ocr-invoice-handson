-- =====================================================================
-- 請求書OCR ハンズオン：GitHub から 1 本で環境を作るデプロイ SQL
--
-- Snowsight のワークスペースで新しい SQL ファイルを作り、このファイルの内容を貼り付けて
-- 「すべて実行」してください。以下がすべて自動で作成されます。
--   ・ウェアハウス / データベース / スキーマ
--   ・GitHub リポジトリの取り込み（Git リポジトリクローン）
--   ・サンプル請求書のステージへのコピー
--   ・ハンズオン用ノートブック（共有ワークスペース OCR_HANDSON_WS 内）
--   ・Streamlit 確認アプリ
--
-- 必要な権限：ACCOUNTADMIN（API 統合の作成に必要）。
--   ACCOUNTADMIN を使えない場合は、管理者に「① API 統合」だけ先に作成・付与してもらってください。
-- =====================================================================

-- ---------------------------------------------------------------------
-- ① GitHub への接続を許可する API 統合（公開リポジトリなので認証情報は不要）
-- ---------------------------------------------------------------------
USE ROLE ACCOUNTADMIN;

CREATE API INTEGRATION IF NOT EXISTS OCR_HANDSON_GIT_INT
  API_PROVIDER = git_https_api
  API_ALLOWED_PREFIXES = ('https://github.com/hiroki-watari_snow/')
  ENABLED = TRUE;

GRANT USAGE ON INTEGRATION OCR_HANDSON_GIT_INT TO ROLE SYSADMIN;

-- （任意）アカウントのリージョンで AI モデルが未提供の場合はクロスリージョン推論を有効化
-- ALTER ACCOUNT SET CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION';

-- ---------------------------------------------------------------------
-- ② ウェアハウス・データベース・スキーマ
-- ---------------------------------------------------------------------
USE ROLE SYSADMIN;

CREATE WAREHOUSE IF NOT EXISTS OCR_HANDSON_WH
  WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60 AUTO_RESUME = TRUE;
USE WAREHOUSE OCR_HANDSON_WH;

CREATE DATABASE IF NOT EXISTS OCR_HANDSON_DB;
CREATE SCHEMA IF NOT EXISTS OCR_HANDSON_DB.INVOICE;
USE SCHEMA OCR_HANDSON_DB.INVOICE;

-- ---------------------------------------------------------------------
-- ③ GitHub リポジトリを Snowflake に取り込む
-- ---------------------------------------------------------------------
CREATE OR REPLACE GIT REPOSITORY HANDSON_REPO
  API_INTEGRATION = OCR_HANDSON_GIT_INT
  ORIGIN = 'https://github.com/hiroki-watari_snow/ocr-invoice-handson.git';

ALTER GIT REPOSITORY HANDSON_REPO FETCH;

-- ---------------------------------------------------------------------
-- ④ サンプル請求書をステージへコピー
--    AI 関数で読むステージはサーバーサイド暗号化 + ディレクトリテーブル有効が必要
-- ---------------------------------------------------------------------
CREATE STAGE IF NOT EXISTS INVOICE_STAGE
  ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE')
  DIRECTORY = (ENABLE = TRUE);

COPY FILES INTO @INVOICE_STAGE
  FROM @HANDSON_REPO/branches/main/data/;

ALTER STAGE INVOICE_STAGE REFRESH;

-- ---------------------------------------------------------------------
-- ⑤ ハンズオン用ノートブックを共有ワークスペースに配置
--    Snowsight の「プロジェクト → ワークスペース → OCR_HANDSON_WS」から開けます
-- ---------------------------------------------------------------------
CREATE WORKSPACE IF NOT EXISTS OCR_HANDSON_WS;

ALTER WORKSPACE OCR_HANDSON_WS ADD LIVE VERSION FROM LAST;

COPY FILES INTO 'snow://workspace/OCR_HANDSON_DB.INVOICE.OCR_HANDSON_WS/versions/live/'
  FROM @HANDSON_REPO/branches/main/notebooks/;

ALTER WORKSPACE OCR_HANDSON_WS COMMIT;

-- ---------------------------------------------------------------------
-- ⑥ Streamlit 確認アプリ（ノートブックのステップ4を実行後に利用できます）
--    Snowsight の「プロジェクト → Streamlit → 請求書OCR 確認画面」から開けます
-- ---------------------------------------------------------------------
CREATE OR REPLACE STREAMLIT INVOICE_OCR_VIEWER
  FROM '@OCR_HANDSON_DB.INVOICE.HANDSON_REPO/branches/main/streamlit/'
  MAIN_FILE = 'streamlit_app.py'
  QUERY_WAREHOUSE = OCR_HANDSON_WH
  TITLE = '請求書OCR 確認画面';

-- ---------------------------------------------------------------------
-- 確認：4 ファイルが表示されれば準備完了
-- ---------------------------------------------------------------------
SELECT RELATIVE_PATH, SIZE FROM DIRECTORY(@INVOICE_STAGE) ORDER BY 1;
