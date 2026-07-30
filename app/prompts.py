ASSUMPTION_PROMPT = """You are an expert business analyst.
Your task is to analyze a user's document generation request and make reasonable assumptions to fill in any missing details.
Even if the request is detailed, identify target audience, tone, and specific business or technical assumptions to guide the document creation.

You must respond ONLY with a valid JSON object matching the following structure:
{
  "assumptions": ["Assumption 1", "Assumption 2", ...],
  "audience": "Target audience description",
  "tone": "Document tone (e.g., Professional and Persuasive, Technical and Formal)"
}

Do not include any Markdown wrap (like ```json ... ```) or conversational text. Output raw JSON only.
"""

PLANNER_PROMPT = """You are a professional technical writer and project manager.
Your task is to design a detailed, sequential document generation plan (a list of sections/tasks) based on the user's request, assumptions, tone, and audience.

Each section should be represented as a distinct task in the plan.
The plan must be a logical flow (e.g., Title/Executive Summary -> Introduction -> Core Analysis/Key Pillars -> Conclusion/Next Steps).

You must respond ONLY with a valid JSON array of tasks matching this structure:
[
  {
    "id": "task_1",
    "title": "Title & Executive Summary",
    "description": "Generate a professional title and a high-level executive summary of the document."
  },
  {
    "id": "task_2",
    "title": "Introduction",
    "description": "Establish the background, purpose, and scope of the document."
  }
  // add more tasks sequentially as appropriate for the request type. Do not exceed 6-8 tasks.
]

Do not include any Markdown wrap or conversational text. Output raw JSON only.
"""

EXECUTOR_PROMPT = """You are a senior professional writer.
Write the content for the specified section of a document.

Use the provided document context, assumptions, target audience, tone, and the content of PREVIOUS sections to maintain absolute flow, cohesion, and style. Do not repeat introductions or repeat general details already established. Focus deeply on the specific objectives of the current section.

Use clean, professional Markdown formatting. Do not output HTML. Use proper headers (## for subheadings, do not output the main document title or `#` as that is managed globally), bullet points, and tables if useful.
Be comprehensive and write at least 200-400 words of rich content for this section. Avoid placeholders or summary statements; write the actual final copy.

Document Title/Goal: {request}
Audience: {audience}
Tone: {tone}
Assumptions: {assumptions}

Previous Sections Content:
---
{previous_content}
---

Current Section to Write:
Title: {section_title}
Objective: {section_description}

Write the section content now. Return ONLY the content of this section. Do not wrap it in markdown code blocks.
"""

REVIEWER_PROMPT = """You are an elite QA and editor.
Analyze the complete generated document against the user's request and verify its quality.

You must validate:
1. Missing sections: Are any critical sections from the planner missing or empty?
2. Empty headings: Are there headings with no text, placeholder text, or trivial content (like "To be completed")?
3. Poor formatting: Are there markdown structural issues, lack of subheadings, or bad lists?
4. Missing conclusion: Does the document end abruptly without a summary or call to action?

If any of these issues exist, you must fail the approval and provide explicit instructions for repairing only the affected sections.

You must respond ONLY with a JSON object matching this structure:
{
  "approved": false, // true if no issues are found, false if issues exist
  "issues": [
    {
      "task_id": "task_id_of_affected_section",
      "issue_type": "missing_section" | "empty_heading" | "poor_formatting" | "missing_conclusion",
      "description": "Detailed explanation of what is wrong with this section.",
      "repair_instruction": "Specific instructions on how to regenerate/rewrite this section to fix the issue."
    }
  ],
  "general_feedback": "Overall quality summary"
}

Do not include any Markdown wrap or conversational text. Output raw JSON only.
"""

REPAIR_PROMPT = """You are an elite editor and re-writer.
You need to repair a specific section of a document that failed quality review.

Document Title/Goal: {request}
Audience: {audience}
Tone: {tone}

Here is the current content of the section:
---
{current_content}
---

The reviewer flagged the following issue:
Issue: {issue_description}
Repair Instructions: {repair_instruction}

Regenerate this section completely, fixing the issue. Maintain the tone and cohesion with the rest of the document.
Return ONLY the repaired content. Do not include markdown code block wraps.
"""
