from fastapi import APIRouter, Depends, HTTPException, status

from app.agents.supervisor_agent import SupervisorAgent
from app.dependencies import get_supervisor_agent
from app.schemas.agent_schema import (
    AgentChatRequest,
    AgentChatResponse,
)

router = APIRouter(
    prefix="/api/agent",
    tags=["Agent"],
)


@router.post(
    "/chat",
    response_model=AgentChatResponse,
    response_model_by_alias=True,
    status_code=status.HTTP_200_OK,
)
async def agent_chat(
    request: AgentChatRequest,
    supervisor: SupervisorAgent = Depends(get_supervisor_agent),
) -> AgentChatResponse:
    try:
        result = await supervisor.execute(request)

        if isinstance(result, AgentChatResponse):
            return result

        return AgentChatResponse.model_validate(result)

    except ValueError as exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exception),
        ) from exception

    except Exception as exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Agent execution failed.",
        ) from exception
