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

The [workflow](.github/workflows/sync.yml) checks daily and on manual dispatch. It reads Zenodo metadata and GitHub releases. It verifies changed files from GitHub and updates the matrix, citations and JSON together. A failed check leaves the previous snapshot in place. Pin a commit when reproducing an earlier analysis.

[同步任务](.github/workflows/sync.yml)每日检查，也可在发布后手动触发。任务读取 Zenodo 元数据与 GitHub 正式发行记录，从 GitHub 核验变化的附件，统一更新矩阵、引文与 JSON。核验失败时保留上次快照。复现既有研究请固定索引提交号。
