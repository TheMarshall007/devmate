from pydantic import BaseModel, Field


class ProjectFilesRequest(BaseModel):
    root_path: str = Field(..., min_length=1)
    max_files: int = Field(default=200, ge=1, le=5000)

class ReadFileRequest(BaseModel):
    file_path: str = Field(..., min_length=1)

class SearchInProjectRequest(BaseModel):
    root_path: str = Field(..., min_length=1)
    query: str = Field(..., min_length=1)
    max_results: int = Field(default=20, ge=1, le=200)

class WriteFileRequest(BaseModel):
    file_path: str = Field(..., min_length=1)
    content: str

class WriteFileResponse(BaseModel):
    file_path: str
    backup_path: str | None = None
    written: bool