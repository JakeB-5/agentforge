import time
import asyncio
import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent import Agent
from app.models.agent_run import AgentRun


async def execute_agent_run(db: AsyncSession, run_id: str) -> None:
    """Execute an agent run asynchronously.

    This is a simplified executor that calls the configured LLM provider.
    In production, this would integrate with LangGraph for stateful workflows.
    """
    result = await db.execute(select(AgentRun).where(AgentRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        return

    result = await db.execute(select(Agent).where(Agent.id == run.agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        return

    run.status = "running"
    await db.commit()

    start_time = time.time()
    steps = []

    try:
        output = await _call_llm(agent, run.input_text, steps)
        elapsed_ms = int((time.time() - start_time) * 1000)

        run.status = "completed"
        run.output_text = output
        run.steps = steps
        run.duration_ms = elapsed_ms
        run.completed_at = datetime.now(timezone.utc)
        await db.commit()

    except Exception as e:
        elapsed_ms = int((time.time() - start_time) * 1000)
        run.status = "failed"
        run.error = str(e)
        run.duration_ms = elapsed_ms
        run.completed_at = datetime.now(timezone.utc)
        await db.commit()


async def _call_llm(agent: Agent, input_text: str, steps: list) -> str:
    """Call the configured LLM provider."""
    model = agent.model
    steps.append({"type": "llm_call", "model": model, "timestamp": datetime.now(timezone.utc).isoformat()})

    if model.startswith("gpt") or model.startswith("o"):
        return await _call_openai(agent, input_text, steps)
    elif model.startswith("claude"):
        return await _call_anthropic(agent, input_text, steps)
    else:
        # Fallback: echo mode for demo/testing
        return await _call_demo(agent, input_text, steps)


async def _call_openai(agent: Agent, input_text: str, steps: list) -> str:
    from openai import AsyncOpenAI
    from app.core.config import settings

    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY not configured. Set it in environment variables.")

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    response = await client.chat.completions.create(
        model=agent.model,
        messages=[
            {"role": "system", "content": agent.system_prompt},
            {"role": "user", "content": input_text},
        ],
        temperature=agent.temperature,
    )

    usage = response.usage
    if usage:
        steps.append({
            "type": "token_usage",
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
            "total_tokens": usage.total_tokens,
        })

    return response.choices[0].message.content or ""


async def _call_anthropic(agent: Agent, input_text: str, steps: list) -> str:
    from anthropic import AsyncAnthropic
    from app.core.config import settings

    if not settings.ANTHROPIC_API_KEY:
        raise ValueError("ANTHROPIC_API_KEY not configured. Set it in environment variables.")

    client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    response = await client.messages.create(
        model=agent.model,
        max_tokens=4096,
        system=agent.system_prompt,
        messages=[{"role": "user", "content": input_text}],
        temperature=agent.temperature,
    )

    steps.append({
        "type": "token_usage",
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    })

    return response.content[0].text


async def _call_demo(agent: Agent, input_text: str, steps: list) -> str:
    """Demo mode: simulates an agent response for testing without API keys."""
    await asyncio.sleep(0.5)  # Simulate latency
    steps.append({"type": "demo_mode", "note": "No real LLM call made"})
    return (
        f"[Demo Response from {agent.name}]\n\n"
        f"Model: {agent.model}\n"
        f"Input: {input_text}\n\n"
        f"This is a simulated response. Configure OPENAI_API_KEY or "
        f"ANTHROPIC_API_KEY to use real LLM providers."
    )
