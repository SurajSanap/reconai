-- Group first so duplicate keys cannot create a many-to-many join.
CREATE TEMP VIEW pairs AS
WITH a AS (
  SELECT event_id, count(*) AS n, min(amount)::DECIMAL(18,2) AS amount,
         min(category) AS category, min(occurred_at) AS occurred_at
  FROM src ANTI JOIN verified USING (event_id) WHERE event_id IS NOT NULL GROUP BY event_id
), b AS (
  SELECT event_id, count(*) AS n, min(amount)::DECIMAL(18,2) AS amount,
         min(category) AS category, min(occurred_at) AS occurred_at
  FROM tgt ANTI JOIN verified USING (event_id) WHERE event_id IS NOT NULL GROUP BY event_id
)
SELECT event_id, coalesce(a.n,0) AS left_n, coalesce(b.n,0) AS right_n,
       a.amount AS old_amount, b.amount AS new_amount,
       a.category AS old_category, b.category AS new_category,
       a.occurred_at AS old_time, b.occurred_at AS new_time
FROM a FULL OUTER JOIN b USING (event_id);

CREATE TEMP TABLE findings AS
SELECT event_id, diff.kind, diff.field, diff.before_value, diff.after_value
FROM pairs, LATERAL (
  VALUES
    (CASE WHEN left_n=0 THEN 'extra' WHEN right_n=0 THEN 'missing' END,
     'event_id', left_n::VARCHAR, right_n::VARCHAR),
    (CASE WHEN left_n>1 OR right_n>1 THEN 'duplicate' END,
     'event_id', left_n::VARCHAR, right_n::VARCHAR),
    (CASE WHEN left_n=1 AND right_n=1 AND old_amount IS NULL AND new_amount IS NULL
          THEN 'required'
          WHEN left_n=1 AND right_n=1 AND
       ((old_amount IS NULL) <> (new_amount IS NULL)
        OR abs(old_amount::DECIMAL(20,2)-new_amount::DECIMAL(20,2)) > (SELECT tolerance FROM rules)) THEN 'changed' END,
     'amount', old_amount::VARCHAR, new_amount::VARCHAR),
    (CASE WHEN left_n=1 AND right_n=1 AND old_category IS NULL AND new_category IS NULL
          THEN 'required'
          WHEN left_n=1 AND right_n=1 AND old_category IS DISTINCT FROM new_category
          THEN 'changed' END, 'category',old_category,new_category),
    (CASE WHEN left_n=1 AND right_n=1 AND old_time IS NULL AND new_time IS NULL
          THEN 'required'
          WHEN left_n=1 AND right_n=1 AND old_time IS DISTINCT FROM new_time
          THEN 'changed' END, 'occurred_at',old_time,new_time)
) diff(kind, field, before_value, after_value)
WHERE diff.kind IS NOT NULL AND (
  diff.field='event_id' OR
  (diff.kind='required' AND diff.field IN (SELECT name FROM required_fields)) OR
  (diff.kind='changed' AND diff.field IN (SELECT name FROM compared_fields))
);
