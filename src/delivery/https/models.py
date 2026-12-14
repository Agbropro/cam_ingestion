from pydantic import BaseModel


class CameraResponse(BaseModel):
    id:             str
    cam_key:          str
    name:           str
    rtsp_url:       str
    stream_url:    str

class CameraListResponse(BaseModel):
    cameras:        list[CameraResponse]

class ErrorResponse(BaseModel):
    detail:         str

class ApplyMediaMTXConfigResponse(BaseModel):
    applied: bool
    camera_count: int
    camera_ids: list[str]
