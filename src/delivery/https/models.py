from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictBool


class CameraResponse(BaseModel):
    id:             str
    cam_key:        str
    name:           str
    rtsp_url:       str
    stream_url:     str

class CameraListResponse(BaseModel):
    cameras:        list[CameraResponse]

class ErrorResponse(BaseModel):
    detail:         str


class AdminSessionResponse(BaseModel):
    access_token:   str
    token_type:     Literal["bearer"] = "bearer"
    expires_in:     int


class InventoryCameraResponse(BaseModel):
    id:         str
    cam_key:    str
    name:       str
    enabled:    bool


class CameraInventoryResponse(BaseModel):
    cameras: list[InventoryCameraResponse]


class SetCameraEnabledRequest(BaseModel):
    model_config =      ConfigDict(extra="forbid")
    enabled:            StrictBool

class ApplyMediaMTXConfigResponse(BaseModel):
    applied:        bool
    camera_count:   int
    camera_ids:     list[str]
