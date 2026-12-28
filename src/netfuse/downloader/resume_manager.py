
import json
import shutil
from pathlib import Path


def prepare_resume_directory(
    output_path,
    url,
    total_size,
    chunk_size,
):
    """
    Prepare a persistent directory for resumable downloads.

    Existing chunks are preserved only when the download
    URL, file size and chunk size match.
    """

    resume_dir = Path(str(output_path) + ".netfuse_temp")
    manifest_path = resume_dir / "manifest.json"

    expected_manifest = {
        "url": url,
        "total_size": total_size,
        "chunk_size": chunk_size,
    }

    if resume_dir.exists():
        try:
            existing_manifest = json.loads(
                manifest_path.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            existing_manifest = None

        if existing_manifest != expected_manifest:
            shutil.rmtree(resume_dir)

    resume_dir.mkdir(parents=True, exist_ok=True)

    manifest_path.write_text(
        json.dumps(expected_manifest, indent=4),
        encoding="utf-8",
    )

    return str(resume_dir)


def get_completed_chunks(chunks, temp_dir):
    from netfuse.downloader.checksum import verify_sha256

    completed = []

    for chunk in chunks:
        chunk_path = Path(temp_dir) / f"chunk_{chunk.index}.part"
        checksum_path = chunk_path.with_suffix(
            chunk_path.suffix + ".sha256"
        )

        if not chunk_path.exists() or not checksum_path.exists():
            continue

        if chunk_path.stat().st_size != chunk.size:
            chunk_path.unlink()
            checksum_path.unlink()
            continue

        expected_hash = checksum_path.read_text(encoding="utf-8").strip()

        if verify_sha256(chunk_path, expected_hash):
            completed.append(chunk)
        else:
            chunk_path.unlink()
            checksum_path.unlink()

    return completed


def cleanup_resume_directory(temp_dir):
    """Remove temporary data after successful assembly."""

    resume_dir = Path(temp_dir)

    if resume_dir.exists():
        shutil.rmtree(resume_dir)
