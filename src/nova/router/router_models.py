from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

class ActionResult(BaseModel):
    """
    Structured Pydantic response schema returned by the Action Router.
    """
    success: bool = Field(..., description="True if execution succeeded, False otherwise.")
    output: Dict[str, Any] = Field(default_factory=dict, description="Key-value outputs returned by the plugin.")
    error_message: Optional[str] = Field(None, description="Detailed error feedback if success is False.")
    duration_ms: int = Field(0, description="Execution elapsed time in milliseconds.")
