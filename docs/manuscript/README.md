# Manuscript source

[Documentation](../README.md) → Manuscript

This directory is the canonical source for [Ento-Linguistics v1.3.1](../../Ento_Linguistics_manuscript.pdf). The Markdown retains computational placeholders; the built PDF resolves them from verified core and extension exports. The v1.3.0 edition added a graphical abstract, vocabulary/threshold sensitivity methods and source-checked Complexity / Complex Systems framing; v1.3.1 regenerates every value after a second exact-text abstract reconciliation and the exclusion of PMC correction and retraction notices.

[The v1.3.1 release](https://github.com/docxology/ento_linguistics/releases/tag/v1.3.1) and [DOI 10.5281/zenodo.23287623](https://doi.org/10.5281/zenodo.23287623) identify the current paper. [The v1.3.0 release](https://github.com/docxology/ento_linguistics/releases/tag/v1.3.0) keeps the earlier paper and its matched lecture; the [v1.2.1 DOI](https://doi.org/10.5281/zenodo.23215452) retains the earlier archived paper and media identity.

## Reading map

| Part | Sections |
| --- | --- |
| Research question | [Abstract](01_abstract.md), [introduction](02_introduction.md) |
| Methods | [Main methods](03_methods.md), [text and extraction](S01a_text_and_extraction.md), [statistical infrastructure](S01b_analysis_infrastructure.md) |
| Results | [Corpus and networks](04a_corpus_and_networks.md), [domain findings](04b_domain_findings.md), [supplemental results](S02_supplemental_results.md) |
| Interpretation | [Discussion](05_discussion.md), [conclusion](06_conclusion.md), [related work](07_related_work.md) |
| Proposed extensions | [Theoretical extensions](S03a_theoretical_extensions.md), [case studies and validation agenda](S03b_case_studies.md) |
| Supporting material | [Acknowledgments](08_acknowledgments.md), [glossary](98_symbols_glossary.md), [references](99_references.md) |

The renderer orders main sections, supplements, glossary, then bibliography. README.md and AGENTS.md are documentation, not paper sections.

## Build and edit

Follow [manuscript authoring](../guides/authoring.md) for variables, captions, equations, and citations. The active configuration is [config.yaml](config.yaml); [references.bib](references.bib) supplies the bibliography. The [styling guide](render/README.md) describes the standalone LaTeX preamble.

From the repository root, after valid core and network-reading generation:

~~~bash
uv run python scripts/_render_pdf_override.py --strict-templates
~~~

The output is output/pdf/ento_linguistics_combined.pdf. The renderer validates the analysis receipt before resolving placeholders and requires successful toolchain execution. Inspect the final PDF before replacing the published top-level copy.

[Data lineage](../reference/data-lineage.md) traces values to exports. [Reproducibility](../reference/reproducibility.md) distinguishes measured proxies, bounded analyses, proposed theory, and unperformed human validation. [Verification and publication](../reference/verification.md) identifies the published revision.

The [portable build guide](../guides/template-render.md) renders the same
canonical sections and supplements to PDF and HTML with the pinned
Template. It uses retained results and figures from the reviewed edition.

## Resolved standard-check copies

The `resolved/` directory holds placeholder-free copies of the paper sections produced with `core.manuscript_variables.build_variable_map()` and the retained extension artifacts under `output/extensions/` (plus the NETREAD values from `scripts/_prepare_template_manuscript.py`). `config.yaml` `files:` lists these resolved copies for the docxology public-repository standard check; the root section files remain the canonical placeholder templates.
