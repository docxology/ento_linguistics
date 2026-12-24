"""Install and verify the pinned NLTK data used by analysis receipts.

The pinned archives are immutable GitHub blobs from the ``nltk/nltk_data``
repository. Downloading them by commit and checking each archive SHA-256
keeps a fresh checkout from silently resolving to a newer floating release.
The extracted resource fingerprints are recorded in ``PINNED_FINGERPRINTS``
and must match the fingerprint stored in ``output/data/analysis_manifest.json``.
"""

from __future__ import annotations

import hashlib
import shutil
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from .nltk_resources import nltk_resource_fingerprints

__all__ = [
    "PINNED_FINGERPRINTS",
    "PINNED_RESOURCES",
    "PinnedResource",
    "install_pinned_nltk_data",
    "verify_installed_nltk_data",
]


@dataclass(frozen=True)
class PinnedResource:
    """One pinned NLTK archive and where its members are extracted."""

    name: str
    url: str
    sha256: str
    archive_path: str
    extract_to: str


PINNED_RESOURCES = (
    PinnedResource(
        name="stopwords",
        url=(
            "https://raw.githubusercontent.com/nltk/nltk_data/"
            "98e14261eaec2244af1db4ec5b282112444495aa/packages/corpora/stopwords.zip"
        ),
        sha256="48c0e52d8b52546e827f53761fb30300c0ab94f70660d28bd65ba0a86270946b",
        archive_path="corpora/stopwords.zip",
        extract_to="corpora",
    ),
    PinnedResource(
        name="punkt_tab",
        url=(
            "https://raw.githubusercontent.com/nltk/nltk_data/"
            "4f15a3d89eefe9748ec1c05be495d91289197155/packages/tokenizers/punkt_tab.zip"
        ),
        sha256="e57f64187974277726a3417ca6f181ec5403676c717672eef6a748a7b20e0106",
        archive_path="tokenizers/punkt_tab.zip",
        extract_to="tokenizers",
    ),
    PinnedResource(
        name="wordnet",
        url=(
            "https://raw.githubusercontent.com/nltk/nltk_data/"
            "96f9b3252457a2b97e52aec64c3dfceeb5c312d5/packages/corpora/wordnet.zip"
        ),
        sha256="cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59",
        archive_path="corpora/wordnet.zip",
        extract_to="corpora",
    ),
    PinnedResource(
        name="omw-1.4",
        url=(
            "https://raw.githubusercontent.com/nltk/nltk_data/"
            "e2e07981c2f09b1c0a847164fa7e4a4fc0297a20/packages/corpora/omw-1.4.zip"
        ),
        sha256="3b941e664852f3297b6040236626065796a2aaf7d7f9eec8779a3beaa1096c2d",
        archive_path="corpora/omw-1.4.zip",
        extract_to="corpora",
    ),
)

PINNED_FINGERPRINTS = {
    "punkt_tab_english": "d5e19f239be1dbfe448828e0085cc5344183024e796ad8721d097543016609ab",
    "stopwords_english": "c1e8ad75a52bd77f16d29afb2335c520a36373c9d6334987b10575ad0f5586fe",
    "wordnet": "43caef0165644d7e64e2a7a58cc692202c678909c1662b661f7f36de131b52c1",
}


def _archive_sha256(path: Path) -> str:
    """Hash a downloaded archive in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _ensure_archive(resource: PinnedResource, data_root: Path) -> Path:
    """Return a verified pinned archive, downloading it when absent or stale."""
    archive = data_root / resource.archive_path
    archive.parent.mkdir(parents=True, exist_ok=True)
    if archive.exists() and _archive_sha256(archive) == resource.sha256:
        return archive
    temporary = archive.with_name(archive.name + ".part")
    with urllib.request.urlopen(resource.url) as response, temporary.open("wb") as output:
        shutil.copyfileobj(response, output)
    if _archive_sha256(temporary) != resource.sha256:
        temporary.unlink()
        raise ValueError(f"Pinned archive checksum mismatch for {resource.name}")
    temporary.replace(archive)
    return archive


def verify_installed_nltk_data(data_root: Path) -> dict[str, str]:
    """Verify that NLTK selects the pinned resources from ``data_root``.

    Args:
        data_root: Directory holding the installed NLTK data.

    Returns:
        The selected resource fingerprints.

    Raises:
        ValueError: If another NLTK data directory shadows ``data_root`` or
            the selected resource fingerprints do not match the pinned
            archives.
    """
    import nltk

    data_root = Path(data_root).resolve()
    selected = Path(str(nltk.data.find("corpora/wordnet/"))).resolve()
    if data_root not in selected.parents and selected != data_root:
        raise ValueError(
            f"NLTK selected {selected} instead of the pinned data at {data_root}. "
            f"Set NLTK_DATA={data_root} or remove the shadowing installation."
        )
    fingerprints = dict(nltk_resource_fingerprints())
    if fingerprints != PINNED_FINGERPRINTS:
        raise ValueError(
            "NLTK resource fingerprints do not match the pinned archives: "
            f"expected {PINNED_FINGERPRINTS}, found {fingerprints}"
        )
    return fingerprints


def install_pinned_nltk_data(data_root: Path) -> dict[str, str]:
    """Download, verify and extract the pinned NLTK archives.

    Args:
        data_root: Directory to populate with pinned resources.

    Returns:
        The selected resource fingerprints after installation.

    Raises:
        ValueError: If a downloaded archive fails its pinned SHA-256 check or
            the installed fingerprints do not match ``PINNED_FINGERPRINTS``.
    """
    data_root = Path(data_root)
    for resource in PINNED_RESOURCES:
        archive = _ensure_archive(resource, data_root)
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(data_root / resource.extract_to)
    return verify_installed_nltk_data(data_root)
