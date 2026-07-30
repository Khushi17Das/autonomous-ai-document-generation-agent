import logging
from app.models import Task, TaskStatus
from app.services.llm_service import LLMService
from app.prompts import EXECUTOR_PROMPT, REPAIR_PROMPT

logger = logging.getLogger("document_agent.executor")

class Executor:
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service

    def execute_task(self, request: str, assumptions: list[str], tone: str, audience: str, task: Task, previous_content: str) -> str:
        """Executes a single task by writing professional markdown content for its section."""
        logger.info(f"Executing task: {task.id} - '{task.title}'")
        task.status = TaskStatus.RUNNING
        
        # Populate prompt variables
        prompt = EXECUTOR_PROMPT.format(
            request=request,
            audience=audience,
            tone=tone,
            assumptions=", ".join(assumptions),
            previous_content=previous_content if previous_content else "No previous content yet. This is the first section.",
            section_title=task.title,
            section_description=task.description
        )

        try:
            content = self.llm.generate_text(prompt)
            task.content = content
            task.status = TaskStatus.COMPLETED
            logger.info(f"Completed task: {task.id}")
            return content
        except Exception as e:
            logger.exception(f"Failed executing task: {task.id}")
            task.status = TaskStatus.FAILED
            task.error = str(e)
            raise e

    def repair_task(self, request: str, tone: str, audience: str, task: Task, issue_description: str, repair_instruction: str) -> str:
        """Repairs a single section's content using reviewer feedback, leaving other sections untouched."""
        logger.info(f"Repairing task: {task.id} - '{task.title}' due to quality issue...")
        task.status = TaskStatus.RUNNING

        prompt = REPAIR_PROMPT.format(
            request=request,
            tone=tone,
            audience=audience,
            current_content=task.content or "",
            issue_description=issue_description,
            repair_instruction=repair_instruction
        )

        try:
            repaired_content = self.llm.generate_text(prompt)
            task.content = repaired_content
            task.status = TaskStatus.COMPLETED
            logger.info(f"Successfully repaired task: {task.id}")
            return repaired_content
        except Exception as e:
            logger.exception(f"Failed repairing task: {task.id}")
            task.status = TaskStatus.FAILED
            task.error = str(e)
            raise e
