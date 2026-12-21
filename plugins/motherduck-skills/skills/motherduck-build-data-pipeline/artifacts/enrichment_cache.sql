-- Decide which notes need enrichment without calling a model.
-- Inputs have one row per note. The extraction version identifies the prompt,
-- output schema and chosen model or label set. Bump it when any of them change.
WITH notes(note_id, revision) AS (
    VALUES ('unchanged', 1), ('edited', 2), ('new_spec', 1),
           ('retry', 1), ('new', 1), ('recovered', 1)
), current_inputs AS (
    SELECT note_id, revision, 'v2' AS extraction_version FROM notes
), attempts(note_id, revision, extraction_version, attempt, status, result) AS (
    VALUES ('unchanged', 1, 'v2', 1, 'ok', 'shipping'),
           ('edited',    1, 'v2', 1, 'ok', 'obsolete text'),
           ('new_spec',  1, 'v1', 1, 'ok', 'obsolete schema'),
           ('retry',     1, 'v2', 1, 'failed', NULL),
           ('deleted',   1, 'v2', 1, 'ok', 'removed note'),
           ('recovered', 1, 'v2', 1, 'failed', NULL),
           ('recovered', 1, 'v2', 2, 'ok', 'returns'),
           ('recovered', 1, 'v2', 3, 'ok', 'refund')
), successes AS (
    -- Attempt numbers are unique and increasing within each cache key.
    SELECT * FROM attempts
    WHERE status = 'ok'
    QUALIFY row_number() OVER (
        PARTITION BY note_id, revision, extraction_version ORDER BY attempt DESC
    ) = 1
)
SELECT i.*, s.note_id IS NULL AS needs_enrichment, s.result AS current_result
FROM current_inputs AS i
LEFT JOIN successes AS s USING (note_id, revision, extraction_version)
ORDER BY i.note_id;
