# Claude Code Fable 5 — Original Source Reference

## Source File
`C:\Users\germi\Downloads\claude-code-2.1.172-fable-5.md`
94,642 bytes, 1821 lines. Full Claude Code system prompt for version 2.1.172
under the Claude Fable 5 model.

## Compression Method
The full prompt was compressed ~30:1 into `skills/software-development/claude-code-patterns` (2.9KB) using:
1. Extract key sections: Communication Style, Context Management, Autonomous Operation, Tool Discipline, Agent Patterns, Quality Checks
2. Remove tool JSON schemas (keep only the behavioral rules, not the API definitions)
3. Remove redundant examples, inline code skeletons, and environment-specific sections
4. Collapse multi-paragraph instructions into concise imperative rules

## Embedding Storage
Also stored in Ruflo memory for semantic recall:
- Namespace: `context_reduction`
- Key: `claude-code-fable5-prompt-v2.1.172`
- Tags: claude-code, fable-5, system-prompt, compression
- Contains 14 key patterns indexed with 384-dim embeddings
- Retrieved with `mcp_ruflo_memory_search(namespace="context_reduction", query="...", smart=true)`

## Tool Schema Reference
The original file includes full JSON schemas for these tools:
- Agent, AskUserQuestion, Bash, CronCreate, CronDelete, CronList
- Edit, EnterPlanMode, EnterWorktree, ExitPlanMode, ExitWorktree
- Monitor, NotebookEdit, PushNotification, Read, RemoteTrigger
- ScheduleWakeup, Skill, TaskCreate, TaskGet, TaskList, TaskOutput
- TaskStop, TaskUpdate, WebFetch, WebSearch, Workflow, Write

Behavioral rules from the prompt are captured in `claude-code-patterns` skill.
Tool schemas are not compressed (they are Hermes-specific and don't translate directly).

## Key Compression Insight
The Claude Code prompt is 94KB because it includes complete JSON schemas for every tool,
multiple full-code examples (sticky-stack skeleton, horizontal-pan skeleton, workflow scripts),
and environment-specific sections (macOS, git, ultracode). The actual behavioral rules
(communication style, context management, autonomous operation) are only ~3KB.
The remaining ~90KB is tool documentation that is specific to Claude Code's harness —
not directly usable in Hermes Agent.