from app.infrastructure.utils.fs_tools import create_directory


def create_directory_action(params: dict) -> dict:
    directory_path = params["directory_path"]
    return create_directory(directory_path)