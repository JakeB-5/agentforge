import asyncio
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db, async_session
from app.api.deps import get_current_user
from app.models.user import User
from app.models.workspace import WorkspaceMember
from app.models.agent import Agent
from app.models.agent_run import AgentRun
from app.schemas.agent import (
    AgentCreate, AgentUpdate, AgentResponse,
    AgentRunCreate, AgentRunResponse,
)
from app.services.agent_executor import execute_agent_run

router = APIRouter(prefix="/workspaces/{workspace_id}/agents", tags=["agents"])


async def _check_workspace_access(workspace_id: str, user: User, db: AsyncSession):
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="No access to this workspace")


@router.get("", response_model=List[AgentResponse])
async def list_agents(
    workspace_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_workspace_access(workspace_id, current_user, db)
    result = await db.execute(
        select(Agent).where(Agent.workspace_id == workspace_id).order_by(Agent.created_at.desc())
    )
    return result.scalars().all()


@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    workspace_id: str,
    req: AgentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_workspace_access(workspace_id, current_user, db)
    agent = Agent(workspace_id=workspace_id, **req.model_dump())
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    return agent


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    workspace_id: str,
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_workspace_access(workspace_id, current_user, db)
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id, Agent.workspace_id == workspace_id)
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    workspace_id: str,
    agent_id: str,
    req: AgentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_workspace_access(workspace_id, current_user, db)
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id, Agent.workspace_id == workspace_id)
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(agent, field, value)
    await db.commit()
    await db.refresh(agent)
    return agent


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    workspace_id: str,
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_workspace_access(workspace_id, current_user, db)
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id, Agent.workspace_id == workspace_id)
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    await db.delete(agent)
    await db.commit()


# --- Agent Runs ---

@router.post("/{agent_id}/runs", response_model=AgentRunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    workspace_id: str,
    agent_id: str,
    req: AgentRunCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_workspace_access(workspace_id, current_user, db)
    result = await db.execute(
        select(Agent).where(Agent.id == agent_id, Agent.workspace_id == workspace_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Agent not found")

    run = AgentRun(agent_id=agent_id, input_text=req.input_text, triggered_by="api")
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # Execute in background with error handling
    async def _run_agent():
        try:
            async with async_session() as session:
                await execute_agent_run(session, run.id)
        except Exception:
            # Ensure run doesn't stay stuck in pending/running
            async with async_session() as session:
                from sqlalchemy import update
                await session.execute(
                    update(AgentRun)
                    .where(AgentRun.id == run.id)
                    .values(status="failed", error="Unexpected execution error")
                )
                await session.commit()

    background_tasks.add_task(_run_agent)

    return run


@router.get("/{agent_id}/runs", response_model=List[AgentRunResponse])
async def list_runs(
    workspace_id: str,
    agent_id: str,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_workspace_access(workspace_id, current_user, db)
    # Verify agent belongs to workspace
    agent_result = await db.execute(
        select(Agent).where(Agent.id == agent_id, Agent.workspace_id == workspace_id)
    )
    if not agent_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Agent not found")
    result = await db.execute(
        select(AgentRun)
        .where(AgentRun.agent_id == agent_id)
        .order_by(AgentRun.created_at.desc())
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/{agent_id}/runs/{run_id}", response_model=AgentRunResponse)
async def get_run(
    workspace_id: str,
    agent_id: str,
    run_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_workspace_access(workspace_id, current_user, db)
    # Verify agent belongs to workspace
    agent_result = await db.execute(
        select(Agent).where(Agent.id == agent_id, Agent.workspace_id == workspace_id)
    )
    if not agent_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Agent not found")
    result = await db.execute(
        select(AgentRun).where(AgentRun.id == run_id, AgentRun.agent_id == agent_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run
