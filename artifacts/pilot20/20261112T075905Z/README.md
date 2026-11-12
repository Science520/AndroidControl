# 首批 20 任务：原始标注与完整备份

采集时间：2026-11-12T15:59:05.101129+08:00。
这是项目 1、task 1–20 的原始服务器保存内容，不是 approved 导出，不代表独立审核通过。

- `native_tasks.json`：完整原生任务、annotation、原生 draft 与 prediction 字段。
- `annotations.native.jsonl`：20 个原始 annotation，保留原始 result，不修正文字/框点/状态。
- `drafts.native.jsonl`：3 份另行保存的原生草稿，不静默合并进 annotation。
- `task_index.json` / `media/images/`：episode/step、ID、hash 以及 20 张原始 PNG 副本。
- `frozen_checkpoint/`：此次完整 checkpoint；`audited_checkpoint_20261111/` 为先前审计冻结版本。
- `publication_manifest.json`：来源、数量、文件 hash、备份标识与恢复验证。

当前 annotation 状态：{'submitted': 17, 'rejected': 1, 'draft': 2}。未执行自动批准或 export-approved。
source_manifest 覆盖本地已导入来源；本目录只直接提供这 20 个任务的截图，完整来源在下面的备份中。
原数据来源、CC BY 4.0 署名与代码许可参见仓库 docs/upstream_references.md。

## 完整备份下载和恢复

完整数据库、素材、原始 TFRecord 样本、manifest、项目映射、历史 checkpoint、导出及审计报告，
均保存在 [GitHub Release](https://github.com/Science520/AndroidControl/releases/tag/pilot20-backup-20261112T075905Z) 的 `androidcontrol-full-backup-20261112T075905Z.tar.gz.gpg` 附件。
压缩加密后 494.0 MiB，SHA256 见本目录 SHA256SUMS。
采用 GnuPG AES256 加密，解密口令单独留在原机器的 backups/decryption_keys，未上传到仓库或 Release。
这样保留原始数据库及完整恢复能力，避免把密码、API key、登录会话明文上传。
已实际解密读取全部备份文件并与原备份 manifest 的 1302 项 hash 核对一致。

在有 GnuPG 的机器上，下载附件，使用单独保存的本地口令文件：

```sh
umask 077
shasum -a 256 -c SHA256SUMS
gpg --batch --pinentry-mode loopback --passphrase-file /path/to/local/passphrase --output restored-backup.tar.gz --decrypt androidcontrol-full-backup-20261112T075905Z.tar.gz.gpg
mkdir restored-backup
tar -xzf restored-backup.tar.gz -C restored-backup
ac-annotate restore --backup restored-backup/backup-20261112T075905.556629Z-8f03a7 --destination /path/to/empty-runtime
```

启动恢复后的服务前选择空闲 loopback 端口，bootstrap-project 重新登记素材路径，详见根 README 的恢复章节。
解密后目录含账号/数据库，请保持本地权限限制。不要把口令文件提交或与加密文件一起公开。
