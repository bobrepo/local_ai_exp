"""Dependency ordering for function_queue.json."""

from __future__ import annotations

from collections import defaultdict


class DependencyCycleError(ValueError):
    """Raised when function dependencies contain a cycle."""


def topological_sort(functions: list[dict]) -> list[dict]:
    by_id = {item["id"]: item for item in functions}
    indegree = {item["id"]: 0 for item in functions}
    dependents: dict[str, list[str]] = defaultdict(list)

    for item in functions:
        for dep in item.get("dependencies", []):
            if dep not in by_id:
                raise ValueError(f"Function {item['id']} depends on unknown id {dep}")
            indegree[item["id"]] += 1
            dependents[dep].append(item["id"])

    ready = sorted(
        [fid for fid, degree in indegree.items() if degree == 0],
        key=lambda fid: (by_id[fid].get("priority", 0), fid),
    )
    ordered: list[dict] = []

    while ready:
        current = ready.pop(0)
        ordered.append(by_id[current])
        for child in dependents[current]:
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
        ready.sort(key=lambda fid: (by_id[fid].get("priority", 0), fid))

    if len(ordered) != len(functions):
        remaining = [fid for fid, degree in indegree.items() if degree > 0]
        raise DependencyCycleError(f"Dependency cycle detected: {' -> '.join(_find_cycle(by_id, remaining))}")
    return ordered


def _find_cycle(by_id: dict[str, dict], remaining: list[str]) -> list[str]:
    seen: set[str] = set()
    stack: list[str] = []

    def visit(fid: str) -> list[str] | None:
        if fid in stack:
            return stack[stack.index(fid):] + [fid]
        if fid in seen:
            return None
        seen.add(fid)
        stack.append(fid)
        for dep in by_id[fid].get("dependencies", []):
            if dep in by_id:
                cycle = visit(dep)
                if cycle:
                    return cycle
        stack.pop()
        return None

    for fid in remaining:
        cycle = visit(fid)
        if cycle:
            return cycle
    return remaining
