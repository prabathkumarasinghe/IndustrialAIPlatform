from pydantic import BaseModel

class ToolResult(BaseModel):
    tool_name: str
    success: bool
    data: dict | None = None
    message: str = ""