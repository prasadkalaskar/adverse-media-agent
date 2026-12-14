-- Run once after creating the Databricks App (README step 6).
-- Replace <sp-id> with the app's service principal ID (a UUID, shown on the app page). Keep the backticks.

GRANT USE CATALOG ON CATALOG am_hackathon TO `<sp-id>`;
GRANT USE SCHEMA, SELECT ON SCHEMA am_hackathon.data TO `<sp-id>`;
GRANT MODIFY ON TABLE am_hackathon.data.am_alerts TO `<sp-id>`;
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA am_hackathon.agent TO `<sp-id>`;
