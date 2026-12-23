-- Snowflake version of the same dedupe.
-- QUALIFY filters on a window function result without a subquery.
-- I have not run this on Snowflake; it is the pattern I am practicing,
-- and src/dedupe_latest.py runs the equivalent logic in sqlite.

SELECT update_id, customer_id, email, city, updated_at
FROM customer_updates
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY customer_id
    ORDER BY updated_at DESC, update_id DESC
) = 1
ORDER BY customer_id;
