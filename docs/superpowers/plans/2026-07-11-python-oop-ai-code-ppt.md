# Python OOP AI Code Course PPT Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and verify a 120-minute, three-part Chinese PowerPoint that teaches beginners enough Python OOP to understand simplified AI training code.

**Architecture:** Clone slides from the retained Simple Light Mode reference deck, edit inherited objects through artifact-tool, and use Day4.pdf as the teaching-density and code-example style reference. Keep course content in a separate text plan, then map each output slide to a reusable source slide before authoring.

**Tech Stack:** JavaScript ES modules, `@oai/artifact-tool`, retained PowerPoint template, bundled presentation inspection and rendering tools.

## Global Constraints

- 120 minutes total, split into three 40-minute lessons.
- Audience knows basic data structures, loops, and conditionals but has not learned OOP.
- Optimize for reading AI training code, not comprehensive OOP mastery.
- Preserve Simple Light Mode typography and geometry; borrow Day4.pdf's blue section rhythm, code-led explanations, and exercise cadence.
- Use artifact-tool only for PPTX implementation.
- Render and inspect every slide; fix all unintended overlap, clipping, and unresolved placeholders.

---

### Task 1: Inspect Sources and Define Slide Content

**Files:**
- Create: temporary `template-audit.txt`, `source-notes.txt`, `content-plan.txt`
- Read: retained `reference.pptx`, `Day4.pdf`, approved design spec

- [ ] Inspect every template slide and record reusable layouts, typography, chrome, and placeholders.
- [ ] Record Day4.pdf's visual and teaching patterns from all 31 rendered pages.
- [ ] Write exact student-facing copy and runnable Python examples for approximately 27 slides.
- [ ] Check that lesson timings sum to 40 minutes per section and 120 minutes overall.

### Task 2: Map and Clone Template Slides

**Files:**
- Create: temporary `template-frame-map.json`, `deviation-log.txt`, `template-starter.pptx`

- [ ] Map every output slide to a source template slide with inherited edit targets.
- [ ] Validate the frame map.
- [ ] Build the starter deck exclusively by duplicating mapped source slides.
- [ ] Render the starter deck and confirm that inherited styling remains intact.

### Task 3: Author the Course Deck

**Files:**
- Create: temporary `build-course.mjs`
- Create: `outputs/python-oop-ai-code-120min.pptx`

- [ ] Initialize the artifact-tool workspace.
- [ ] Import the starter deck and replace only mapped inherited content.
- [ ] Add Chinese speaker notes where needed for pacing and answers.
- [ ] Export the editable final PPTX plus slide previews and layout JSON.

### Task 4: Verify and Polish

**Files:**
- Create: temporary QA renders, layout reports, and `qa-ledger.txt`
- Modify: final PPTX through the artifact-tool source when fixes are required

- [ ] Run template fidelity and slide-canvas overflow checks.
- [ ] Inspect the montage for narrative rhythm and visual consistency.
- [ ] Inspect each slide at full size for wrapping, code legibility, overlap, clipping, and placeholder remnants.
- [ ] Apply fixes in the authoring module and regenerate until all checks pass.
- [ ] Deliver exactly one link to the final PPTX.
