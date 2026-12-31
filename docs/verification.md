# Verification — ento_linguistics

Follow [setup](guides/setup.md) to install the locked development environment
and pinned NLTK data. Run these checks from the repository root before pushing.

```bash
uv lock --check --offline
uv run --frozen --no-sync python scripts/verify.py
```

For a quick check of package and citation changes, run the focused tests.

```bash
uv run --frozen --no-sync python -m pytest -q tests/test_package_imports.py tests/test_version_consistency.py
```

| Surface | What to verify |
| --- | --- |
| Local gate | [Receipt checks and tests](guides/validation.md) pass with at least 90% combined statement/branch coverage. |
| Development software | The [project version](../pyproject.toml) uses `YYYY.MM.DD[.N]`. Both package versions, CodeMeta, the top-level [citation version](../CITATION.cff), software deposit metadata and the planned changelog entry agree. The editable package in [uv.lock](../uv.lock) uses numeric segments, so `2027.01.03` becomes `2027.1.3`. |
| Published paper | The preferred citation in `CITATION.cff` keeps [v1.3.1](releases/v1.3.1/paper.yaml), dated 2026-10-10, with DOI `10.5281/zenodo.23287623`. Preserve this identity when [updating the software version](guides/versioning-and-releases.md). |
| Manuscript | The [draft configuration](manuscript/config.yaml) tracks the unreleased software version. [Hosted validation](../.github/workflows/manuscript-validation.yml) checks the listed resolved sections and the Markdown render hashes. |
| Documentation | Check local links in changed pages and confirm that the documented commands match their entry points. |

Run tests and regeneration sequentially. Follow the [validation guide](guides/validation.md)
when changing results, figures or manuscript claims, and record the commands
and their output. Review the [repository standard](repository-standard.md)
and wait for required pull request checks to pass.
