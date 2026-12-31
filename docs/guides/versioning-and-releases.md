# Versioning and releases

Development software uses calendar versions `YYYY.MM.DD[.N]`. The current
development version is `2026.12.31`. Keep `pyproject.toml`, the editable
project in `uv.lock`, both package `__version__` values, `codemeta.json`,
the software version in `CITATION.cff` and the Unreleased changelog in sync.

The published paper remains [v1.3.1](https://doi.org/10.5281/zenodo.23287623).
Its date and DOI belong to the preferred paper citation in `CITATION.cff`.
The [published paper fields](../releases/v1.3.1/paper.yaml) and
[preprint metadata](../releases/v1.3.1/zenodo-preprint.json) preserve
the [tagged edition](https://github.com/docxology/ento_linguistics/tree/59a7c98589311be755f0f64f8518a6dbec1dd048).
The top-level PDF keeps its publication identity. The development
manuscript configuration marks the planned version as unreleased.
The root `.zenodo.json` describes software and links the preprint as a
separate work. No release date, new DOI, tag or deposit is implied.

Before release, regenerate derived docs and affected analyses, check
receipts, run tests and render the paper strictly. Review the exact
artifacts and their citation metadata, update the changelog and add
release notes under `docs/releases/`. Tag only with maintainer
authorization. Never move or delete tags or minted DOIs.
