IF '$(Environment)' <> 'NA'
    BEGIN

    update dbo.metadata
    SET target_index=concat('serviceagents-', source)
    WHERE target_index is null;

    END;