"""Turn raw chunk states into what the dashboard draws."""


def chunk_cells(chunks: list, cells: int = 60) -> list:
    """
    Squeeze any number of chunks into a fixed grid.

    Each chunk is (state, adapter_name). A cell is "active" if any of its
    chunks is downloading, "done" only when all of them are.
    """
    if not chunks:
        return [("pending", None)] * cells

    result = []
    total = len(chunks)
    for i in range(cells):
        start = i * total // cells
        group = chunks[start:max(start + 1, (i + 1) * total // cells)]
        active = next((c for c in group if c[0] == "active"), None)
        if active:
            result.append(active)
        elif all(state == "done" for state, _ in group):
            result.append(group[-1])
        else:
            result.append(("pending", None))
    return result


def eta_seconds(total: int, done: int, speed: float):
    if not total or speed <= 0:
        return None
    return max(0, total - done) / speed
