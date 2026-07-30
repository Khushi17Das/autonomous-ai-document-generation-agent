import logging
from typing import List, Dict, Any
from app.models import Task, TaskStatus
from app.services.llm_service import LLMService
from app.prompts import PLANNER_PROMPT

logger = logging.getLogger("document_agent.planner")

class Planner:
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service

    def generate_plan(self, request: str, assumptions: List[str], tone: str, audience: str) -> List[Task]:
        """Creates a sequential outline of tasks (document sections) to write."""
        logger.info("Generating dynamic execution plan...")
        
        # Construct the context prompt for the LLM
        prompt = (
            f"User Document Request: {request}\n"
            f"Assumptions: {', '.join(assumptions)}\n"
            f"Tone: {tone}\n"
            f"Audience: {audience}\n"
        )

        try:
            raw_tasks = self.llm.generate_json(prompt, system_prompt=PLANNER_PROMPT)
            
            if not isinstance(raw_tasks, list):
                raise ValueError("Planner output is not a JSON list.")

            tasks = []
            for item in raw_tasks:
                tasks.append(
                    Task(
                        id=item.get("id", f"task_{len(tasks) + 1}"),
                        title=item.get("title", "Untitled Section"),
                        description=item.get("description", "Write document section content."),
                        status=TaskStatus.PENDING
                    )
                )
            logger.info(f"Execution plan created with {len(tasks)} tasks.")
            return tasks
        except Exception as e:
            logger.error(f"Planner failed, fallback outline used: {str(e)}")
            # Robust fallback outline
            return [
                Task(id="task_1", title="Executive Summary", description="Generate a high-level summary of the proposal."),
                Task(id="task_2", title="Introduction & Purpose", description="Introduce the core topic, context, and goals."),
                Task(id="task_3", title="Implementation details", description="Explain the technical and operational roadmap."),
                Task(id="task_4", title="Conclusion", description="Summarize the plan and next steps.")
            ]
