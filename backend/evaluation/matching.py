"""One-to-one matching with a separate location and severity audit."""
from app.github.anchors import locate, right_hunks


def compatible(label, prediction):
    if prediction["file"] != label.file or prediction["category"] != label.category:
        return False
    description = prediction["issue"].casefold()
    return all(any(term.casefold() in description for term in group) for group in label.terms)


def match(case, issues):
    hunks = right_hunks(case.diff)
    lines = []
    for issue in issues:
        found = locate(hunks.get(issue["file"], []), issue.get("code_snippet"))
        lines.append(found[0].start + found[2] if found else None)

    candidates = []
    for label in case.expected:
        ids = [i for i, issue in enumerate(issues) if compatible(label, issue)]
        ids.sort(key=lambda i: (lines[i] != label.line, issues[i]["severity"] != label.severity, i))
        candidates.append(ids)

    # Augment existing matches to avoid greedy undercounting of overlapping descriptions.
    owners = {}

    def assign(label_id, visited):
        for i in candidates[label_id]:
            if i in visited:
                continue
            visited.add(i)
            if i not in owners or assign(owners[i], visited):
                owners[i] = label_id
                return True
        return False

    for label_id in sorted(range(len(candidates)), key=lambda n: len(candidates[n])):
        assign(label_id, set())
    return {label: i for i, label in owners.items()}, lines
