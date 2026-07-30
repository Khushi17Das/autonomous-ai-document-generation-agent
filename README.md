# Autonomous AI Document Generation Agent

A production-ready, lightweight FastAPI backend that implements an autonomous document-generation agent. It dynamically plans, writes, self-checks, and refines professional Microsoft Word (`.docx`) documents from natural language requests.

## 🚀 Key Features

- **Assumption Engine**: Automatically expands sparse prompts with logical business context, identifying target audience, tone, and scoping constraints.
- **Dynamic Task Planner**: Uses the LLM to design a logical document structure (tasks) custom-tailored to the prompt.
- **Cohesive Content Writer**: Generates rich content section-by-section, utilizing memory of preceding sections to maintain smooth transitions.
- **Reflection / Self-Check (Reviewer)**: Validates the document against key metrics (missing sections, empty headings, poor formatting, missing conclusions).
- **Targeted Repair Loop**: If the reviewer flags quality issues, only the affected sections are regenerated and replaced, conserving tokens and preventing content loss.
- **Professional Formatting**: Converts generated markdown directly into native Microsoft Word elements (proper header levels, margins, bold text, list bullets, and structured tables with alternate row shading).
- **Dual LLM Provider Support**: Fully compatible with both **Groq API** and **Gemini API**.

---

## 📁 Project Structure

app/
├── __init__.py
├── main.py                  # FastAPI setup, logging config, and health checks
├── routes.py                # API router containing the POST /agent orchestrator
├── models.py                # Unified Pydantic schemas (Request, Response, Task, Review)
├── prompts.py               # Standardized LLM prompts (planner, executor, reviewer, repair)
├── core/
│   ├── __init__.py
│   ├── assumptions.py       # Assumption Engine (expands incomplete requests)
│   ├── planner.py           # Dynamic Planner (creates section-wise execution plan)
│   ├── executor.py          # Sequential Executor (generates & repairs document sections)
│   └── reviewer.py          # Self-Reflection Quality Reviewer
└── services/
    ├── __init__.py
    ├── llm_service.py       # Groq & Gemini API integration
    └── doc_service.py       # Converts markdown into professionally formatted DOCX

outputs/                     # Generated Microsoft Word documents

assets/                      # README images & screenshots
├── project-structure.png
├── api-running.png
├── generated-docx.png
└── review-workflow.png

requirements.txt             # Project dependencies
test_api.py                  # Diagnostic API testing script
README.md                    # Project documentation
.env.example                 # Environment variable template
.gitignore                   # Git ignore rules
LICENSE                      # MIT License

---

## 🏛️ Architecture Diagram

```text
                User Request
                     │
                     ▼
             FastAPI Router
                     │
                     ▼
          Assumption Engine
                     │
                     ▼
            Dynamic Planner
                     │
                     ▼
         Sequential Executor
                     │
                     ▼
          DOCX Compilation
                     │
                     ▼
         Self-Reflection Review
             │             │
             │ Pass        │ Fail
             ▼             ▼
      Final Document   Section Repair
             ▲             │
             └─────────────┘
```

The router orchestrates the complete workflow. Each module has a single responsibility, making the architecture lightweight, modular, and easy to maintain.

---

## 🛠️ Tech Stack

| Category | Technologies |
|----------|--------------|
| Backend | FastAPI, Python |
| AI Models | Groq API, Google Gemini |
| Document Generation | python-docx |
| Validation | Pydantic |
| Environment | python-dotenv |
| HTTP Client | httpx |
| Server | Uvicorn |
| Testing | requests |
| Version Control | Git & GitHub |

## 🛠️ Setup & Running

### 1. Install Dependencies
Ensure you have Python 3.9+ installed. Run:
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
Copy `.env.example` to `.env`:
```bash
copy .env.example .env
```
Open `.env` and fill in your details:
```env
LLM_PROVIDER=groq  # or 'gemini'
GROQ_API_KEY=gsk_your_groq_key_here
# GEMINI_API_KEY=your_gemini_key_here
```

### 3. Run the FastAPI Application
Start the uvicorn development server:
```bash
uvicorn app.main:app --reload
```
The interactive API documentation is available at `http://127.0.0.1:8000/docs`.

