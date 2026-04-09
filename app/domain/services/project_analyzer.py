"""Project Analysis Service

Analisa projetos para detectar linguagem, framework e estrutura.
"""

from pathlib import Path
from app.domain.models.project import ProjectProfile


def _safe_exists(path: Path) -> bool:
    """Verifica se um caminho existe com tratamento de erros"""
    try:
        return path.exists()
    except Exception:
        return False


def analyze_project(project_path: str) -> ProjectProfile:
    """Analisa um projeto e retorna seu profile"""
    root = Path(project_path).resolve()

    if not root.exists():
        raise FileNotFoundError(f"Project path not found: {root}")

    if not root.is_dir():
        raise NotADirectoryError(f"Project path is not a directory: {root}")

    profile = ProjectProfile(project_path=str(root))

    files = []
    directories = []

    for path in root.rglob("*"):
        if "__pycache__" in path.parts or ".git" in path.parts or ".venv" in path.parts:
            continue

        relative = str(path.relative_to(root)).replace("\\", "/")

        if path.is_file():
            files.append(relative)
        elif path.is_dir():
            directories.append(relative)

    profile.detected_files = sorted(files)[:500]
    profile.detected_directories = sorted(directories)[:200]

    # --- linguagem / framework ---
    if _safe_exists(root / "main.py"):
        profile.reasoning.append("Found main.py in project root.")

    if any(f.endswith(".py") for f in files):
        profile.language = "python"
        profile.reasoning.append("Detected Python files in project.")

    if _safe_exists(root / "requirements.txt") or _safe_exists(root / "pyproject.toml") or _safe_exists(root / ".venv"):
        if profile.language is None:
            profile.language = "python"
        profile.reasoning.append("Detected Python environment markers.")

    if _safe_exists(root / "package.json"):
        profile.reasoning.append("Detected package.json.")
        if profile.language is None:
            profile.language = "javascript_or_typescript"

    if _safe_exists(root / "pubspec.yaml"):
        profile.language = "dart"
        profile.framework = "flutter"
        profile.reasoning.append("Detected Flutter project via pubspec.yaml.")

    if any(f.endswith(".java") for f in files):
        profile.language = "java"
        profile.reasoning.append("Detected Java files in project.")

    if any(f.endswith(".tsx") or f.endswith(".jsx") for f in files):
        profile.framework = "react"
        profile.reasoning.append("Detected React component files.")

    if profile.language == "python":
        if any("fastapi" in f.lower() for f in files) or _safe_exists(root / "main.py"):
            try:
                main_content = (root / "main.py").read_text(encoding="utf-8")
                if "FastAPI(" in main_content:
                    profile.framework = "fastapi"
                    profile.reasoning.append("Detected FastAPI app in main.py.")
            except Exception:
                pass

    # --- convenções estruturais ---
    if _safe_exists(root / "app"):
        profile.source_root = "app"
        profile.reasoning.append("Detected source root 'app'.")

    elif _safe_exists(root / "src"):
        profile.source_root = "src"
        profile.reasoning.append("Detected source root 'src'.")

    elif profile.language == "flutter" and _safe_exists(root / "lib"):
        profile.source_root = "lib"
        profile.reasoning.append("Detected source root 'lib' for Flutter.")

    # convenções Python/FastAPI
    if profile.framework == "fastapi":
        profile.architecture_style = "python-fastapi-modular"

        source_root = profile.source_root or "app"

        profile.conventions = {
            "api_dir": f"{source_root}/api",
            "services_dir": f"{source_root}/services" if f"{source_root}/services" in directories else None,
            "repositories_dir": f"{source_root}/repositories" if f"{source_root}/repositories" in directories else None,
            "controllers_dir": f"{source_root}/controllers" if f"{source_root}/controllers" in directories else None,
            "schemas_dir": f"{source_root}/schemas" if f"{source_root}/schemas" in directories else None,
            "orchestrator_dir": f"{source_root}/core/orchestrator" if f"{source_root}/core/orchestrator" in directories else None,
        }

    # convenções React
    elif profile.framework == "react":
        profile.architecture_style = "react-frontend"

        source_root = profile.source_root or "src"

        profile.conventions = {
            "pages_dir": f"{source_root}/pages" if f"{source_root}/pages" in directories else None,
            "screens_dir": f"{source_root}/screens" if f"{source_root}/screens" in directories else None,
            "components_dir": f"{source_root}/components" if f"{source_root}/components" in directories else None,
            "hooks_dir": f"{source_root}/hooks" if f"{source_root}/hooks" in directories else None,
            "services_dir": f"{source_root}/services" if f"{source_root}/services" in directories else None,
        }

    # convenções Flutter
    elif profile.framework == "flutter":
        profile.architecture_style = "flutter-feature-based"

        source_root = profile.source_root or "lib"

        profile.conventions = {
            "features_dir": f"{source_root}/features" if f"{source_root}/features" in directories else None,
            "core_dir": f"{source_root}/core" if f"{source_root}/core" in directories else None,
            "shared_dir": f"{source_root}/shared" if f"{source_root}/shared" in directories else None,
        }

    # convenções Java
    elif profile.language == "java":
        profile.architecture_style = "java-layered"

        source_root = profile.source_root or "src"

        profile.conventions = {
            "controller_dir": f"{source_root}/controller" if f"{source_root}/controller" in directories else None,
            "service_dir": f"{source_root}/service" if f"{source_root}/service" in directories else None,
            "repository_dir": f"{source_root}/repository" if f"{source_root}/repository" in directories else None,
        }

    else:
        profile.architecture_style = "unknown"
        profile.reasoning.append("Could not confidently infer architecture style.")

    return profile

