# Preservation verification

Projects 1–13 and all project/task-linked records match the pre-run hashes. All 24 Project 14 task and annotation rows match the frozen export. All 75 original source artifact hashes remain intact. Human and AI export hashes reverified. No Label Studio writes, service restart, checkpoint/prediction/test-data modifications, GPU jobs or training.

Initial network-failed attempts are retained in attempt_missing_proxy_raw; required proxy routing was then restored without changing model or blinding. Successful raw outputs, schema validation and runtime model identity are preserved separately. Human export is mode 0400 and hash-sealed, not tamper-proof storage. AI exports are mode 0400 and hash-sealed.
