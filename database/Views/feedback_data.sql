CREATE VIEW [dbo].[feedback_data]
AS
  WITH
    responses
    AS
    (
      SELECT
        ch.id,
        ch.session_id,
        ch.user_id,
        ch.channel_id,
        msg.text,
        msg.id AS response_id,
        msg.role,
        msg.created,
        ROW_NUMBER() OVER (PARTITION BY ch.session_id ORDER BY msg.created) AS response_number
      FROM [dbo].[chat_history] ch
		CROSS APPLY OPENJSON(
			CASE WHEN ch.[history] = '' THEN '{}' ELSE ch.history END, '$.messages'
		) WITH (
			role NVARCHAR(50),
			text NVARCHAR(MAX),
			created FLOAT,
			id UNIQUEIDENTIFIER
		) AS msg
    )
  SELECT
    cf.id,
    cf.session_id,
    cf.user_id,
    cf.feedback,
    cf.reason,
    cf.comments,
    cf.created_at,
    q.text AS question,
    r.text AS response
  FROM [dbo].[chat_feedback] cf
    INNER JOIN responses r
    ON cf.session_id = r.session_id
      AND cf.response_id = r.response_id
    LEFT JOIN responses q
    ON cf.session_id = q.session_id
      AND q.response_number = r.response_number - 1
;
