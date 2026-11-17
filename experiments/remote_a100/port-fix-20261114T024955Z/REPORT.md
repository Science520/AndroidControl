# Remote Label Studio forwarded-origin fix

Server-side fix and preservation checks passed on 2026-11-14. Actual Mac Chrome/VS Code end-to-end verification remains outside this remote session.

## Root cause

Label Studio 1.23.2 read `LABEL_STUDIO_HOST=http://127.0.0.1:8080`. Its installed base template injects that value into `APP_SETTINGS.hostname`; its frontend bundle constructs `gateway: ${window.APP_SETTINGS.hostname}/api` and Data Manager's `/api/dm` gateway from it. CSS/JS/image asset URLs also use the configured host. Through Mac port 8081, these absolute port-8080 URLs hit the independent Mac service, explaining its five-project list and authentication errors. Project 6 was present in the remote database throughout.

The supported public host setting is now `LABEL_STUDIO_HOST=http://127.0.0.1:8081`. The internal bind and local automation API URL remain `http://127.0.0.1:8080`. No proxy headers, CORS, allowed-host, CSRF, cookie, authentication or database settings were relaxed. [Official host/port documentation](https://labelstud.io/guide/start.html) agrees with the installed source behavior.

## Changes

- `src/androidcontrol_annotation/service.py`: respect an explicit LABEL_STUDIO_HOST rather than overwriting it with cfg.url. Internal bind and API calls still use cfg.url.
- `experiments/remote_a100/scripts/start_review.sh`: explicitly export browser origin http://127.0.0.1:8081 for future remote starts.
- `tests/test_service_public_host.py`: two synthetic tests passed, covering the default host and forwarded public host while asserting unchanged listener, data paths and arguments.
- Added remote-only diagnostic/backup/restart/validation scripts under `experiments/remote_a100/port_fix_scripts/`, plus this incident's evidence. No virtual-environment files were modified.

Old remote PID: **118656**. New remote PID: **8888**. Verified UID 19128, command and virtual environment unchanged. SIGTERM was sent only to the old verified PID. The old dedicated service pane exited; a new `ac_prepare:review_service` pane was added. The `clinical` pane/PID 75311 and `ac_prepare` shell pane/PID 118652 are unchanged. No other process was signaled.

The listener is still **remote 127.0.0.1:8080**. The intended/user-reported VS Code mapping remains **Mac 127.0.0.1:8081 → remote 127.0.0.1:8080**. No forwarding configuration was changed. Mac 127.0.0.1:8080 and reported Mac PID 52214 were not accessed, inspected or signaled; this remote session cannot independently confirm that Mac PID's current state.

## Backup and data preservation

Original database: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3`

Original size: 3686400 bytes. Original SHA256 before backup: `1d0c896b446eed315fa2b5d4bb59dc9719fdda8166a1b34b378c62844bbe6f9f`.

Consistent SQLite backup: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/port-fix-20261114T024955Z/private/label_studio.sqlite3.backup`

Backup SHA256: `d5020ef9c33a1ff2c34e4c243928cbe34ab89323480d026eaacdcbc015b506b4`

SQLite backup API used a read-only source connection. Backup integrity: OK. Database ownership UID/GID 19128 and mode 0644 were retained; backup resides inside an owner-only directory (0700). Full original launch/environment and auxiliary credential/secret files are saved privately with mode 0600. They are not printed in logs or this report.

Read-only migration preflight found **zero pending migrations**, and the original account already existed. No migration, initialization, replacement database, replacement project, credential reset, or annotation submission was performed. Database inode, path and permissions remain unchanged. Every table's row-content/schema digest matched the backup immediately after restart. After authenticated validation, only `htx_user.last_login` and/or `last_activity` changed through normal login/activity handling; actual changed fields: ['last_login']. All other table digests, credentials and signing-secret bytes matched.

## Existing projects

| ID | Exact title | Tasks | Submitted annotations |
|---:|---|---:|---:|
| 1 | AndroidControl · protocol_pilot | 20 | 20 |
| 2 | TEST ONLY · synthetic_demo · initial | 1 | 1 |
| 3 | TEST ONLY · synthetic_demo · legacy review | 1 | 1 |
| 4 | AndroidControl · 来源浏览（只读参考） | 11 | 0 |
| 5 | AndroidControl · pilot 草稿人工确认 · c9d94beb9761 | 4 | 4 |
| 6 | AndroidControl · pilot self_review · 672b328bdf52 | 20 | 0 |

Project 6's original 20 tasks and saved predictions are intact. It had zero submitted review annotations before the fix and still has zero; none were fabricated or lost. All historical annotation tables/drafts and audit records are unchanged.

## Validation

- Remote listener and `/health`: verified; health HTTP 200.
- Normal login with existing credentials, valid CSRF token, Origin/Referer/Host for 127.0.0.1:8081: HTTP 302 success.
- `/api/current-user/whoami`: HTTP 200 using both token and normal session authentication.
- `/api/projects?page_size=10`: HTTP 200 using both authentication methods; all six original projects returned.
- `/api/projects/6` and task API: HTTP 200.
- `/projects/6/data/`: session-authenticated HTTP 200; `APP_SETTINGS.hostname` is http://127.0.0.1:8081, emitted API base is http://127.0.0.1:8081/api, and all absolute localhost asset URLs use 8081. No http://127.0.0.1:8080 URL remains in that page.
- All 20 original screenshot responses: HTTP 200 and matching source SHA256.
- SQLite integrity after validation: OK.
- Security settings remain unchanged. No authentication bypass, CSRF disablement or user/project recreation occurred.

Tests used direct remote HTTP transport with the same Host/Origin/Referer that the forwarded browser sends. They were not observations of the Mac's actual browser network panel or forwarding socket.

## Open the review UI

Open **http://127.0.0.1:8081/projects/6/data/** on the Mac, keeping the existing VS Code port forward. Use a separate Chrome profile or an Incognito window for this remote session and sign in with the existing remote account. Both services use localhost, and the remote settings use ordinary `sessionid`/`csrftoken` cookies, which are not isolated by port; a separate browser profile avoids reusing another instance's cookies without changing either instance's authentication settings. Do not clear or alter the Mac application's database or account.

The remaining check is in Mac Chrome: requests to `/api/current-user/whoami` and `/api/projects?page_size=10` should use 8081 and return 200 after remote login. I cannot independently assert this Mac-side check is complete.

Persistent remote service: `tmux attach -t ac_prepare:review_service` (detach with Ctrl-b, d).

Current service log: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/port-fix-20261114T024955Z/logs/service.log`
Restart log: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/port-fix-20261114T024955Z/logs/restart.log`
Validation evidence: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/port-fix-20261114T024955Z/validation.json`

The private launch snapshot can reproduce the exact original environment if needed; never print or share it. Future normal remote starts should use the updated `scripts/start_review.sh` so the browser-facing origin remains 8081.
