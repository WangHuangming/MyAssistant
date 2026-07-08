# References

## Claude Code Analysis

The architecture borrows several engineering patterns from `liuup/claude-code-analysis`, a third-party static analysis repository. Treat it as design inspiration, not an authoritative specification.

- https://github.com/liuup/claude-code-analysis
- https://github.com/liuup/claude-code-analysis/blob/main/analysis/04-agent-memory.md
- https://github.com/liuup/claude-code-analysis/blob/main/analysis/04b-tool-call-implementation.md
- https://github.com/liuup/claude-code-analysis/blob/main/analysis/04c-skills-implementation.md
- https://github.com/liuup/claude-code-analysis/blob/main/analysis/04e-sandbox-implementation.md
- https://github.com/liuup/claude-code-analysis/blob/main/analysis/04f-context-management.md
- https://github.com/liuup/claude-code-analysis/blob/main/analysis/04g-prompt-management.md
- https://github.com/liuup/claude-code-analysis/blob/main/analysis/04h-multi-agent.md
- https://github.com/liuup/claude-code-analysis/blob/main/analysis/04i-session-storage-resume.md

Useful patterns extracted:

- File-based memory with a `MEMORY.md` index.
- Separate Auto Memory, Session Memory, Agent Memory, and Team/Shared Memory lifecycles.
- Metadata-first memory retrieval.
- Skills as Markdown with concise discovery metadata and tool constraints.
- Tool calls as a runtime pipeline.
- Fail-closed tool defaults.
- Append-only JSONL transcripts.
- Prompt runtime as named sections.
- Explicit multi-agent topologies.
- Code-level sandbox and permission controls.
