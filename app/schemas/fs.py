from pydantic import BaseModel, Field


class CreateDirectoryRequest(BaseModel):
    directory_path: str = Field(..., min_length=1)


class CreateDirectoryResponse(BaseModel):
    directory_path: str
    created: bool
    already_existed: bool