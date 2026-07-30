import logging
from typing import Dict, Any, List
from app.models import ExecutionPlan
from app.services.llm_service import LLMService
from app.prompts import ASSUMPTION_PROMPT

logger = logging.getLogger("document_agent.assumptions")

class AssumptionEngine:
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service

    def generate_assumptions(self, request: str) -> Dict[str, Any]:
        """Analyzes a sparse request and returns assumptions, audience, and tone."""
        logger.info(f"Analyzing prompt for assumptions: '{request[:60]}...'")
        
        prompt = f"User Request: {request}"
        try:
            # Generate JSON structured metadata
            result = self.llm.generate_json(prompt, system_prompt=ASSUMPTION_PROMPT)
            logger.info("Successfully generated document assumptions, audience, and tone.")
            logger.debug(f"Assumptions output: {result}")
            return result
        except Exception as e:
            logger.error(f"Assumption generation failed, using defaults: {str(e)}")
            # Fallback values if API fails or parsing breaks
            return {
                "assumptions": [
                    "The document should outline core goals and implementation steps.",
                    "Written for general professional review with clear actionable items."
                ],
                "audience": "Professional stakeholders",
                "tone": "Professional and Informative"
            }
