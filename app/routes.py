import os
import re
import time
import logging
from fastapi import APIRouter, HTTPException
from typing import List

from app.models import AgentRequest, AgentResponse, Task, TaskStatus, ReviewResult
from app.services.llm_service import LLMService
from app.services.doc_service import DocService
from app.core.assumptions import AssumptionEngine
from app.core.planner import Planner
from app.core.executor import Executor
from app.core.reviewer import Reviewer

# Configure routing logger
logger = logging.getLogger("document_agent.routes")
router = APIRouter()

# Initialize shared singleton services
llm_service = LLMService()
doc_service = DocService()

# Initialize core agents
assumption_engine = AssumptionEngine(llm_service)
planner = Planner(llm_service)
executor = Executor(llm_service)
reviewer = Reviewer(llm_service)

def sanitize_filename(name: str) -> str:
    """Creates a filesystem-safe lowercase filename from the prompt."""
    cleaned = re.sub(r"[^\w\s-]", "", name).strip()
    cleaned = re.sub(r"[-\s]+", "_", cleaned)
    return cleaned[:40].lower() or "document"

@router.post("/agent", response_model=AgentResponse)
async def generate_document_endpoint(payload: AgentRequest):
    workflow_log = []
    errors = []
    start_time = time.time()
    request_str = payload.request.strip()

    if not request_str:
        raise HTTPException(status_code=400, detail="The 'request' parameter cannot be empty.")

    workflow_log.append("Started agent execution workflow.")
    logger.info(f"Processing new document request: '{request_str[:60]}...'")

    try:
        # Step 1: Generate assumptions, audience, and tone
        workflow_log.append("Executing Step 1: Generating assumptions, tone, and audience.")
        metadata = assumption_engine.generate_assumptions(request_str)
        assumptions = metadata.get("assumptions", [])
        tone = metadata.get("tone", "Professional")
        audience = metadata.get("audience", "Stakeholders")
        workflow_log.append(f"Metadata generated. Audience: {audience}, Tone: {tone}, Assumptions: {len(assumptions)}")

        # Step 2: Generate execution plan (tasks list)
        workflow_log.append("Executing Step 2: Creating dynamic execution plan.")
        tasks = planner.generate_plan(request_str, assumptions, tone, audience)
        if not tasks:
            raise ValueError("Planner failed to generate any tasks.")
        workflow_log.append(f"Plan generated with {len(tasks)} sections/tasks.")

        # Step 3: Execute tasks sequentially (generate text content)
        workflow_log.append("Executing Step 3: Generating section content sequentially.")
        previous_content = ""
        for task in tasks:
            task_start_msg = f"Writing section: '{task.title}'"
            workflow_log.append(task_start_msg)
            try:
                content = executor.execute_task(request_str, assumptions, tone, audience, task, previous_content)
                # Accumulate content for context window coherence
                previous_content += f"\n\n## {task.title}\n{content}"
            except Exception as e:
                errors.append(f"Task {task.id} failed: {str(e)}")
                workflow_log.append(f"Error writing section '{task.title}': {str(e)}")
                task.status = TaskStatus.FAILED
                task.error = str(e)
                # Keep going to try and build what we can, or abort
                continue

        # Step 4: Write initial document
        workflow_log.append("Executing Step 4: Compiling generated contents into initial DOCX file.")
        sanitized_name = sanitize_filename(request_str)
        timestamp = int(time.time())
        output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "outputs"))
        os.makedirs(output_dir, exist_ok=True)
        docx_path = os.path.join(output_dir, f"{sanitized_name}_{timestamp}.docx")
        
        doc_service.generate_document(docx_path, request_str, tone, audience, tasks)
        workflow_log.append(f"Initial document generated at: {docx_path}")

        # Step 5: Reflection / Quality Check Loop
        workflow_log.append("Executing Step 5: Initiating self-reflection and quality check loop.")
        review_runs = 0
        max_review_runs = 3
        document_approved = False
        issues_logged = []

        while not document_approved and review_runs < max_review_runs:
            review_runs += 1
            workflow_log.append(f"Running reflection review check (Attempt {review_runs}/{max_review_runs}).")
            
            review_result = reviewer.review_document(request_str, tone, audience, tasks)
            
            if review_result.approved or not review_result.issues:
                workflow_log.append("Review passed. No quality issues identified.")
                document_approved = True
            else:
                issue_count = len(review_result.issues)
                msg = f"Review failed. Found {issue_count} quality issue(s)."
                workflow_log.append(msg)
                logger.warning(msg)
                
                # Perform targeted repair on affected sections only
                for issue in review_result.issues:
                    issue_msg = f"Repairing section '{issue.task_id}' (Issue: {issue.issue_type}): {issue.description}"
                    workflow_log.append(issue_msg)
                    issues_logged.append(f"Attempt {review_runs}: {issue.task_id} -> {issue.description}")
                    
                    # Find task in list
                    target_task = next((t for t in tasks if t.id == issue.task_id), None)
                    if target_task:
                        try:
                            executor.repair_task(
                                request=request_str,
                                tone=tone,
                                audience=audience,
                                task=target_task,
                                issue_description=issue.description,
                                repair_instruction=issue.repair_instruction
                            )
                        except Exception as repair_err:
                            errors.append(f"Repair of task {issue.task_id} failed: {str(repair_err)}")
                            workflow_log.append(f"Error repairing task {issue.task_id}: {str(repair_err)}")
                    else:
                        workflow_log.append(f"Warning: Target task {issue.task_id} not found for repair.")

                # Rebuild document with updated/repaired sections
                workflow_log.append("Rebuilding document with repaired sections.")
                doc_service.generate_document(docx_path, request_str, tone, audience, tasks)
                workflow_log.append(f"Updated document written to: {docx_path}")

        if not document_approved:
            workflow_log.append("Review loop finished. Document has unresolved quality issues, but compilation succeeded.")
        else:
            workflow_log.append("Review loop finished. Document successfully finalized and approved.")

        # Calculate time taken
        elapsed = time.time() - start_time
        workflow_log.append(f"Agent finished in {elapsed:.2f} seconds.")

        return AgentResponse(
            success=len(errors) == 0,
            request=request_str,
            assumptions=assumptions,
            tone=tone,
            audience=audience,
            tasks=tasks,
            docx_path=docx_path,
            workflow_log=workflow_log,
            review_runs=review_runs,
            errors=errors
        )

    except Exception as e:
        logger.exception("Agent workflow crashed.")
        elapsed = time.time() - start_time
        workflow_log.append(f"Agent crashed after {elapsed:.2f} seconds.")
        raise HTTPException(
            status_code=500,
            detail={
                "message": f"Agent workflow crashed: {str(e)}",
                "workflow_log": workflow_log,
                "errors": errors + [str(e)]
            }
        )
