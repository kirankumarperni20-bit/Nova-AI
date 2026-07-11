from pydantic import BaseModel, Field
from typing import Dict, Any

class IntentResult(BaseModel):
    """
    Standard schema for parsing and validating classified intents.
    """
    intent: str = Field(
        ..., 
        description="The classified intent key (e.g. 'open_website', 'open_application', 'get_time', 'take_screenshot', 'chitchat')"
    )
    parameters: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Dynamic arguments extracted from user input (e.g. 'url', 'application')"
    )
