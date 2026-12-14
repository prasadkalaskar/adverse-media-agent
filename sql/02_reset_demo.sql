-- Make the five alerts look new again before a demo. Then restart the app (it caches the data at startup).

UPDATE am_hackathon.data.am_alerts SET status = 'PENDING_INVESTIGATION';

-- Optional: remove earlier demo decisions and runs.
-- DELETE FROM am_hackathon.agent.decisions;
-- DELETE FROM am_hackathon.agent.search_log;
-- DELETE FROM am_hackathon.agent.investigations;
