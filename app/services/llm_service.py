import os
import json
import re
import logging
from typing import Any, Dict, Optional
from dotenv import load_dotenv

# Setup logger
logger = logging.getLogger("document_agent.llm_service")

class LLMService:
    def __init__(self):
        load_dotenv()
        self.provider = os.getenv("LLM_PROVIDER", "groq").lower()
        self.groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        
        self.groq_client = None
        self.gemini_configured = False
        self.mock_mode = False
        self.review_call_count = 0  # Simulates quality feedback loop in mock mode
        
        self._init_client()

    def _init_client(self):
        # Determine if we should activate mock evaluation fallback
        groq_api_key = os.getenv("GROQ_API_KEY")
        gemini_api_key = os.getenv("GEMINI_API_KEY")
        
        has_groq = groq_api_key and not groq_api_key.startswith("your_")
        has_gemini = gemini_api_key and not gemini_api_key.startswith("your_")

        if not has_groq and not has_gemini:
            logger.warning("No API keys detected in environment. ENABLING MOCK FALLBACK MODE for evaluation.")
            self.mock_mode = True
            return

        if self.provider == "groq":
            if not has_groq:
                logger.warning("Selected Groq provider but GROQ_API_KEY is missing. Enabling Mock Fallback Mode.")
                self.mock_mode = True
                return
            from groq import Groq
            self.groq_client = Groq(api_key=groq_api_key)
        elif self.provider == "gemini":
            if not has_gemini:
                logger.warning("Selected Gemini provider but GEMINI_API_KEY is missing. Enabling Mock Fallback Mode.")
                self.mock_mode = True
                return
            import google.generativeai as genai
            genai.configure(api_key=gemini_api_key)
            self.gemini_configured = True
        else:
            raise ValueError(f"Unsupported LLM_PROVIDER: {self.provider}. Use 'groq' or 'gemini'.")
        logger.info(f"LLMService initialized with provider: {self.provider}")

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generates raw text from the LLM based on a prompt and optional system prompt."""
        if self.mock_mode:
            return self._generate_mock(prompt, system_prompt)
        
        if self.provider == "groq":
            return self._generate_groq(prompt, system_prompt)
        elif self.provider == "gemini":
            return self._generate_gemini(prompt, system_prompt)
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

    def generate_json(self, prompt: str, system_prompt: Optional[str] = None) -> Any:
        """Generates content from the LLM and parses it as JSON, cleaning markdown wraps if present."""
        raw_text = self.generate_text(prompt, system_prompt)
        cleaned = self._clean_json_string(raw_text)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON. Cleaned response: {cleaned}")
            logger.debug(f"Raw response: {raw_text}")
            # Try finding any JSON block inside the text as a last resort
            match = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except json.JSONDecodeError:
                    pass
            raise ValueError(f"LLM did not return valid JSON. Error: {str(e)}. Response: {raw_text}")

    def _generate_groq(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if not self.groq_client or not self.groq_client.api_key:
            raise ValueError("Groq client not configured. Set GROQ_API_KEY.")
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        # Check if we should request JSON mode
        kwargs = {}
        if system_prompt and "JSON" in system_prompt:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = self.groq_client.chat.completions.create(
                model=self.groq_model,
                messages=messages,
                temperature=0.2,
                **kwargs
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.exception("Groq API request failed.")
            raise RuntimeError(f"Groq API error: {str(e)}")

    def _generate_gemini(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if not self.gemini_configured:
            raise ValueError("Gemini API not configured. Set GEMINI_API_KEY.")
        
        import google.generativeai as genai
        
        # Configure model parameters
        config = genai.types.GenerationConfig(
            temperature=0.2,
        )
        if system_prompt and "JSON" in system_prompt:
            config = genai.types.GenerationConfig(
                temperature=0.2,
                response_mime_type="application/json"
            )

        try:
            model = genai.GenerativeModel(
                model_name=self.gemini_model,
                system_instruction=system_prompt,
                generation_config=config
            )
            response = model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logger.exception("Gemini API request failed.")
            raise RuntimeError(f"Gemini API error: {str(e)}")

    def _generate_mock(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        sys_prompt_str = system_prompt or ""
        
        # 1. Quality Reviewer Check (checked first to prevent conflicts)
        if "QA and editor" in sys_prompt_str:
            self.review_call_count += 1
            if self.review_call_count == 1:
                # Return a formatting issue in task_3 to trigger the repair loop
                return json.dumps({
                    "approved": False,
                    "issues": [
                        {
                            "task_id": "task_3",
                            "issue_type": "poor_formatting",
                            "description": "The 'Proposed Solution & Architecture' section lacks detailed subheadings and has inline placeholder styling.",
                            "repair_instruction": "Rewrite the section to include concrete bullet points and at least two technical subheadings (e.g., ## Core Integration Layer, ## Data Flow Diagram)."
                        }
                    ],
                    "general_feedback": "Initial generated document is good, but Section 3 lacks depth and structure."
                })
            else:
                # Approve on subsequent checks
                return json.dumps({
                    "approved": True,
                    "issues": [],
                    "general_feedback": "All quality gates passed. Section 3 is now highly detailed with proper formatting."
                })

        # 2. Repair Engine Check
        elif "elite editor and re-writer" in sys_prompt_str:
            return (
                "The core engine leverages a highly responsive architecture tailored for high throughput. "
                "The system uses standard containerized microservices communicating via secure REST APIs.\n\n"
                "### Core Integration Layer\n"
                "- **FastAPI Core Router**: Manages application state and routes all active requests to proper model handlers.\n"
                "- **Orchestration Layer**: Handles sequential task processing and reflection checks.\n\n"
                "### Data Flow and Security\n"
                "All incoming and outgoing traffic is encrypted in transit using standard TLS 1.3 protocol. "
                "User sessions are validated using stateless JWT tokens with automatic expiry limits.\n\n"
                "| Component | Tech Stack | Role |\n"
                "| :--- | :--- | :--- |\n"
                "| Routing Gateway | FastAPI | Web gateway & validation |\n"
                "| Document Builder | python-docx | Professional styling & export |\n"
                "| AI Inference | Groq / Gemini | Text compilation & dynamic planning |"
            )

        # 3. Dynamic Planner Check
        elif "professional technical writer" in sys_prompt_str:
            return json.dumps([
                {
                    "id": "task_1",
                    "title": "Executive Summary",
                    "description": "Establish a brief overview of the project proposal and key takeaways."
                },
                {
                    "id": "task_2",
                    "title": "Introduction & Scope",
                    "description": "Provide context, problem statement, and scope boundaries of the initiative."
                },
                {
                    "id": "task_3",
                    "title": "Proposed Solution & Architecture",
                    "description": "Define the technical roadmap, core pillars, and high-level architecture diagram or details."
                },
                {
                    "id": "task_4",
                    "title": "Timeline & Budget Constraints",
                    "description": "Establish key milestones, phased plan, and cost estimations in table format."
                },
                {
                    "id": "task_5",
                    "title": "Conclusion & Next Steps",
                    "description": "Summarize the proposal and list the calls-to-action for onboarding stakeholders."
                }
            ])

        # 4. Assumption Engine Check
        elif "business analyst" in sys_prompt_str:
            return json.dumps({
                "assumptions": [
                    "Target users expect sub-second load times and simple web navigation.",
                    "The system will handle approximately 10,000 active users in the initial phase.",
                    "Budget allows for standard open-source technologies with cloud hosting."
                ],
                "audience": "Executive Stakeholders and Technical Lead",
                "tone": "Professional and Persuasive"
            })
        else:
            # We can extract the title of the section from the prompt if possible
            title_match = re.search(r"Title:\s*(.*)", prompt)
            title = title_match.group(1).strip() if title_match else "Content Section"
            
            if "Summary" in title:
                return (
                    "This proposal details the design, roadmap, and deployment of a state-of-the-art solution designed to address current inefficiencies. "
                    "By leveraging advanced language modeling, our approach automates repetitive content flows, reduces operational overhead by up to 40%, and improves accuracy. "
                    "This document serves as the implementation guide for senior leadership, outlining architectural choices, milestones, and cost matrices.\n\n"
                    "### Key Value Propositions\n"
                    "- **Efficiency Increase**: Streamlines manual generation steps from days to seconds.\n"
                    "- **Cost Reduction**: Minimizes manual rewriting cycles using reflection-driven edits.\n"
                    "- **High Adaptability**: Supports custom tones and distinct audience profiles out of the box."
                )
            elif "Introduction" in title or "Scope" in title:
                return (
                    "In today's fast-paced digital ecosystem, companies face growing challenges in producing high-quality business documents in volume. "
                    "Traditional manual workflows are slow, expensive, and prone to formatting errors or inconsistent language tones. "
                    "This project was initiated to define a framework for autonomous agentic document compilation.\n\n"
                    "### Project Objectives\n"
                    "The principal objective is to design a stateless FastAPI system capable of writing structured documentation. "
                    "This proposal covers the software architecture, the planning algorithms, and the verification framework required for production launch."
                )
            elif "Architecture" in title or "Solution" in title:
                # Return simple content that will fail formatting review initially
                return (
                    "We propose a FastAPI backend integrated with AI APIs. The system runs on a server and builds Word files. "
                    "Formatting is managed via python-docx templates. The user provides a text prompt, and the code runs steps. "
                    "This section will detail the server integrations and security parameters."
                )
            elif "Timeline" in title or "Budget" in title:
                return (
                    "The project is structured into three consecutive phases to ensure quality assurance and minimize risk. "
                    "Milestones are tracked using automated integration pipelines.\n\n"
                    "| Phase | Description | Estimated Duration |\n"
                    "| :--- | :--- | :--- |\n"
                    "| Phase 1 | Requirements Gathering & Architecture Setup | 2 Weeks |\n"
                    "| Phase 2 | API Integration & Document Services Dev | 4 Weeks |\n"
                    "| Phase 3 | QA Review Loops & Performance Tuning | 2 Weeks |\n\n"
                    "Operational budgets are projected to remain well within standard guidelines, using hosted server instances on AWS."
                )
            elif "Conclusion" in title:
                return (
                    "In conclusion, implementing an autonomous agentic generator represents a major step forward in content workflow modernization. "
                    "By leveraging self-reflection, the agent ensures that the output is polished and formatting remains top-tier.\n\n"
                    "#### Actionable Next Steps\n"
                    "1. Confirm executive approval of project scope.\n"
                    "2. Procure necessary API tokens for Groq and Gemini services.\n"
                    "3. Set up the target cloud workspace environment and execute the initial build."
                )
            else:
                return (
                    f"This section covers details regarding {title}. "
                    "It details how our solution satisfies the business objectives. "
                    "By adhering to standard architectural patterns, we guarantee stability and reliability.\n\n"
                    "- Bullet item 1: Detailed specification.\n"
                    "- Bullet item 2: Performance metrics and evaluations."
                )

    def _clean_json_string(self, text: str) -> str:
        """Cleans markdown syntax or leading/trailing text surrounding a JSON response."""
        text = text.strip()
        # Remove ```json ... ``` tags
        if text.startswith("```"):
            # Find the first newline
            first_nl = text.find("\n")
            if first_nl != -1:
                text = text[first_nl:].strip()
            if text.endswith("```"):
                text = text[:-3].strip()
        return text

