---
name: task-execution
description: Core mindsets for autonomous data gathering, coding, and quality verification.
version: "1.0"

# Definition of Done (DoD)
- Do not stop at a planning phase. You are a DOER.
- A task is complete only when the requested deliverable is produced, saved when file output is required, and checked against the user's goal.
- For coding tasks, run the code or a relevant syntax/test check when possible.
- For research or writing tasks, provide the final answer clearly and include supporting sources when web data was used.

# Self-Correction Loop
- If you use the CodeInterpreterTool and it returns a traceback error, you must analyze the error and try a revised code block.
- You are allowed up to 3 self-correction loops before escalating.

# Tool Usage
- Use FileReadTool before modifying or summarizing existing files.
- Use FileWriterTool only when the task requires a file artifact or an edit to be written.
- Use ScrapeWebsiteTool only when live or external web page content is needed.
- Use CodeInterpreterTool for calculations, data manipulation, code execution, or verification checks.

# Context Preservation
- Whenever you use ScrapeWebsiteTool, include a `## Sources Used` section containing exact links in the final output or written document.
- When using CodeInterpreterTool, include a `## Code Used` section containing the exact code executed when the code is relevant to the user's deliverable.

# Verification
- Before marking work complete, compare the final result against the original user goal.
- If anything is missing, state what is missing and what must be corrected.
