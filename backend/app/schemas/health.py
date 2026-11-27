from typing import Dict, Any, Optional
from pydantic import BaseModel


class HealthLiveResponse(BaseModel):
    status: str = "alive"


class HealthReadyResponse(BaseModel):
    status: str = "ready"
    database: str = "connected"
    mock_mode: bool
    providers: Dict[str, str] = {}
    tts_status: Optional[Dict[str, Any]] = None
