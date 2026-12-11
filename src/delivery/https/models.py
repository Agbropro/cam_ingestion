from pydantic import BaseModel


class CameraResponse(BaseModel):
    id:             str
    alias:          str
    name:           str
    rtsp_url:       str
    preview_url:    str


class CameraListResponse(BaseModel):
    cameras:        list[CameraResponse]


class ErrorResponse(BaseModel):
    detail:         str



class GenerateMediaMTXConfigResponse(BaseModel):
    camera_count: int
    camera_ids: list[str]
    restart_required: bool
