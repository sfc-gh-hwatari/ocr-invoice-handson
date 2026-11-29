-- =====================================================================
-- OCR 請求書ハンズオン：環境セットアップ
-- 必要なロール：データベース作成権限を持つロール（例：SYSADMIN）
-- =====================================================================
USE ROLE SYSADMIN;

CREATE WAREHOUSE IF NOT EXISTS OCR_HANDSON_WH
  WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60 AUTO_RESUME = TRUE;

CREATE DATABASE IF NOT EXISTS OCR_HANDSON_DB;
CREATE SCHEMA IF NOT EXISTS OCR_HANDSON_DB.INVOICE;
USE SCHEMA OCR_HANDSON_DB.INVOICE;

-- AI関数で読み込むファイルはサーバーサイド暗号化 + ディレクトリテーブル有効が必要
CREATE STAGE IF NOT EXISTS INVOICE_STAGE
  ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE')
  DIRECTORY = (ENABLE = TRUE);

-- （任意）アカウントのリージョンでモデルが未提供の場合はクロスリージョン推論を有効化
-- USE ROLE ACCOUNTADMIN;
-- ALTER ACCOUNT SET CORTEX_ENABLED_CROSS_REGION = 'ANY_REGION';

-- ---------------------------------------------------------------------
-- ファイルのアップロード
--   方法1：Snowsight → データ → OCR_HANDSON_DB.INVOICE.INVOICE_STAGE →「ファイル」からドラッグ&ドロップ
--   方法2：Snowflake CLI
--     snow stage copy "data/*" @OCR_HANDSON_DB.INVOICE.INVOICE_STAGE --overwrite
-- アップロード後にディレクトリテーブルを更新
-- ---------------------------------------------------------------------
ALTER STAGE INVOICE_STAGE REFRESH;
SELECT RELATIVE_PATH, SIZE FROM DIRECTORY(@INVOICE_STAGE);
