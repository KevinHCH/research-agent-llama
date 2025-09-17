"""Research agent implementation with multi-agent workflow."""

import asyncio
from pathlib import Path
from typing import Dict, Any, Optional

from llama_index.llms.google_genai import GoogleGenAI
from llama_index.core.workflow import Context
from llama_index.core.agent.workflow import (
    AgentOutput,
    ToolCall,
    ToolCallResult,
    AgentWorkflow,
    FunctionAgent,
)
from google.genai import types
from research_agent.config import settings
from research_agent.logging import get_logger

logger = get_logger(__name__)


class ResearchAgentService:
    """Service for running research agent workflows."""

    def __init__(self):
        """Initialize the research agent service."""
        if not settings.google_api_key:
            raise ValueError("Google API key is required but not provided")

        self.llm = GoogleGenAI(
            model=settings.research.model,
            api_key=settings.google_api_key,
        )

        google_search_tool = types.Tool(google_search=types.GoogleSearch())
        self.llm_with_search = GoogleGenAI(
            model=settings.research.model,
            api_key=settings.google_api_key,
            generation_config=types.GenerateContentConfig(tools=[google_search_tool]),
        )

        self.workflow = self._setup_workflow()

    def _setup_workflow(self) -> AgentWorkflow:
        """Set up the multi-agent workflow."""
        research_agent = FunctionAgent(
            name="ResearchAgent",
            description="Useful for searching the web for information on a given topic and recording notes on the topic.",
            system_prompt=(
                "You are the ResearchAgent that can search the web for information on a given topic and record notes on the topic. "
                "Once notes are recorded and you are satisfied, you should hand off control to the WriteAgent to write a report on the topic."
            ),
            llm=self.llm,
            tools=[self.search_web, self.record_notes],
            can_handoff_to=["WriteAgent"],
        )

        write_agent = FunctionAgent(
            name="WriteAgent",
            description="Useful for writing a report on a given topic.",
            system_prompt=(
                "You are the WriteAgent that can write a report on a given topic. "
                "Your report should be in a markdown format. The content should be grounded in the research notes. "
                "Once the report is written, you should get feedback at least once from the ReviewAgent."
            ),
            llm=self.llm,
            tools=[self.write_report],
            can_handoff_to=["ReviewAgent", "ResearchAgent"],
        )

        review_agent = FunctionAgent(
            name="ReviewAgent",
            description="Useful for reviewing a report and providing feedback.",
            system_prompt=(
                "You are the ReviewAgent that can review a report and provide feedback. "
                "Your feedback should either approve the current report or request changes for the WriteAgent to implement."
            ),
            llm=self.llm,
            tools=[self.review_report],
            can_handoff_to=["ResearchAgent", "WriteAgent"],
        )

        return AgentWorkflow(
            agents=[research_agent, write_agent, review_agent],
            root_agent=research_agent.name,
            initial_state={
                "research_notes": {},
                "report_content": "Not written yet.",
                "review": "Review required.",
            },
        )

    async def search_web(self, ctx: Context, query: str) -> str:
        """Search the web for information about a query or topic."""
        response = await self.llm_with_search.acomplete(
            f"Please research given this query or topic, and return the result\n<query_or_topic>{query}</query_or_topic>"
        )
        return str(response)

    async def record_notes(self, ctx: Context, notes: str, notes_title: str) -> str:
        """Record notes on a given topic."""
        current_state = await ctx.store.get("state")
        if "research_notes" not in current_state:
            current_state["research_notes"] = {}
        current_state["research_notes"][notes_title] = notes
        await ctx.store.set("state", current_state)
        return "Notes recorded."

    async def write_report(self, ctx: Context, report_content: str) -> str:
        """Write a report on a given topic."""
        current_state = await ctx.store.get("state")
        current_state["report_content"] = report_content
        await ctx.store.set("state", current_state)
        return "Report written."

    async def review_report(self, ctx: Context, review: str) -> str:
        """Review a report and provide feedback."""
        current_state = await ctx.store.get("state")
        current_state["review"] = review
        await ctx.store.set("state", current_state)
        return "Report reviewed."

    async def run_research(
        self, query: str, output_path: Optional[Path] = None
    ) -> Dict[str, Any]:
        """Run the research workflow with the given query."""
        logger.info(
            "Starting research workflow",
            query=query,
            output_path=str(output_path) if output_path else None,
        )

        handler = self.workflow.run(user_msg=query)

        results = {
            "query": query,
            "events": [],
            "final_state": {},
            "report_content": "",
        }

        current_agent = None
        captured_report = ""

        async for event in handler.stream_events():
            if (
                hasattr(event, "current_agent_name")
                and event.current_agent_name != current_agent
            ):
                current_agent = event.current_agent_name
                logger.info("Agent switched", agent=current_agent)
                results["events"].append(
                    {
                        "type": "agent_switch",
                        "agent": current_agent,
                    }
                )

            elif isinstance(event, AgentOutput):
                if event.response.content:
                    logger.debug("Agent output", content=event.response.content[:100])
                    results["events"].append(
                        {
                            "type": "agent_output",
                            "content": event.response.content,
                        }
                    )

                    content = event.response.content.lower()
                    if "report" in content and len(event.response.content) > 100:
                        if not results["report_content"] or len(
                            event.response.content
                        ) > len(results["report_content"]):
                            results["report_content"] = event.response.content
                            logger.info(
                                "Captured report from agent output",
                                length=len(event.response.content),
                            )

                if event.tool_calls:
                    logger.debug(
                        "Agent planning tool calls",
                        tools=[call.tool_name for call in event.tool_calls],
                    )
                    results["events"].append(
                        {
                            "type": "tool_planning",
                            "tools": [call.tool_name for call in event.tool_calls],
                        }
                    )

            elif isinstance(event, ToolCallResult):
                logger.debug(
                    "Tool result",
                    tool=event.tool_name,
                    output=str(event.tool_output)[:100],
                )
                results["events"].append(
                    {
                        "type": "tool_result",
                        "tool": event.tool_name,
                        "kwargs": event.tool_kwargs,
                        "output": str(event.tool_output),
                    }
                )

                # Capture report content from write_report tool
                if event.tool_name == "write_report" and event.tool_kwargs:
                    if "report_content" in event.tool_kwargs:
                        captured_report = event.tool_kwargs["report_content"]
                        results["report_content"] = captured_report
                        logger.info(
                            "Captured report from write_report tool",
                            length=len(captured_report),
                        )

            elif isinstance(event, ToolCall):
                logger.debug(
                    "Tool call", tool=event.tool_name, kwargs=event.tool_kwargs
                )
                results["events"].append(
                    {
                        "type": "tool_call",
                        "tool": event.tool_name,
                        "kwargs": event.tool_kwargs,
                    }
                )

        results["final_state"] = {
            "report_content": results.get("report_content", ""),
            "captured_from_events": True,
        }

        if not results["report_content"]:
            try:
                if hasattr(self.workflow, "context") and hasattr(
                    self.workflow.context, "store"
                ):
                    final_state = await self.workflow.context.store.get("state")
                    results["final_state"] = final_state
                    results["report_content"] = final_state.get("report_content", "")
                elif hasattr(self.workflow, "store"):
                    final_state = await self.workflow.store.get("state")
                    results["final_state"] = final_state
                    results["report_content"] = final_state.get("report_content", "")
            except Exception as e:
                logger.error(
                    "Could not retrieve final state from workflow", error=str(e)
                )
                results["report_content"] = (
                    "Workflow completed but final state could not be retrieved."
                )

        if output_path:
            self._save_results(results, output_path)

        logger.info(
            "Research workflow completed", report_length=len(results["report_content"])
        )
        return results

    def _save_results(self, results: Dict[str, Any], output_path: Path) -> None:
        """Save research results to file."""
        try:
            import json

            output_path.parent.mkdir(parents=True, exist_ok=True)

            if output_path.suffix.lower() == ".json":
                with open(output_path, "w") as f:
                    json.dump(results, f, indent=2, default=str)
            else:
                content = f"# Research Report\n\n**Query:** {results['query']}\n\n"
                content += f"## Report Content\n\n{results['report_content']}\n\n"
                content += "## Research Notes\n\n"

                for title, notes in (
                    results["final_state"].get("research_notes", {}).items()
                ):
                    content += f"### {title}\n{notes}\n\n"

                content += "## Review\n\n"
                content += results["final_state"].get("review", "No review available")

                with open(output_path, "w") as f:
                    f.write(content)

            logger.info("Results saved", path=str(output_path))

        except Exception as e:
            logger.error("Failed to save results", error=str(e), path=str(output_path))


def run_research_sync(query: str, output_path: Optional[Path] = None) -> Dict[str, Any]:
    """Synchronous wrapper for running research."""
    service = ResearchAgentService()
    return asyncio.run(service.run_research(query, output_path))
