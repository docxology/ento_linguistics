"""Prepare Template Markdown from the canonical paper and retained v1.3.1 evidence."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/manuscript"
OUTPUT = ROOT / "output"
EDITION = "59a7c98589311be755f0f64f8518a6dbec1dd048"  # v1.3.1
REVIEW = OUTPUT / "review-v1.3.1-20261009/variables-v1.3.1-candidate.json"
NETWORK = OUTPUT / "extensions/network_reading"
FIGURE = re.compile(
    r"\\begin\{figure\}\[[^\]]*\]\s*\\centering\s*"
    r"\\includegraphics\[[^\]]*\]\{\.\./output/([^}]+)\}\s*"
    r"\\caption\{(.+?)\}\s*\\label\{([^}]+)\}\s*\\end\{figure\}",
    re.DOTALL,
)
TOKEN = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
TABLE = re.compile(r"\\begin\{table\}.*?\\end\{table\}", re.DOTALL)
EQUATION = re.compile(
    r"\\begin\{equation\}\\label\{([^}]+)\}\s*(.*?)\s*\\end\{equation\}",
    re.DOTALL,
)


# Keep cross-references in display captions. Give these figures an independent
# description because the registry supplies plain text to the accessible writers.
FIGURE_ALT = {
    "fig:terminology_network": (
        "Term co-occurrence network with node area scaled by frequency and color "
        "by primary domain. A companion bar chart ranks the ten strongest term "
        "pairs by shared document count."
    ),
    "fig:domain_overlap": (
        "Heatmap of vocabulary overlap across domains. Each cell gives shared terms "
        "as a percentage of the smaller vocabulary, with 100 percent on the diagonal."
    ),
    "fig:domain_patterns_grid": (
        "Panels compare the shares of single words, multi-word phrases, compounds "
        "with hyphens or underscores, and terms containing digits across domain vocabularies."
    ),
    "fig:concept_hierarchy": (
        "Six concept categories are ranked by summed vocabulary overlap in the left "
        "panel. The right panel plots that score against each category's term count."
    ),
}


def portable_figure_record(filename: str, label: str, caption: str, digest: str) -> dict:
    """Keep the authored caption and figure digest beside the plain-text description."""
    return {
        "filename": filename,
        "label": label,
        "caption": caption,
        "alt_text": FIGURE_ALT.get(label, caption),
        "metadata": {"sha256": digest},
    }


def verify_hash(data: bytes, expected: str, path: Path) -> None:
    """Reject a plot or network report that differs from the retained receipt."""
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Retained artifact did not match its receipt: {path}")


def retained_bytes(path: Path, inventory: dict[str, str]) -> bytes:
    """Read a pinned Git blob, independent of the checkout's current analysis."""
    relative = path.relative_to(ROOT).as_posix()
    data = subprocess.check_output(
        ["git", "--no-replace-objects", "cat-file", "blob", f"{EDITION}:{relative}"], cwd=ROOT
    )
    inventory[relative] = hashlib.sha256(data).hexdigest()
    return data


def retained_variables(inventory: dict[str, str]) -> dict[str, str]:
    """Bind the variable snapshot and network report to the same paper revision."""
    values = json.loads(retained_bytes(REVIEW, inventory))
    report = NETWORK / "network_reading.json"
    receipt = json.loads(retained_bytes(NETWORK / "receipt.json", inventory))
    data = retained_bytes(report, inventory)
    verify_hash(data, receipt["outputs"][report.name], report)
    reading = json.loads(data)
    base, strict = [
        next(row for row in reading["cells"] if row["terms"] == 100 and row["threshold_documents"] == threshold)
        for threshold in (1, 20)
    ]
    values.update(
        NETREAD_CELLS=str(len(reading["cells"])),
        NETREAD_DOCUMENTS=str(reading["documents"]),
        NETREAD_BASE_DENSITY=f"{base['density']:.4f}",
        NETREAD_THRESHOLD20_EDGES=str(strict["edges"]),
        NETREAD_THRESHOLD20_DENSITY=f"{strict['density']:.4f}",
    )
    return values


def convert_table(match: re.Match[str]) -> str:
    source = match[0]
    columns = [
        re.split(r"(?<!\\)&", line.strip()[:-2])
        for line in source.splitlines()
        if line.strip().endswith(r"\\")
    ]
    width = len(columns[0])
    if any(len(row) != width for row in columns):
        raise ValueError("Inconsistent column counts in the source table")
    rows = [
        "| " + " | ".join(re.sub(r"\\textbf\{([^{}]+)\}", r"**\1**", cell.strip()) for cell in row) + " |"
        for row in columns
    ]
    rows.insert(1, "| " + " | ".join(["---"] * width) + " |")
    caption, label = re.search(
        r"\\caption\{(.+?)\}\s*\\label\{tab:([^}]+)\}", source, re.DOTALL
    ).groups()
    return "\n".join(rows) + f"\n\n: {caption} {{#tbl:{label}}}"


def numeric_evidence(values: dict[str, str]) -> dict:
    """Expose retained numeric tokens to Template without rounding the displayed text."""
    metrics = {}
    for key, value in values.items():
        if re.fullmatch(r"-?[0-9]+", value):
            metrics[key] = int(value)
        elif re.fullmatch(r"-?[0-9]+\.[0-9]+", value):
            metrics[key] = float(value)
        elif match := re.fullmatch(r"([<>])([0-9]+\.[0-9]+)", value):
            # A reporting bound is not a point estimate.
            metrics[key] = {"relation": match[1], "bound": float(match[2])}
    return metrics


