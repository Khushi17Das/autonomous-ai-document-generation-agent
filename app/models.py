from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class Task(BaseModel):
    id: str = Field(..., description="Unique task identifier, e.g., 'task_1'")
    title: str = Field(..., description="Title of the section, e.g., 'Executive Summary'")
    description: str = Field(..., description="What this task/section should cover")
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    content: Optional[str] = Field(default=None, description="Generated markdown/text content for this section")
    error: Optional[str] = Field(default=None, description="Error message if task execution failed")

class ExecutionPlan(BaseModel):
    assumptions: List[str] = Field(default_factory=list, description="Reasonable assumptions made due to incomplete user request")
    audience: str = Field(..., description="Target audience for the document")
    tone: str = Field(..., description="Tone of the document, e.g., professional, formal, persuasive")
    tasks: List[Task] = Field(..., description="Sequential list of tasks to generate sections of the document")

class ReviewIssue(BaseModel):
    task_id: str = Field(..., description="ID of the task/section with issues")
    issue_type: str = Field(..., description="E.g., missing_section, empty_heading, poor_formatting, missing_conclusion")
    description: str = Field(..., description="Explanation of the issue found")
    repair_instruction: str = Field(..., description="Specific prompt instructing the executor how to fix this section")

class ReviewResult(BaseModel):
    approved: bool = Field(..., description="True if document passes all quality checks, False if repair is needed")
    issues: List[ReviewIssue] = Field(default_factory=list, description="List of issues that need to be resolved")
    general_feedback: Optional[str] = Field(default=None)

class AgentRequest(BaseModel):
    request: str = Field(..., description="User prompt describing the document to generate")

class AgentResponse(BaseModel):
    success: bool
    request: str
    assumptions: List[str]
    tone: str
    audience: str
    tasks: List[Task]
    docx_path: str
    workflow_log: List[str]
    review_runs: int
    errors: List[str] = Field(default_factory=list)
