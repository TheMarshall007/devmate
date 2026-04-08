from fastapi import APIRouter, HTTPException

from app.core.file_tools import list_project_files, read_file, search_in_project, write_file
from app.schemas.project import (
    ProjectFilesRequest,
    ReadFileRequest,
    SearchInProjectRequest,
    WriteFileRequest,
    WriteFileResponse,
)

router = APIRouter(prefix="/project", tags=["project"])


@router.post("/files")
def project_files(request: ProjectFilesRequest) -> dict:
    try:
        files = list_project_files(
            root_path=request.root_path,
            max_files=request.max_files,
        )
        return {
            "root_path": request.root_path,
            "count": len(files),
            "files": files,
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/read")
def project_read_file(request: ReadFileRequest) -> dict:
    try:
        content = read_file(request.file_path)
        return {
            "file_path": request.file_path,
            "content": content,
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/search")
def project_search(request: SearchInProjectRequest) -> dict:
    try:
        results = search_in_project(
            root_path=request.root_path,
            query=request.query,
            max_results=request.max_results,
        )
        return {
            "root_path": request.root_path,
            "query": request.query,
            "count": len(results),
            "results": results,
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/write", response_model=WriteFileResponse)
def project_write_file(request: WriteFileRequest) -> WriteFileResponse:
    try:
        result = write_file(
            file_path=request.file_path,
            content=request.content,
            create_backup=True,
        )
        return WriteFileResponse(**result)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc