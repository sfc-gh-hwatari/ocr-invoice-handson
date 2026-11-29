-- =====================================================================
-- （任意）Streamlit in Snowflake アプリの作成
-- 1. streamlit/streamlit_app.py をステージにアップロード
--      Snowsight でステージ APP_STAGE を開き「ファイル」からアップロード、または
--      PUT file://streamlit/streamlit_app.py @OCR_HANDSON_DB.INVOICE.APP_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
-- 2. 下の CREATE STREAMLIT を実行し、Snowsight の「Streamlit」から開く
-- ※ Snowsight の「Streamlit」→「+ Streamlit アプリ」で作成し、コードを貼り付けても同じです
-- =====================================================================
USE ROLE SYSADMIN;
USE SCHEMA OCR_HANDSON_DB.INVOICE;

CREATE STAGE IF NOT EXISTS APP_STAGE DIRECTORY = (ENABLE = TRUE);

CREATE OR REPLACE STREAMLIT INVOICE_OCR_VIEWER
  FROM '@OCR_HANDSON_DB.INVOICE.APP_STAGE'
  MAIN_FILE = 'streamlit_app.py'
  QUERY_WAREHOUSE = OCR_HANDSON_WH
  TITLE = '請求書OCR 確認画面';
