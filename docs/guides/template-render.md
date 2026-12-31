# Render the canonical paper with Template

The project renderer remains the research publication build. The pinned
[Template renderer](https://github.com/docxology/template/tree/87704feae0a4490ef7dad9c931d268e8c30273c2)
provides a separate PDF and HTML build from the 16 canonical sections.
The paper metadata, variable snapshot, network report, plot registry, extension receipts
and all 20 plots come from the same
[v1.3.1 commit](https://github.com/docxology/ento_linguistics/tree/59a7c98589311be755f0f64f8518a6dbec1dd048).
The adapter checks each plot and the network report against the pinned
registry or receipt, resolves the manuscript
variables, and translates the existing LaTeX figures, tables and equations
into portable Pandoc Markdown. The generated edition is distinct from
the published PDF. Its title metadata retains the project concept DOI and
omits the release-specific DOI.

The working caption for Figure 16 corrects an editorial error in the
[archived supplement](https://github.com/docxology/ento_linguistics/blob/59a7c98589311be755f0f64f8518a6dbec1dd048/docs/manuscript/S02_supplemental_results.md).
Both editions analyzed 6,997 of 7,073 stored PMC records. The title filter
excluded 76 editorial notices or retracted items. The caption now draws
all three counts from each edition’s own data. This correction leaves the
archived PDF, plot values and analysis unchanged. See the
[PMC data lineage](../reference/data-lineage.md).

The generated roster in `output/manuscript/` supplies both rendering and
validation. It uses Template's section order, with supplements after the
main sections. The separate `docs/manuscript/resolved/` pages describe a
different computation. For example, the retained snapshot reports 998,645
processed tokens and 11,700 candidate terms. The resolved abstract reports
998,647 and 11,698. Use the project renderer for the current analysis.
Mixing these inputs can change the meaning of the figures. For example,
the retained full-text ANOVA reports *F* = 7.7409 and Figure 16 shows 7.74.
The current analysis reports 7.7571 and its plot shows 7.76.

The adapter records the exact display strings in `output/manuscript-values.json`.
It supplies numeric values to Template's evidence registry through
`output/manuscript-metrics.json`. A reported inequality retains its direction
and bound. `output/manuscript-sources.json` lists the release commit and
the SHA-256 of each Git blob read by the adapter. The
[archived paper metadata](../releases/v1.3.1/paper.yaml) lists the concept
DOI and the DOI assigned to the original paper separately. This reader does not
verify the current scientific analysis.

Install Git, uv, Python 3.14 or later, Pandoc with matching pandoc-crossref,
XeLaTeX, BibTeX, and Poppler. Run the following from a committed code
checkout containing the v1.3.1 commit and its objects. A shallow clone
may need the release tag fetched first. The sparse worktree keeps the
reader separate from archival paths. Do not include `output/` in the
sparse selection. The adapter refuses an existing output directory.

```bash
set -e
source_checkout="$(pwd -P)"
git cat-file -e 59a7c98589311be755f0f64f8518a6dbec1dd048^{commit}
scratch="$(mktemp -d)"
renderer="$scratch/template"
project="$renderer/projects/working/ento_linguistics"

git clone https://github.com/docxology/template.git "$renderer"
git -C "$renderer" checkout --detach 87704feae0a4490ef7dad9c931d268e8c30273c2
mkdir -p "$renderer/projects/working"
git -C "$source_checkout" worktree add --no-checkout --detach "$project" HEAD
git -C "$project" sparse-checkout set --no-cone \
  '/*' '!/*/' '!/Ento_Linguistics_manuscript.pdf' '/docs/' '/scripts/' '/src/' '/research/'
git -C "$project" read-tree -mu HEAD
cd "$renderer"
uv sync --locked
uv run --no-sync python "$project/scripts/_prepare_template_manuscript.py"
uv run --no-sync python scripts/pipeline/stage_03_render.py \
  --skip-manuscript-hydration --project working/ento_linguistics
uv run --no-sync python scripts/pipeline/stage_04_validate.py \
  --project working/ento_linguistics
printf '%s\n' "$project/output"
```

Read `output/pdf/ento_linguistics_combined.pdf`, `output/web/index.html`,
and the validation and provenance files under `output/reports/`.
The commands use retained analysis. They do not run acquisition or rerun
the full corpus and network calculations. To exercise only the local
terminology and text-analysis tests, use the locked Python environment
and the [English NLTK resources](setup.md) from the project checkout.

```bash
uv run --locked --extra dev pytest tests/test_text_analysis.py tests/test_term_extraction.py
```
