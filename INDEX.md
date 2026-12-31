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

## Checks · 核验方式

The [workflow](.github/workflows/sync.yml) compares GitHub releases daily. Matching releases reuse the verified index. On days 1, 11 and 21 (UTC), it also checks the Canon, TCA and CORE respectively against DataCite. Manual single-work audits request the exact Zenodo version record once. A 403 or 429 triggers no retries. For unchanged releases, the audit can use the registered DOI pair and previously verified checksums if the live tag, commit, version and all asset fingerprints still match.

[同步任务](.github/workflows/sync.yml)每日比对 GitHub 正式发行记录。每月 1、11、21 日（UTC）分别通过 DataCite 复核正典、定理库和 CORE 的版本与作品 DOI。手动指定一库时额外查询一次 Zenodo 版本元数据。遇到 403 或 429 不重试。只有标签、提交、版本、DOI 与全部附件信息一致时，才可复用已验摘要。日志区分直接回读与复用。

## Publisher checklist · 新版发行

Before tagging, run the following from this repository using the saved public Zenodo API response and the new edition directory. The directory must contain the original files and SHA256SUMS. Commit the resulting zenodo.json in the edition directory before creating the tag. Keep it out of the release assets. Put the bold version, version DOI link and concept DOI link first in the release notes, in that order.

在独立仓库打标签前，从总仓库运行下列命令。输入已核验的 Zenodo 公开记录 JSON 及含原件和 SHA256SUMS 的新版目录。将生成的 zenodo.json 随该目录提交后再打标签，发行附件仍只放原件。发行说明开头依次列出加粗版次、版本 DOI 链接和作品 DOI 链接。

```sh
python3 -B make_receipt.py PUBLIC_RECORD.json /path/to/repository/editions/TAG
```

A new version must match both DataCite records and the tagged receipt or a direct Zenodo response. The workflow verifies changed files from GitHub against byte counts, MD5 and SHA-256. Missing evidence or a mismatch stops publication of the index. Reproduce an earlier analysis by pinning its commit.

新版必须通过 DataCite 双向关系和当前版本检查，并有该标签下的发行校验清单或直接取得的 Zenodo 公开元数据。仅从 GitHub 获取变化的附件，逐件核对字节数、MD5 与 SHA-256。证据不足或数据冲突时保留上次索引。复现研究时请固定提交号。
