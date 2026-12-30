# Index format · 索引格式

[English](README.md) · [中文](README.zh-CN.md) · [releases.json](releases.json)

Schema 1. Each element in `works` represents one independently released work. 每条记录对应一部独立发行的作品。

| Fields · 字段 | Meaning · 含义 |
|---|---|
| id, en, zh | Stable identifier and navigation labels · 永久号和中英文导航名 |
| title, author, date, license | Zenodo title, author, publication date and license · 归档题名、作者、发布日期与许可 |
| version, version_doi, concept_doi | Edition, exact citation and all versions · 版次、版本 DOI 与作品 DOI |
| repository, release, tag, commit | Repository, release page, tag and tagged commit · 仓库、发行页、标签和标签对应的提交 |
| files[] | Original name, GitHub download URL, bytes, SHA-256 and MD5 · 原名、GitHub 下载地址、字节数与两项摘要 |

```sh
jq -r '.works[] | [.id, .version, .version_doi] | @tsv' releases.json
```

The [workflow](.github/workflows/sync.yml) checks GitHub daily. Unchanged releases reuse verified metadata. A change triggers a Zenodo metadata check for that work. On the 1st, 11th and 21st (UTC), the scheduled run also checks the Canon, TCA and CORE respectively. Manual runs can select one work for an extra check. Only changed files are fetched from GitHub. A failed check preserves the previous snapshot.

[同步任务](.github/workflows/sync.yml)每日核对 GitHub。未变化的发行记录复用已核元数据。有变化时只查对应作品的 Zenodo 元数据。每月 1、11、21 日（UTC）依次复核正典、定理库和 CORE，手动运行也可指定一库。仅从 GitHub 取变化的文件。遇到限流或核验失败时保留上次快照，后续再核。复现既有研究请固定索引提交号。
