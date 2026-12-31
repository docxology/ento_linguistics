"""Era orchestration and atomic recovery for the complete BHL analysis."""

from __future__ import annotations

import hashlib
import json
import logging
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import BinaryIO, TypeAlias

from core.provenance import analysis_signature, records_sha256

JsonValue: TypeAlias = str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
JsonObject: TypeAlias = dict[str, JsonValue]
logger = logging.getLogger(__name__)


class _ShardSnapshot:
    """Ordered private copy of one shard scan, indexed by document and era."""

    def __init__(self, data_dir: Path, store: BinaryIO) -> None:
        from data.bhl_corpus import read_shard, shard_paths

        self._store = store
        self._rows: list[tuple[JsonValue, int, int, bytes]] = []
        for path in shard_paths(data_dir):
            for record in read_shard(path):
                raw = json.dumps(record, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
                self._rows.append((record.get("era"), store.tell(), len(raw), hashlib.sha256(raw).digest()))
                store.write(raw)

    def __len__(self) -> int:
        return len(self._rows)

    def __iter__(self) -> Iterator[JsonObject]:
        return self.records()

    def records(self, era: str | None = None) -> Iterator[JsonObject]:
        """Replay stored order, refusing missing or damaged snapshot bytes."""
        for label, offset, length, digest in self._rows:
            if era is None or era == label:
                self._store.seek(offset)
                raw = self._store.read(length)
                if hashlib.sha256(raw).digest() != digest:
                    raise ValueError("BHL snapshot content changed")
                yield json.loads(raw)


@contextmanager
def _open_snapshot(data_dir: Path) -> Iterator[_ShardSnapshot]:
    """Keep one corpus revision on private temporary storage for the full build."""
    with tempfile.TemporaryFile() as store:
        yield _ShardSnapshot(data_dir, store)


def _consume_ordered(rows: list[JsonObject]) -> Iterator[JsonObject]:
    """Yield a private list in source order, releasing each raw record as it is cleaned."""
    rows.reverse()
    while rows:
        yield rows.pop()


def _reject_nonfinite(value: str) -> None:
    raise ValueError(f"Nonfinite checkpoint value: {value}")


def _load_checkpoint(path: Path, fingerprint: str) -> JsonObject | None:
    """Read a completed matching era; fail on corrupt matching evidence."""
    if not path.exists():
        return None
    payload = json.loads(path.read_text(), parse_constant=_reject_nonfinite)
    if not isinstance(payload, dict):
        raise ValueError(f"Invalid checkpoint object: {path.name}")
    if payload.get("schema") != 1 or payload.get("fingerprint") != fingerprint:
        return None
    result = payload.get("result")
    if (
        not isinstance(result, dict)
        or set(result) != {"era", "terms", "skipped"}
        or payload.get("result_sha256") != records_sha256([result])
    ):
        raise ValueError(f"BHL checkpoint content changed: {path.name}")
    return result


def _save_checkpoint(path: Path, fingerprint: str, result: JsonObject) -> None:
    """Publish a completed era atomically; partial computations are never saved."""
    payload = {"schema": 1, "fingerprint": fingerprint, "result": result, "result_sha256": records_sha256([result])}
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
    temporary.replace(path)


def build_artifact(
    data_dir: Path,
    records: list[JsonObject] | _ShardSnapshot | None = None,
    checkpoint_dir: Path | None = None,
) -> JsonObject:
    """Build the era-stratified artifact dict for the BHL corpus.

    Per era, ``analyze_era_stack`` adds the ``extraction`` /
    ``entropy`` / ``framing`` sections; degenerate eras omit those
    sections and record the omission in the artifact-level
    ``skipped`` list.  The ``terms_per_10k``/``domains_per_10k``/
    ``terms`` sections are unchanged (backward compatible).

    Args:
        data_dir: Corpus directory with ``bhl_shard_*.json`` files.
        records: Pre-loaded records (loaded from ``data_dir`` when
            ``None``).
        checkpoint_dir: Optional local recovery directory. Completed era results
            bind ordered inputs, implementation/resources and development bounds.

    Returns:
        Artifact dict: ``{"layer": "bhl_historical", "generated",
        "source", "eras", "terms", "skipped"}``.
    """
    from .bhl_analysis import (
        ENTROPY_TOP_TERMS,
        ERA_KEYS,
        OCR_MIN_TERM_FREQUENCY,
        analyze_era_stack,
        analyze_eras,
        select_stack_records,
        stack_character_budget,
    )

    if records is None:
        with _open_snapshot(data_dir) as snapshot:
            return build_artifact(data_dir, snapshot, checkpoint_dir)
    signature = analysis_signature()
    vocabulary_source = "analysis.term_extraction.TerminologyExtractor.DOMAIN_SEEDS"
    eras_terms = analyze_eras([])
    eras = eras_terms["eras"]
    skipped: list[dict[str, str]] = []
    for era in ERA_KEYS:
        if isinstance(records, _ShardSnapshot):
            era_records = list(records.records(era))
        else:
            era_records = [r for r in records if r.get("era") == era]
        if not era_records:
            skipped.append(
                {
                    "kind": "era_stack",
                    "era": era,
                    "reason": ("no documents in era; extraction/entropy/framing sections omitted"),
                }
            )
            continue
        budget = stack_character_budget()
        fingerprint = records_sha256([era, era_records, signature, budget])
        checkpoint = checkpoint_dir / (era + ".json") if checkpoint_dir is not None else None
        result = _load_checkpoint(checkpoint, fingerprint) if checkpoint is not None else None
        if result is None:
            logger.info("Computing historical era %s (%d documents)", era, len(era_records))
            literal = analyze_eras(era_records)
            stack_records = select_stack_records(era_records, budget) if budget is not None else era_records
            era_data = literal["eras"][era]
            era_data["stack_coverage"] = {
                "documents_available": len(era_records),
                "documents_analyzed": len(stack_records),
                "characters_available": sum(len(r.get("full_text") or "") for r in era_records),
                "characters_analyzed": sum(len(r.get("full_text") or "") for r in stack_records),
                "character_budget": budget,
                "selection": "all stored era documents"
                if budget is None
                else "deterministic dyadic traversal; whole documents; output in shard order",
            }
            # Both lists are private, even when the caller provided the corpus.
            del era_records
            stack = analyze_era_stack(_consume_ordered(stack_records))
            for key in ("extraction", "entropy", "framing"):
                era_data[key] = stack[key]
            result = {"era": era_data, "terms": literal["terms"], "skipped": stack["skipped"]}
            if checkpoint is not None:
                _save_checkpoint(checkpoint, fingerprint, result)
                logger.info("Saved completed historical era %s", era)
        else:
            logger.info("Resuming verified historical era %s", era)
            del era_records  # Release the old era before decoding the next one.
        eras[era] = result["era"]
        for term, values in result["terms"].items():
            eras_terms["terms"][term][era] = values[era]
            eras_terms["terms"][term]["total"] += values["total"]
        skipped.extend({**entry, "era": era} for entry in result["skipped"])
    return {
        "corpus_fingerprint": {
            "record_count": len(records),
            "records_sha256": records_sha256(records),
            "analysis_signature": signature,
            "stack_character_budget": stack_character_budget(),
        },
        "layer": "bhl_historical",
        "generated": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": {
            "data_dir": str(data_dir),
            "documents": len(records),
            "harvester": "src/data/bhl_corpus.py",
            "vocabulary_source": vocabulary_source,
            "matching": (
                "deterministic token-window matching over normalized "
                "(NFC, lowercased, hyphen-break-joined) OCR text; "
                "frequencies per 10k era tokens, 4 decimals"
            ),
            "ocr_cleaning": (
                "clean_ocr_text: normalize_text (NFC fold, hyphen-break "
                "join, whitespace collapse) plus removal of OCR speck "
                "tokens (standalone digit runs and single letters); "
                "domain seed terms are >=2 alphabetic characters, so "
                "these tokens carry no vocabulary signal"
            ),
            "stack": {
                "extraction": (
                    f"TerminologyExtractor over clean_ocr_text output, min_frequency={OCR_MIN_TERM_FREQUENCY} per era"
                ),
                "entropy": (
                    "DomainAnalyzer.quantify_ambiguity_metrics over the "
                    f"top {ENTROPY_TOP_TERMS} most frequent extracted "
                    "terms per era (documented bounded fraction); only "
                    "status=ok terms report entropy"
                ),
                "framing": (
                    "occurrence-context anthropomorphic framing "
                    "proportions via the public "
                    "LinguisticFeatureExtractor API (+-3-token window); "
                    "vocabulary reconstructed from the extraction token "
                    "stream and cross-checked"
                ),
            },
        },
        **eras_terms,
        "skipped": skipped,
    }
