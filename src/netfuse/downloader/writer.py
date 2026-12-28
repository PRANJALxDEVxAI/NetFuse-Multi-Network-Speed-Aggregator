from pathlib import Path
from netfuse.downloader.chunk_scheduler import DownloadChunk


def assemble_file(
    chunks: list[DownloadChunk],
    output_path: str,
    temp_dir: str,
    total_size: int,
) -> str:
    """
    Assemble downloaded chunk files into one output file.
    """

    if total_size < 0:
        raise ValueError("Total file size cannot be negative.")

    ordered_chunks = sorted(chunks, key=lambda chunk: chunk.start)

    expected_start = 0

    for chunk in ordered_chunks:
        if chunk.start != expected_start:
            raise ValueError("Chunks contain a gap or overlap.")

        if chunk.end < chunk.start:
            raise ValueError("Invalid chunk range.")

        expected_start = chunk.end + 1

    if expected_start != total_size:
        raise ValueError("Chunks do not cover the complete file.")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    temporary_output = output.with_name(output.name + ".tmp")

    try:
        with open(temporary_output, "wb") as destination:
            for chunk in ordered_chunks:
                chunk_path = Path(temp_dir) / f"chunk_{chunk.index}.part"

                if not chunk_path.exists():
                    raise FileNotFoundError(
                        f"Missing chunk: {chunk_path}"
                    )

                if chunk_path.stat().st_size != chunk.size:
                    raise ValueError(
                        f"Incorrect size for chunk {chunk.index}"
                    )

                with open(chunk_path, "rb") as source:
                    while data := source.read(1024 * 1024):
                        destination.write(data)

        if temporary_output.stat().st_size != total_size:
            raise ValueError("Final file size verification failed.")

        temporary_output.replace(output)

        return str(output)

    except Exception:
        if temporary_output.exists():
            temporary_output.unlink()

        raise