def portable_config(config: str, retained: str) -> str:
    """Use the tagged paper identity and bind validation to the generated roster."""
    current = yaml.safe_load(config)
    edition = yaml.safe_load(retained)
    current.pop("files", None)
    current["paper"] = edition["paper"]
    current["paper"]["date"] = f"Template reproduction from retained v{edition['paper']['version']} evidence"
    current["publication"] = {"doi": edition["publication"]["doi"]}
    markers = "# Project-resolved config\n# Generated manuscript ordering\n"
    return markers + yaml.safe_dump(current, sort_keys=False, allow_unicode=True)


def prepare() -> None:
    if OUTPUT.exists():
        raise FileExistsError("Use a clean sparse worktree without output/.")
    inventory: dict[str, str] = {}
    values = retained_variables(inventory)
    native_registry = json.loads(retained_bytes(OUTPUT / "figures/figure_registry.json", inventory))
    sections = {}
    figures = {}
    portable_registry = {}
    used_values = {}

    def fill(match: re.Match[str]) -> str:
        key = match[1]
        value = values[key]
        used_values[key] = value
        return value

    def figure(match: re.Match[str]) -> str:
        relative, caption, label = match.groups()
        path = OUTPUT / relative
        if path.parent == OUTPUT / "figures":
            digest = next(
                entry["metadata"]["sha256"] for entry in native_registry.values()
                if entry["filename"] == path.name
            )
        else:
            receipt = json.loads(retained_bytes(path.parent / "receipt.json", inventory))
            digest = receipt["outputs"][path.name]
        data = retained_bytes(path, inventory)
        verify_hash(data, digest, path)
        figures[path.name] = data
        portable_registry[label] = portable_figure_record(path.name, label, caption, digest)
        return f"![{caption}](../figures/{path.name}){{#{label} width=85%}}"

    for path in sorted(SOURCE.glob("*.md")):
        if not re.fullmatch(r"(?:\d\d|S\d\d)[a-z]?_.+\.md", path.name):
            continue
        # A comma without a space makes F(5,350) look like one thousands-grouped number.
        source = path.read_text(encoding="utf-8").replace("{{ANOVA_DF1}},{{ANOVA_DF2}}", "{{ANOVA_DF1}}, {{ANOVA_DF2}}")
        text = TOKEN.sub(fill, source)
        text = FIGURE.sub(figure, text)
        if r"\begin{figure}" in text:
            raise ValueError(f"Unconverted figure in {path.name}")
        text = TABLE.sub(convert_table, text)
        text = EQUATION.sub(lambda m: f"$$\n{m[2]}\n$$ {{#{m[1]}}}", text)
        text = re.sub(
            r"\\citep?\{([^}]+)\}", lambda m: "[" + "; ".join("@" + key.strip() for key in m[1].split(",")) + "]",
            text,
        )
        text = re.sub(r"\\citet\{([^}]+)\}", r"@\1", text)
        text = re.sub(r"((?:[Ff]igures?|[Tt]ables?) )\\ref\{(?:fig:|tab:)([^}]+)\}", lambda m: (
            f"[@{'fig' if m[1].lower().startswith('fig') else 'tbl'}:{m[2]}]"
        ), text)
        text = re.sub(r"\\ref\{tab:([^}]+)\}", r"[@tbl:\1]", text)
        text = re.sub(r"\\ref\{fig:([^}]+)\}", r"[@fig:\1]", text)
        text = re.sub(r"Eq\.~\\ref\{eq:([^}]+)\}", r"[@eq:\1]", text)
        # Keep existing prose prefixes and range punctuation around bare numbers.
        text = re.sub(r"\\ref\{eq:([^}]+)\}", r"[-@eq:\1]", text)
        text = re.sub(r"\\ref\{sec:([^}]+)\}", r"[\1](#sec:\1)", text)
        sections[path.name] = text

    destination = OUTPUT / "manuscript"
    registry_path = OUTPUT / "figures/figure_registry.json"
    retained = retained_bytes(SOURCE / "config.yaml", inventory).decode("utf-8")
    OUTPUT.mkdir()
    destination.mkdir()
    registry_path.parent.mkdir()
    for name, text in sections.items():
        (destination / name).write_text(text, encoding="utf-8")
    for name in ("preamble.md", "references.bib"):
        shutil.copyfile(SOURCE / name, destination / name)
    config = (SOURCE / "config.yaml").read_text(encoding="utf-8")
    (destination / "config.yaml").write_text(portable_config(config, retained), encoding="utf-8")
    for name, data in figures.items():
        (registry_path.parent / name).write_bytes(data)
    sources = {"commit": EDITION, "sha256": inventory}
    (OUTPUT / "manuscript-sources.json").write_text(json.dumps(sources, indent=2) + "\n", encoding="utf-8")
    registry_path.write_text(json.dumps(portable_registry, indent=2) + "\n", encoding="utf-8")
    (OUTPUT / "manuscript-values.json").write_text(json.dumps(used_values, indent=2) + "\n")
    (OUTPUT / "manuscript-metrics.json").write_text(json.dumps(numeric_evidence(used_values), indent=2) + "\n")
    print(f"Prepared {len(sections)} sections, {len(used_values)} variables and {len(figures)} figures.")


if __name__ == "__main__":
    prepare()
