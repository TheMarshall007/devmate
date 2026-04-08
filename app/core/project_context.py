from __future__ import annotations

import re
from pathlib import Path

from app.core.file_tools import list_project_files, read_file, search_in_project


def extract_keywords(prompt: str) -> list[str]:
    words = re.findall(r"[A-Za-z_][A-Za-z0-9_#./-]*", prompt.lower())

    stopwords = {
        "the", "a", "an", "and", "or", "to", "for", "of", "in", "on", "at",
        "with", "from", "by", "is", "are", "be", "this", "that", "these",
        "those", "quero", "preciso", "fazer", "criar", "ajudar", "projeto",
        "arquivo", "arquivos", "codigo", "código", "melhorar", "refatorar",
        "corrigir", "adicionar", "usar", "como", "para", "uma", "um", "de",
        "do", "da", "no", "na", "em", "e", "ou"
    }

    filtered = []
    for word in words:
        if len(word) < 3:
            continue
        if word in stopwords:
            continue
        filtered.append(word)

    # remove duplicados preservando ordem
    return list(dict.fromkeys(filtered))


def rank_candidate_files(project_path: str, prompt: str, limit: int = 5) -> list[str]:
    all_files = list_project_files(project_path, max_files=1000)
    keywords = extract_keywords(prompt)

    scores: dict[str, int] = {}

    for file_path in all_files:
        file_name = Path(file_path).name.lower()
        score = 0

        for keyword in keywords:
            if keyword in file_name:
                score += 3

        if score > 0:
            scores[file_path] = scores.get(file_path, 0) + score

    for keyword in keywords:
        try:
            matches = search_in_project(project_path, keyword, max_results=20)
        except Exception:
            matches = []

        for match in matches:
            file_path = match["file_path"]
            scores[file_path] = scores.get(file_path, 0) + 2

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [file_path for file_path, _ in ranked[:limit]]


from pathlib import Path
import re

from app.core.file_tools import read_file
from app.core.project_context import rank_candidate_files


def resolve_python_imports(file_path: str, project_path: str) -> list[str]:
    """
    Resolve imports simples de arquivos Python dentro do projeto.
    Suporta:
    - import x.y
    - from x.y import z
    """

    resolved_files: list[str] = []

    try:
        content = read_file(file_path)
    except Exception:
        return resolved_files

    project_root = Path(project_path).resolve()

    import_patterns = [
        r"import\s+([a-zA-Z0-9_.]+)",
        r"from\s+([a-zA-Z0-9_.]+)\s+import",
    ]

    matches = []

    for pattern in import_patterns:
        matches.extend(re.findall(pattern, content))

    for match in matches:
        parts = match.split(".")

        possible_path = project_root.joinpath(*parts).with_suffix(".py")

        if possible_path.exists():
            resolved_files.append(str(possible_path.resolve()))

    return resolved_files


def build_project_context(
    project_path: str,
    prompt: str,
    target_file: str,
    max_files: int = 5
) -> tuple[list[str], str]:

    target_file_resolved = str(Path(target_file).resolve())

    # 🔥 1. arquivos relacionados por import
    import_related = resolve_python_imports(target_file_resolved, project_path)

    # 🔍 2. busca textual (fallback)
    search_related = rank_candidate_files(project_path, prompt, limit=max_files * 2)

    # 🧠 3. ordem inteligente
    ordered_candidates = []

    def add_unique(path: str):
        if path not in ordered_candidates:
            ordered_candidates.append(path)

    # prioridade:
    add_unique(target_file_resolved)

    for path in import_related:
        add_unique(path)

    for path in search_related:
        add_unique(path)

    file_sections: list[str] = []
    used_files: list[str] = []

    for file_path in ordered_candidates:
        try:
            content = read_file(file_path)
        except Exception:
            continue

        truncated_content = content[:6000]

        file_sections.append(
            f"FILE: {file_path}\n"
            f"CONTENT:\n{truncated_content}\n"
        )
        used_files.append(file_path)

        if len(used_files) >= max_files:
            break

    context = "\n\n".join(file_sections)
    return used_files, context