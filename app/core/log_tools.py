from __future__ import annotations

import re
from pathlib import Path


def extract_file_candidates_from_log(log_text: str, project_path: str) -> list[str]:
    candidates: list[str] = []
    project_root = Path(project_path).resolve()

    path_patterns = [
        r'([A-Za-z]:\\[^\s:"]+\.(?:py|ts|tsx|js|jsx|java))',
        r'([^\s:"]+\.(?:py|ts|tsx|js|jsx|java))',
    ]

    matches: list[str] = []

    for pattern in path_patterns:
        matches.extend(re.findall(pattern, log_text))

    for match in matches:
        candidate_path = Path(match)

        if not candidate_path.is_absolute():
            candidate_path = (project_root / candidate_path).resolve()
        else:
            candidate_path = candidate_path.resolve()

        if candidate_path.exists() and candidate_path.is_file():
            candidate_str = str(candidate_path)
            if candidate_str not in candidates:
                candidates.append(candidate_str)

    return candidates