import logging
from typing import List
from app.models import Task, ReviewResult, ReviewIssue
from app.services.llm_service import LLMService
from app.prompts import REVIEWER_PROMPT

logger = logging.getLogger("document_agent.reviewer")

class Reviewer:
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service

    def review_document(self, request: str, tone: str, audience: str, tasks: List[Task]) -> ReviewResult:
        """Inspects the generated document structure and content for quality issues."""
        logger.info("Starting self-reflection review of generated content...")
        
        # Build raw document view for the LLM reviewer
        doc_representation = []
        for t in tasks:
            content_snippet = t.content or "[Empty Section]"
            doc_representation.append(f"Section ID: {t.id}\nTitle: {t.title}\nContent:\n{content_snippet}\n====================")
        
        full_text = "\n\n".join(doc_representation)
        
        prompt = (
            f"User Document Request: {request}\n"
            f"Tone: {tone}\n"
            f"Audience: {audience}\n\n"
            f"GENERATED DOCUMENT CONTENT:\n"
            f"--------------------\n"
            f"{full_text}\n"
            f"--------------------\n"
        )

        try:
            # Generate structured review feedback
            result_dict = self.llm.generate_json(prompt, system_prompt=REVIEWER_PROMPT)
            
            # Map dict to ReviewResult
            issues = []
            for issue_dict in result_dict.get("issues", []):
                # Ensure the task_id exists in our plan
                task_id = issue_dict.get("task_id")
                valid_task = any(t.id == task_id for t in tasks)
                if not valid_task:
                    logger.warning(f"Reviewer returned an invalid task_id: '{task_id}'. Skipping issue.")
                    continue
                
                issues.append(
                    ReviewIssue(
                        task_id=task_id,
                        issue_type=issue_dict.get("issue_type", "poor_formatting"),
                        description=issue_dict.get("description", "Quality issue found."),
                        repair_instruction=issue_dict.get("repair_instruction", "Rewrite to fix quality.")
                    )
                )

            review_result = ReviewResult(
                approved=result_dict.get("approved", True) if issues else True, # If no valid issues, approve
                issues=issues,
                general_feedback=result_dict.get("general_feedback")
            )
            
            if review_result.approved:
                logger.info("Document successfully approved by self-reflection check!")
            else:
                logger.warning(f"Document failed review check with {len(issues)} issues.")
            
            return review_result

        except Exception as e:
            logger.exception("Reviewer encountered an error. Falling back to default approved=True.")
            # Fallback to approve the document if LLM or parsing fails to avoid blocking the workflow
            return ReviewResult(
                approved=True,
                issues=[],
                general_feedback=f"Reviewer failed to run: {str(e)}. Defaulting to approved."
            )
