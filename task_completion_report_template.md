# Task Completion Report: [Task ID] - [Task Name]

**Assigned To**: [AI Model Name - e.g., GPT-5.2 Codex, Gemini 3 Pro, GLM 4.7, Haiku 4.5]
**Date Completed**: [YYYY-MM-DD]
**Status**: ✅ PASS / ❌ FAIL / ⚠️ PARTIAL

---

## EXECUTIVE SUMMARY

[2-3 sentence summary of what was accomplished and key outcomes]

---

## DELIVERABLES CHECKLIST

Mark each deliverable from the task specification as completed:

- [ ] **Deliverable 1**: [Name from task spec] - [Brief status note]
- [ ] **Deliverable 2**: [Name from task spec] - [Brief status note]
- [ ] **Deliverable 3**: [Name from task spec] - [Brief status note]
- [ ] ...

**Completion Rate**: [X/Y deliverables completed] ([percentage]%)

---

## SUCCESS CRITERIA VALIDATION

Validate each success criterion from the task specification:

| Criterion | Expected Outcome | Actual Result | Status |
|-----------|-----------------|---------------|--------|
| [Criterion 1] | [Expected from task spec] | [What actually happened] | ✅ PASS / ❌ FAIL |
| [Criterion 2] | [Expected from task spec] | [What actually happened] | ✅ PASS / ❌ FAIL |
| [Criterion 3] | [Expected from task spec] | [What actually happened] | ✅ PASS / ❌ FAIL |

**Overall Success Rate**: [X/Y criteria met] ([percentage]%)

---

## EVIDENCE

### Screenshots

[Attach relevant screenshots, GUI captures, or visual evidence]

**Screenshot 1: [Description]**
```
[Paste screenshot path or embed image]
```

**Screenshot 2: [Description]**
```
[Paste screenshot path or embed image]
```

---

### Code Samples

[Include relevant code excerpts demonstrating functionality]

**File: [path/to/file.py]**
```python
# Code excerpt showing key implementation
def example_function():
    """Demonstrates the implemented feature"""
    pass
```

**File: [path/to/another_file.cs]**
```csharp
// C# code example if applicable
public class ExampleClass
{
    // Implementation
}
```

---

### Test Results

[Paste unit test output, integration test logs, or benchmark results]

```
============================= test session starts ==============================
platform win32 -- Python 3.10.0, pytest-7.4.0
collected 15 items

tests/unit/test_connection_manager.py ............... [100%]

============================== 15 passed in 2.34s ===============================

Coverage report:
Name                              Stmts   Miss  Cover
-----------------------------------------------------
hicad_mcp_server/connection.py       45      3    93%
-----------------------------------------------------
TOTAL                                45      3    93%
```

---

### Terminal/Command Output

[Include any relevant terminal output, build logs, or command execution results]

```bash
$ python hicad_mcp_server/server.py
[2026-01-14 10:30:45] INFO: MCP server starting on 127.0.0.1:8765
[2026-01-14 10:30:46] INFO: Connected to HiCAD 2025 (version 2025.1.0)
[2026-01-14 10:30:46] INFO: Registered 17 MCP tools
[2026-01-14 10:30:46] INFO: Server ready to accept connections
```

---

### File Artifacts

[List created/modified files with brief descriptions]

| File Path | Type | Description | Size |
|-----------|------|-------------|------|
| `docs/research/api_patterns.md` | Documentation | API connection patterns research | 15 KB |
| `examples/c_sharp/hello_world.cs` | Code | Minimal HiCAD connection example | 2 KB |
| `hicad_mcp_server/connection.py` | Code | Connection manager implementation | 8 KB |

---

## ISSUES ENCOUNTERED

Document any problems, blockers, or unexpected challenges:

| Issue Description | Severity | Resolution / Workaround | Status |
|-------------------|----------|-------------------------|--------|
| [Describe problem 1] | Low / Medium / High / Blocker | [How it was fixed or worked around] | ✅ Resolved / ⚠️ Mitigated / ❌ Unresolved |
| [Describe problem 2] | [Level] | [Solution] | [Status] |

**Critical Issues** (if any):
- [Detail any blockers or high-severity issues that need immediate attention]

---

## DEPENDENCIES MET

Confirm that all prerequisite tasks provided the necessary artifacts:

- ✅ **Task [ID]**: [Name] - Used [specific artifact/output] for [purpose]
- ✅ **Task [ID]**: [Name] - Confirmed [dependency requirement] was met
- ⚠️ **Task [ID]**: [Name] - Had to work around [issue with dependency]

**Dependency Issues** (if any):
- [Note any problems with dependencies from previous tasks]

---

## DEVIATIONS FROM PLAN

[Document any changes from the original task specification]

### Scope Changes
- [List any features added beyond spec]
- [List any features removed or deferred]

### Technical Approach Changes
- [Note any technical decisions that differed from the plan]
- **Rationale**: [Why the change was made]
- **Impact**: [How it affects downstream tasks]

### Timeline Changes
- **Estimated Time**: [From task spec]
- **Actual Time**: [How long it really took]
- **Variance**: [Over/under estimate]

---

## ADDITIONAL NOTES

[Any other relevant information for the validator or next task]

### Recommendations for Future Tasks
- [Suggestion 1 based on learnings from this task]
- [Suggestion 2]

### Known Limitations
- [Document any known limitations of the implementation]
- [Note any technical debt or "TODO" items for later]

### Performance Observations
- [Note any performance metrics if relevant]
- [Memory usage, execution time, etc.]

---

## VALIDATION SECTION (Completed by Reviewer)

**Validator**: [AI Model Name - e.g., Sonnet 4.5]
**Validation Date**: [YYYY-MM-DD]
**Validation Status**: ✅ APPROVED / ❌ REJECTED / 🔄 REQUIRES REVISION

### Validation Checklist

- [ ] All deliverables present and complete
- [ ] Success criteria met or justified exceptions documented
- [ ] Evidence supports claimed outcomes
- [ ] Code quality meets project standards (if applicable)
- [ ] Tests pass and coverage meets threshold (if applicable)
- [ ] Documentation is clear and accurate
- [ ] No critical issues unresolved

### Validator Comments

[Detailed feedback from the validator]

**Strengths**:
- [What was done particularly well]

**Areas for Improvement**:
- [What could be better]

**Action Items** (if rejected or requires revision):
1. [Specific action needed]
2. [Specific action needed]

---

## HANDOFF TO NEXT TASK

**Next Task**: [Task ID] - [Task Name]

### Required Artifacts for Next Task

List specific outputs from this task that the next task will need:

1. **[Artifact 1]**: Located at `[file path]` - Used for [purpose in next task]
2. **[Artifact 2]**: Located at `[file path]` - Used for [purpose in next task]
3. **[Artifact 3]**: [Description and location]

### Special Instructions for Next Task

[Any context, gotchas, or tips that would help the next AI agent]

**Configuration Notes**:
- [Any environment setup or configuration needed]

**Known Issues to Watch For**:
- [Any problems the next task should be aware of]

**Recommended Next Steps**:
1. [Step 1]
2. [Step 2]
3. [Step 3]

---

## APPENDIX: DETAILED LOGS (Optional)

[Include full logs, detailed test output, or other verbose information if needed]

<details>
<summary>Click to expand full test output</summary>

```
[Paste full test logs here]
```

</details>

<details>
<summary>Click to expand detailed API logs</summary>

```
[Paste detailed API interaction logs here]
```

</details>

---

**END OF TASK COMPLETION REPORT**

Report generated: [YYYY-MM-DD HH:MM:SS]
Template version: 1.0
