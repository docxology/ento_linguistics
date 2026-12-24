"""Behavioral tests for src/pipeline/rendering.py pure logic.

Covers TeX post-processing (natbib/hypersetup patching), frontmatter and
title-page emission, {{KEY}} corpus-variable substitution, and corpus
variable loading from real files on disk (tmp_path). Subprocess-invoking
build paths are intentionally not covered here.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline.rendering import (
    CANONICAL_MANUSCRIPT_SECTIONS,
    _apply_corpus_vars,
    _build_frontmatter,
    _canonical_section_paths,
    _load_corpus_vars,
    _load_extension_vars,
    _postprocess_combined_tex,
    _write_title_page_tex,
    build_pdf,
)

# ═══════════════════════════════════════════════════════════════════════
#  _postprocess_combined_tex
# ═══════════════════════════════════════════════════════════════════════


class TestPostprocessCombinedTex:
    """natbib option and hidelinks patching on real files."""

    def test_natbib_options_replaced(self, tmp_path: Path):
        tex = tmp_path / "combined.tex"
        tex.write_text("\\usepackage[]{natbib}\n\\begin{document}\n", encoding="utf-8")

        _postprocess_combined_tex(tex)

        text = tex.read_text(encoding="utf-8")
        assert "\\usepackage[round,comma,sort&compress]{natbib}" in text
        assert "\\usepackage[]{natbib}" not in text

    def test_hidelinks_inline_replaced(self, tmp_path: Path):
        tex = tmp_path / "combined.tex"
        tex.write_text(
            "\\hypersetup{pdfborder={0 0 0}, hidelinks, pdfpagenumberstyle=Alphadecimal}",
            encoding="utf-8",
        )

        _postprocess_combined_tex(tex)

        text = tex.read_text(encoding="utf-8")
        assert "hidelinks" not in text
        assert "colorlinks=true" in text
        assert "linkcolor=red" in text
        assert "citecolor=red" in text

    def test_hidelinks_replaced_inside_multiline_block(self, tmp_path: Path):
        tex = tmp_path / "combined.tex"
        tex.write_text("\\hypersetup{\n  hidelinks,\n  pdfborder={0 0 0},\n}", encoding="utf-8")

        _postprocess_combined_tex(tex)

        text = tex.read_text(encoding="utf-8")
        assert "hidelinks" not in text
        # The inline option-list replacement is applied wherever "hidelinks,"
        # occurs, including inside a multi-line \\hypersetup block.
        assert "colorlinks=true,linkcolor=red,urlcolor=red,citecolor=red" in text

    def test_no_hidelinks_leaves_text_untouched(self, tmp_path: Path):
        tex = tmp_path / "combined.tex"
        original = "\\usepackage{hyperref}\n\\begin{document}\nHello\n"
        tex.write_text(original, encoding="utf-8")

        _postprocess_combined_tex(tex)

        assert tex.read_text(encoding="utf-8") == original


# ═══════════════════════════════════════════════════════════════════════
#  _build_frontmatter / _write_title_page_tex
# ═══════════════════════════════════════════════════════════════════════


@pytest.fixture
def config_file(tmp_path: Path) -> Path:
    """A realistic config.yaml with paper, authors, publication metadata."""
    config = tmp_path / "config.yaml"
    config.write_text(
        "paper:\n"
        "  title: 'Ento-Linguistics: A Study'\n"
        "  subtitle: 'Language of Social Insects'\n"
        "  date: January 1, 2026\n"
        "authors:\n"
        "  - name: Jane Doe\n"
        "    affiliation: University of Somewhere\n"
        "    email: jane@example.edu\n"
        "    orcid: 0000-0002-0000-0000\n"
        "  - name: John Smith & Co\n"
        "    affiliation: Institute 100%\n"
        "  - name: ''\n"
        "    affiliation: skipped, no name\n"
        "publication:\n"
        "  doi: 10.1234/ento.2026\n"
        "keywords:\n"
        "  - entomology\n"
        "  - sociolinguistics\n",
        encoding="utf-8",
    )
    return config


class TestBuildFrontmatter:
    """Frontmatter YAML emission and title-page generation."""

    def test_returns_yaml_frontmatter(self, config_file: Path, tmp_path: Path):
        out_dir = tmp_path / "pdf"
        out_dir.mkdir()

        frontmatter = _build_frontmatter(config_file, out_dir)

        assert frontmatter.startswith("---\n")
        assert frontmatter.rstrip().endswith("---")
        assert "title: 'Ento-Linguistics: A Study'" in frontmatter
        assert "subtitle: Language of Social Insects" in frontmatter
        assert "date: January 1, 2026" in frontmatter
        assert "Jane Doe" in frontmatter

    def test_writes_title_page_tex(self, config_file: Path, tmp_path: Path):
        out_dir = tmp_path / "pdf"
        out_dir.mkdir()

        _build_frontmatter(config_file, out_dir)

        tex = (out_dir / "_title_page.tex").read_text(encoding="utf-8")
        assert "\\renewcommand{\\maketitle}" in tex
        assert "\\textbf{Jane Doe}" in tex
        assert "University of Somewhere" in tex
        assert "jane@example.edu" in tex
        assert "ORCID:~0000-0002-0000-0000" in tex
        # DOI block
        assert "\\href{https://doi.org/10.1234/ento.2026}{10.1234/ento.2026}" in tex
        # PDF metadata synced from config
        assert "pdfauthor={Jane Doe and John Smith & Co}" in tex
        assert "pdfkeywords={entomology, sociolinguistics}" in tex

    def test_tex_special_chars_escaped(self, config_file: Path, tmp_path: Path):
        out_dir = tmp_path / "pdf"
        out_dir.mkdir()

        _build_frontmatter(config_file, out_dir)

        tex = (out_dir / "_title_page.tex").read_text(encoding="utf-8")
        # "&" in name and "%" in affiliation must be escaped
        assert "\\textbf{John Smith \\& Co}" in tex
        assert "Institute 100\\%" in tex
        # Raw unescaped specials must not survive inside author boxes
        assert "\\textbf{John Smith & Co}" not in tex

    def test_default_date_when_missing(self, tmp_path: Path):
        config = tmp_path / "config.yaml"
        config.write_text("paper:\n  title: No Date Paper\n", encoding="utf-8")
        out_dir = tmp_path / "pdf"
        out_dir.mkdir()

        frontmatter = _build_frontmatter(config, out_dir)

        assert "title: No Date Paper" in frontmatter
        # A date was auto-generated (non-empty date line in the YAML)
        assert "date: " in frontmatter


class TestWriteTitlePageTex:
    """Direct title-page emission edge cases."""

    def test_no_authors_emits_empty_author_block(self, tmp_path: Path):
        out_dir = tmp_path / "pdf"
        out_dir.mkdir()

        _write_title_page_tex(out_dir, [], "10.1/xyz", "May 2026", "T", [], ["k"])

        tex = (out_dir / "_title_page.tex").read_text(encoding="utf-8")
        assert "pdfauthor={" + "}" in tex  # empty pdfauthor
        assert "\\href{https://doi.org/10.1/xyz}{10.1/xyz}" in tex

    def test_no_doi_omits_doi_line(self, tmp_path: Path):
        out_dir = tmp_path / "pdf"
        out_dir.mkdir()

        _write_title_page_tex(out_dir, [{"name": "A"}], "", "May 2026", "T", ["A"], [])

        tex = (out_dir / "_title_page.tex").read_text(encoding="utf-8")
        assert "doi.org" not in tex
        assert "pdfkeywords={" + "}" in tex


# ═══════════════════════════════════════════════════════════════════════
#  _apply_corpus_vars
# ═══════════════════════════════════════════════════════════════════════


class TestApplyCorpusVars:
    """{{KEY}} substitution behavior."""

    def test_substitutes_known_keys(self):
        content = "The corpus holds {{CORPUS_PUBLICATIONS}} abstracts (TTR {{CORPUS_TTR}})."
        result = _apply_corpus_vars(content, {"CORPUS_PUBLICATIONS": "370", "CORPUS_TTR": "0.1456"})

        assert result == "The corpus holds 370 abstracts (TTR 0.1456)."

    def test_unknown_keys_left_in_place(self):
        content = "Known {{KNOWN}} and unknown {{MYSTERY_KEY}}."
        result = _apply_corpus_vars(content, {"KNOWN": "yes"})

        assert "{{KNOWN}}" not in result
        assert "{{MYSTERY_KEY}}" in result

    def test_strict_mode_raises_on_remaining(self):
        with pytest.raises(SystemExit):
            _apply_corpus_vars("Dangling {{UNRESOLVED_VAR}}.", {}, strict=True)

    def test_strict_mode_passes_when_all_substituted(self):
        result = _apply_corpus_vars("All {{A}} {{B}} filled.", {"A": "1", "B": "2"}, strict=True)
        assert result == "All 1 2 filled."


# ═══════════════════════════════════════════════════════════════════════
#  _load_corpus_vars
# ═══════════════════════════════════════════════════════════════════════


def _make_project(tmp_path: Path, *, with_stats=True, with_terms=True, with_domains=True, with_concepts=True) -> Path:
    """Materialize a fake project tree with real corpus/statistics JSON files."""
    (tmp_path / "data" / "corpus").mkdir(parents=True)
    (tmp_path / "output" / "data").mkdir(parents=True)

    abstracts = [f"Abstract text number {i} about ants and queens." for i in range(3)]
    (tmp_path / "data" / "corpus" / "abstracts.json").write_text(json.dumps(abstracts))

    if with_stats:
        stats = {
            "total_tokens": 48787,
            "unique_tokens": 7105,
            "type_token_ratio": 0.1456,
            "most_common_tokens": [["ants", 950], ["colony", 800], ["queen-", 640]],
        }
        (tmp_path / "output" / "data" / "corpus_statistics.json").write_text(json.dumps(stats))

    if with_terms:
        terms = {
            "queen-mating": {
                "lemma": "queen-mating",
                "domains": ["sex_and_reproduction"],
                "frequency": 12,
                "confidence": 0.99,
                "n_contexts": 12,
            },
            "worker-laid": {
                "lemma": "worker-laid",
                "domains": ["sex_and_reproduction", "power_and_labor"],
                "frequency": 7,
                "confidence": 0.95,
                "n_contexts": 7,
            },
        }
        (tmp_path / "output" / "data" / "extracted_terms.json").write_text(json.dumps(terms))

    if with_domains:
        domains = {
            "sex_and_reproduction": {
                "term_count": 64,
                "total_frequency": 605,
                "bridging_term_count": 26,
                "semantic_entropy": 0.2458,
                "anthropomorphic_proportion": 0.0175,
                "high_entropy_count": 1,
                "high_entropy_pct": 1.8,
            },
            "power_and_labor": {
                "term_count": 63,
                "total_frequency": 905,
                "bridging_term_count": 43,
                "semantic_entropy": 0.5,
                "anthropomorphic_proportion": 0.02,
                "high_entropy_count": 2,
                "high_entropy_pct": 3.2,
            },
        }
        (tmp_path / "output" / "data" / "domain_statistics.json").write_text(json.dumps(domains))

    if with_concepts:
        concepts = {
            "n_concepts": 6,
            "n_relationships": 9,
            "network_nodes": 894,
            "network_edges": 1200,
            "network_clustering": 0.3142,
            "network_avg_degree": 2.68,
            "concepts": {
                "Reproduction": {
                    "description": "d",
                    "n_terms": 30,
                    "domains": ["sex_and_reproduction"],
                    "confidence": 0.9,
                },
                "Labor": {"description": "d", "n_terms": 25, "domains": ["power_and_labor"], "confidence": 0.9},
            },
        }
        (tmp_path / "output" / "data" / "concept_map_summary.json").write_text(json.dumps(concepts))

    return tmp_path


class TestLoadCorpusVars:
    """Corpus template-variable loading from real JSON files."""

    def test_loads_all_sources(self, tmp_path: Path):
        root = _make_project(tmp_path)

        vars_ = _load_corpus_vars(root)

        # Publication count from raw corpus
        assert vars_["CORPUS_PUBLICATIONS"] == "3"
        # Token statistics
        assert vars_["CORPUS_TOTAL_TOKENS"] == "48787"
        assert vars_["CORPUS_UNIQUE_TOKENS"] == "7105"
        assert vars_["CORPUS_TTR"] == "0.1456"
        # Top terms (1-indexed)
        assert vars_["CORPUS_TOP_TERM_1"] == "ants"
        assert vars_["CORPUS_TOP_FREQ_1"] == "950"
        assert vars_["CORPUS_TOP_TERM_3"] == "queen-"
        # Per-term slugs from corpus stats
        assert vars_["TERM_FREQ_ANTS"] == "950"
        assert vars_["TERM_FREQ_QUEEN_"] == "640"
        # Extracted terms: corpus-level slug not overwritten; extracted-only added
        assert vars_["EXTRACTED_TERM_FREQ_QUEEN_MATING"] == "12"
        assert vars_["EXTRACTED_TERM_FREQ_WORKER_LAID"] == "7"
        assert vars_["TERM_FREQ_QUEEN_MATING"] == "12"  # not in corpus top tokens
        assert vars_["TERM_FREQ_WORKER_LAID"] == "7"
        anthro = 0.0175
        assert vars_["DOMAIN_SEX_AND_REPRODUCTION_ANTHROPOMORPHIC_PROPORTION"] == f"{anthro:.3f}"
        assert vars_["DOMAIN_SEX_AND_REPRODUCTION_ANTHROPOMORPHIC_PROPORTION_PCT"] == f"{anthro * 100:.1f}"
        assert vars_["DOMAIN_POWER_AND_LABOR_HIGH_ENTROPY_PCT"] == "3.2"
        # Domain statistics (basic)
        assert vars_["DOMAIN_SEX_AND_REPRODUCTION_TERMS"] == "64"
        assert vars_["DOMAIN_POWER_AND_LABOR_FREQ"] == "905"
        assert vars_["DOMAIN_POWER_AND_LABOR_BRIDGING"] == "43"
        # Domain extended stats
        assert vars_["DOMAIN_SEX_AND_REPRODUCTION_ENTROPY"] == "0.25"
        assert vars_["DOMAIN_SEX_AND_REPRODUCTION_ANTHROPOMORPHIC_PROPORTION"] == f"{0.0175:.3f}"
        assert vars_["DOMAIN_SEX_AND_REPRODUCTION_ANTHROPOMORPHIC_PROPORTION_PCT"] == f"{0.0175 * 100:.1f}"
        # Corpus-level entropy: weighted by term counts (64*0.2458 + 63*0.5) / 127
        expected_entropy = (64 * 0.2458 + 63 * 0.5) / 127
        assert vars_["CORPUS_OVERALL_ENTROPY"] == f"{expected_entropy:.2f}"
        expected_high = 100 * (1 + 2) / 127
        assert vars_["CORPUS_OVERALL_HIGH_ENTROPY_PCT"] == f"{expected_high:.1f}"
        # Drift: 1 of 2 domain-assigned terms spans multiple domains
        assert vars_["CORPUS_DRIFT_PERCENTAGE"] == "50.0"
        # Concept map / network stats
        assert vars_["CORPUS_CONCEPT_COUNT"] == "6"
        assert vars_["CORPUS_RELATIONSHIP_COUNT"] == "9"
        assert vars_["NETWORK_NODES"] == "894"
        assert vars_["NETWORK_EDGES"] == "1200"
        assert vars_["NETWORK_CLUSTERING"] == "0.3142"
        assert vars_["NETWORK_AVG_DEGREE"] == "2.68"
        assert vars_["CONCEPT_REPRODUCTION_TERMS"] == "30"
        assert vars_["CONCEPT_LABOR_TERMS"] == "25"

    def test_missing_abstracts_file_yields_na(self, tmp_path: Path):
        root = _make_project(tmp_path)
        (root / "data" / "corpus" / "abstracts.json").unlink()

        vars_ = _load_corpus_vars(root)

        assert vars_["CORPUS_PUBLICATIONS"] == "N/A"

    def test_missing_stats_files_yield_na(self, tmp_path: Path):
        root = _make_project(tmp_path, with_stats=False, with_terms=False, with_domains=False, with_concepts=False)

        vars_ = _load_corpus_vars(root)

        assert vars_["CORPUS_TOTAL_TOKENS"] == "N/A"
        assert vars_["CORPUS_UNIQUE_TOKENS"] == "N/A"
        assert vars_["CORPUS_TTR"] == "0.000"
        assert vars_["CORPUS_CANDIDATE_TERMS"] == "N/A"
        assert vars_["CORPUS_DOMAIN_TERMS"] == "N/A"
        assert vars_["CORPUS_CONCEPT_COUNT"] == "N/A"
        assert vars_["NETWORK_CLUSTERING"] == "N/A"
        # Drift has no source and no domain stats → N/A
        assert vars_["CORPUS_DRIFT_PERCENTAGE"] == "N/A"

    def test_missing_extracted_terms_leaves_drift_unavailable(self, tmp_path: Path):
        root = _make_project(tmp_path)
        # Drift is derived from extracted_terms.json; without it, drift is N/A
        (root / "output" / "data" / "extracted_terms.json").unlink()

        vars_ = _load_corpus_vars(root)

        assert vars_["CORPUS_DRIFT_PERCENTAGE"] == "N/A"

    def test_non_numeric_network_stats_pass_through(self, tmp_path: Path):
        root = _make_project(tmp_path)
        concepts = json.loads((root / "output" / "data" / "concept_map_summary.json").read_text())
        concepts["network_clustering"] = "N/A"
        concepts["network_avg_degree"] = "N/A"
        (root / "output" / "data" / "concept_map_summary.json").write_text(json.dumps(concepts))

        vars_ = _load_corpus_vars(root)

        assert vars_["NETWORK_CLUSTERING"] == "N/A"
        assert vars_["NETWORK_AVG_DEGREE"] == "N/A"


def test_rendered_entropy_counts_match_valid_estimates(tmp_path, capsys):
    root = _make_project(tmp_path)
    path = root / "output/data/domain_statistics.json"
    domains = json.loads(path.read_text())
    for entry in domains.values():
        entry["entropy_valid_terms"] = 2
    path.write_text(json.dumps(domains))
    path = root / "output/data/corpus_statistics.json"
    stats = json.loads(path.read_text())
    stats.update(n_documents=2, stored_documents=3, excluded_unreconciled=1)
    path.write_text(json.dumps(stats))
    variables = _load_corpus_vars(root)
    assert variables["DOMAIN_POWER_AND_LABOR_N_TERMS"] == "2"
    assert variables["CORPUS_OVERALL_N_TERMS"] == "4"
    assert variables["CORPUS_PUBLICATIONS"] == "2"
    assert "Publications=2" in capsys.readouterr().out


def _write_extension_report(path: Path, *, seeds: list[int], samples: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "documents": 7540,
                "vocabulary": ["ant", "colony", "queen"],
                "protocol": {"samples_per_chain": samples, "burn_sweeps": 10, "spacing_sweeps": 1, "seeds": seeds},
                "metrics": {
                    "edges": {
                        "observed": 4232,
                        "null_mean": 4519.59,
                        "null_q025": 4486.0,
                        "null_q975": 4558.0,
                        "rhat": 1.001153,
                    },
                    "clustering": {
                        "observed": 0.894841,
                        "null_mean": 0.932318,
                        "null_q025": 0.928068,
                        "null_q975": 0.937206,
                        "rhat": 0.999139,
                    },
                },
            }
        )
    )


def test_extension_vars_format_both_protocols(tmp_path):
    base = tmp_path / "output/extensions/network_robustness"
    _write_extension_report(base / "network_robustness.json", seeds=[42, 43, 44], samples=200)
    _write_extension_report(base / "sensitivity/network_robustness.json", seeds=[52, 53, 54], samples=100)
    variables = _load_extension_vars(tmp_path)
    assert variables["NULLNET_DRAWS"] == "600"
    assert variables["NULLNET_SENS_DRAWS"] == "300"
    assert variables["NULLNET_TERMS"] == "3"
    assert variables["NULLNET_EDGES_NULL_MEAN"] == "4519.6"
    assert variables["NULLNET_EDGES_Q025"] == "4486"
    assert variables["NULLNET_CLUSTERING_OBSERVED"] == "0.895"
    assert variables["NULLNET_CLUSTERING_Q975"] == "0.937"
    assert variables["NULLNET_EDGES_RHAT"] == "1.001"


def test_missing_extension_report_leaves_placeholders_for_strict_failure(tmp_path):
    assert _load_extension_vars(tmp_path) == {}
    with pytest.raises(SystemExit):
        _apply_corpus_vars("{{NULLNET_EDGES_OBSERVED}}", _load_extension_vars(tmp_path), strict=True)


def test_generation_defers_exactly_the_extension_namespace(tmp_path):
    from core.manuscript_variables import RENDER_STAGE_PREFIXES

    base = tmp_path / "output/extensions/network_robustness"
    _write_extension_report(base / "network_robustness.json", seeds=[42], samples=2)
    _write_extension_report(base / "sensitivity/network_robustness.json", seeds=[52], samples=2)
    keys = _load_extension_vars(tmp_path)
    assert keys and all(key.startswith(RENDER_STAGE_PREFIXES) for key in keys)
    assert not any(key.startswith(RENDER_STAGE_PREFIXES) for key in ("CORPUS_PUBLICATIONS", "NETWORK_CLUSTERING"))


def test_large_integers_are_grouped_for_print():
    rendered = _apply_corpus_vars(
        "{{A}} tokens in {{B}} records ({{C}}), p {{D}}",
        {"A": "44507505", "B": "7540", "C": "10552", "D": "0.0278"},
    )
    assert rendered == "44,507,505 tokens in 7540 records (10,552), p 0.0278"


def test_grouped_counts_survive_real_pandoc_conversion(tmp_path):
    """Grouping must remain punctuation rather than visible escaped braces."""
    import subprocess

    content = _apply_corpus_vars(
        "Count {{COUNT}}. Mathematical count ${{COUNT}}$.",
        {"COUNT": "29224"},
    )
    source = tmp_path / "counts.md"
    source.write_text(content, encoding="utf-8")
    result = subprocess.run(
        ["pandoc", str(source), "--from=markdown+raw_tex", "--to=latex"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Count 29,224." in result.stdout
    assert r"\{" not in result.stdout and r"\}" not in result.stdout


# ═══════════════════════════════════════════════════════════════════════
#  Canonical manuscript section validation
# ═══════════════════════════════════════════════════════════════════════


def _write_canonical_sections(directory: Path, *, omit: str | None = None) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name in CANONICAL_MANUSCRIPT_SECTIONS:
        if name == omit:
            continue
        (directory / name).write_text("# Section\n", encoding="utf-8")


def test_canonical_section_paths_preserve_declared_order(tmp_path: Path):
    _write_canonical_sections(tmp_path)
    paths = _canonical_section_paths(tmp_path)
    assert [Path(path).name for path in paths] == list(CANONICAL_MANUSCRIPT_SECTIONS)


def test_canonical_section_paths_reject_missing_section(tmp_path: Path):
    _write_canonical_sections(tmp_path, omit="03_methods.md")
    with pytest.raises(FileNotFoundError, match="03_methods.md"):
        _canonical_section_paths(tmp_path)


def test_build_pdf_rejects_missing_section_before_rendering(tmp_path: Path, monkeypatch):
    import pipeline.rendering as rendering

    project_root = tmp_path / "project"
    module_dir = project_root / "src" / "pipeline"
    module_dir.mkdir(parents=True)
    module_file = module_dir / "rendering.py"
    module_file.write_text("# stand-in module path\n", encoding="utf-8")
    _write_canonical_sections(project_root / "docs" / "manuscript", omit="05_discussion.md")
    monkeypatch.setattr(rendering, "__file__", str(module_file))

    with pytest.raises(FileNotFoundError, match="05_discussion.md"):
        build_pdf()

    assert not (project_root / "output" / "pdf" / "temp_combined.md").exists()