### 4. Run Diagnostic Tests
In a separate terminal, run the automated client to trigger two example generation requests:
```bash
python test_api.py
```

---

## 🔄 API Workflow

```text
Client
   │
POST /agent
   │
   ▼
Assumption Engine
   │
   ▼
Planner
   │
   ▼
Executor
   │
   ▼
DOCX Generator
   │
   ▼
Reviewer
   │
Pass / Repair Loop
   │
   ▼
JSON Response + DOCX File
```

## 📝 Sample API request & Response

### Request
`POST http://127.0.0.1:8000/agent`
```json
{
  "request": "A business proposal for implementing an AI customer service chatbot for an e-commerce store."
}
```

### Response
```json
{
  "success": true,
  "request": "A business proposal for implementing an AI customer service chatbot for an e-commerce store.",
  "assumptions": [
    "The e-commerce store is experiencing high volume off-hours support tickets.",
    "Goal is to reduce customer response time while keeping implementation cost low."
  ],
  "tone": "Professional and Persuasive",
  "audience": "E-commerce executive team",
  "tasks": [
    {
      "id": "task_1",
      "title": "Executive Summary",
      "status": "completed",
      "content": "## Executive Summary\nImplementing an AI chatbot helps...",
      "error": null
    }
    // ... other tasks
  ],
  "docx_path": "outputs/generated_document.docx",
  "workflow_log": [
    "Started agent execution workflow.",
    "Executing Step 1: Generating assumptions, tone, and audience.",
    "Executing Step 2: Creating dynamic execution plan.",
    "Executing Step 3: Generating section content sequentially.",
    "Executing Step 4: Compiling generated contents into initial DOCX file.",
    "Executing Step 5: Initiating self-reflection and quality check loop.",
    "Running reflection review check (Attempt 1/3).",
    "Review passed. No quality issues identified.",
    "Review loop finished. Document successfully finalized and approved."
  ],
  "review_runs": 1,
  "errors": []
}
```

---

## 📷 Screenshots

### 📁 Project Structure

<p align="center">
  <img src="assets/project-structure.png" alt="Project Structure" width="900">
</p>

*VS Code project structure showing the modular architecture of the Autonomous AI Document Generation Agent.*

---

### 🚀 API Running

<p align="center">
  <img src="assets/api-running.png" alt="API Running" width="900">
</p>

*FastAPI server running locally with the diagnostic script executing end-to-end document generation requests.*

---

### 📄 Generated Word Document

<p align="center">
  <img src="assets/generated-docx.png" alt="Generated Word Document" width="900">
</p>

*Sample professionally formatted Microsoft Word document generated automatically by the agent.*

---

## 💡 Interview Discussion Points

### 1. Architectural Decisions
- **Unified Schema Model (`app/models.py`)**: Merged related Pydantic models to prevent a proliferation of 5-line schema files, matching the requirement to keep the design consolidated and readable.
- **Document Rebuilder (`app/services/doc_service.py`)**: Instead of complex XML modifications which are fragile and prone to file corruption, the `DocService` compiles the document from the list of tasks. When the Reviewer flags a section, the Executor regenerates ONLY that section's text, and `DocService` quickly rebuilds the file using cached text. This achieves the "repair only affected sections" goal safely.
- **Stateless & Robust Agent**: Each execution cycle passes context and preceding sections through the LLM. This prevents token bloat and keeps CPU/memory footprint tiny, as the server doesn't hold long-lived stateful agent objects.

### 2. Tradeoffs Made
- **Markdown-to-Word Parsing**: Written custom light parsing in Python instead of importing heavy pandoc wrappers. This simplifies deployment on target Windows systems, but means it handles only standard markdown (headings, bold, lists, and tables).
- **Sequential Write Execution**: Writing is done sequentially rather than in parallel. While parallel writing would be faster, it degrades context awareness. Sequential execution lets subsequent sections know exactly what was written in preceding sections, avoiding content duplication.

### 3. Future Improvements
- **Document Templates**: Adding support for company-branded Word templates (.dotx) to inherit custom colors, headers, and footers.
- **Hybrid Content Caching**: Adding cache layers for sections that have not changed, reducing LLM calls even further if the user modifies prompts.
- **Async Execution / WebSockets**: Switching standard routes to async endpoints with progress bar pushes using WebSockets for very long document generations.
