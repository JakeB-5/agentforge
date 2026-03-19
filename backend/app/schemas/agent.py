from datetime import datetime
from typing import Optional, Dict, List, Any

from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    system_prompt: str = Field("You are a helpful assistant.", max_length=50000)
    model: str = Field("gpt-4o", max_length=100)
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    tools_config: Optional[Dict[str, Any]] = None


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = None
    tools_config: Optional[Dict[str, Any]] = None
    status: Optional[str] = None


class AgentResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    description: Optional[str]
    system_prompt: str
    model: str
    temperature: float
    tools_config: Optional[Dict[str, Any]]
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AgentRunCreate(BaseModel):
    input_text: str


class AgentRunResponse(BaseModel):
    id: str
    agent_id: str
    status: str
    input_text: str
    output_text: Optional[str]
    error: Optional[str]
    steps: Optional[List[Any]]
    token_usage: Optional[Dict[str, Any]]
    duration_ms: Optional[int]
    cost_usd: Optional[float]
    triggered_by: str
    created_at: datetime
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}
