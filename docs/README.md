# Documentation

Read the [v1.3.1 paper](../Ento_Linguistics_manuscript.pdf) ([release](https://github.com/docxology/ento_linguistics/releases/tag/v1.3.1), [DOI](https://doi.org/10.5281/zenodo.23287623)), the [v1.3.1 lecture](https://github.com/docxology/ento_linguistics/releases/download/v1.3.1/EntoLinguistics_v1.3.1_lecture.mp4), or choose a task below. Earlier publication identities remain in [verification](reference/verification.md). Commands in these guides run from the repository root.

Browse the [guide index](guides/README.md), [reference index](reference/README.md), or [research notes](research/README.md).

## Guides: complete a task

| Guide | Use it to |
| --- | --- |
| [Setup](guides/setup.md) | Install Python dependencies, NLTK data, and the PDF toolchain |
| [Analysis workflow](guides/workflow.md) | Reproduce stored corpus analyses, use recovery checkpoints, and render the paper |
| [Validation](guides/validation.md) | Test software behavior, inspect source custody, and verify figures/PDFs |
| [Development](guides/development.md) | Change methods safely and select relevant regression controls |
| [Portable PDF and HTML](guides/template-render.md) | Rebuild the complete paper from retained evidence with the pinned Template |
| [Agent integration](guides/agent-integration.md) | Run a small local terminology example |
| [Manuscript authoring](guides/authoring.md) | Edit sections, variables, citations, equations, and figures |

## Reference: understand the system

| Reference | Covers |
| --- | --- |
| [Maintenance backlog](reference/maintenance-backlog.md) | Tracked follow-up work and verification probes |
| [Architecture](reference/architecture.md) | Entry points, package responsibilities, and artifact flow |
| [Data lineage](reference/data-lineage.md) | Stored sources, exported results, figures, and manuscript bindings |
| [Reproducibility and interpretation](reference/reproducibility.md) | Computational definitions, sampling, custody, and research limits |
| [Verification and publication](reference/verification.md) | Recorded verification, authoritative receipts, and published PDF identity |

## Manuscript source

[manuscript/](manuscript/README.md) holds the canonical numbered Markdown sections, supplements, bibliography, configuration, and preamble. Its paths remain stable because the renderer uses them directly. [Methods](manuscript/03_methods.md), [corpus results](manuscript/04a_corpus_and_networks.md), and [domain findings](manuscript/04b_domain_findings.md) are useful starting points; numerical placeholders resolve in the built paper.

Documentation contains reusable instructions and definitions. Historical review narratives and speculative refactoring/testing plans have been removed; recorded execution and publication receipts remain in dated output folders. The [v1.3.1 verification](../output/review-v1.3.1-20261009/SUMMARY.md) records the corpus-custody patch and the [v1.3.0 verification](../output/review-v1.3.0-20261008/SUMMARY.md) the complexity and representation-sensitivity edition; [earlier baseline records](../output/review-20261006/) retain their historical scope. Read [verification](reference/verification.md) for how to use those records without treating an old run as a new one.

Return to the [repository overview](../README.md).

[v1.3.1 release](reference/release-v1.3.1.md) · [Archived v1.2.1 validation patch](reference/release-v1.2.1.md) · [Complexity scholarship](research/complexity-scholarship.md) · [Network-reading diagnostic](../research/network_reading/README.md).

## API reference

- [API reference](api/README.md) and [generated module index](api/index.md).
