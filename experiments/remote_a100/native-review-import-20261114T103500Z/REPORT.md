# Development review import verified

Project **7**: http://127.0.0.1:8081/projects/7/data/

Exactly ten tasks imported. Task data and instruction strings match the supplied package exactly. All ten images were fetched through the authenticated existing remote local-file serving endpoint and matched SHA256. The supplied XML is unchanged and server-accepted; schema_validation.json records controls and limitations. No annotation, draft, prediction or source-action label was prefilled. Browser visual interaction was not tested; API, server-parsed configuration, instruction binding and served image content were verified.

See task_source_mapping.json, image_hash_verification.json, schema_validation.json and REVIEW_INSTRUCTIONS.md. The supplied schema permits drawing one target but does not enforce the count; approved submissions must contain exactly one, checked after export. Rejected/needs_context may contain none.

SQLite online backup was integrity-checked before creation, with original ownership/mode retained inside private/ (0700). Backup receipt contains path and SHA256. Projects 1–6, their tasks and annotations have identical database-content fingerprints before and after. Original screenshots/package files remain unchanged. No service restart, GPU job, inference, or training was performed. Existing ac_prepare:review_service remains the persistent service.
