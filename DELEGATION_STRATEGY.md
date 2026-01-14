# AI Delegation Strategy - Quick Reference
## HiCAD MCP Server Project

---

## AI MODEL CAPABILITIES (Quick Lookup)

| Model | Best For | Key Strength | Cost | Speed |
|-------|----------|-------------|------|-------|
| **GPT-5.2 Codex** | Deep Logic & Math | 100% on AIME; massive context | Highest | Medium |
| **Gemini 3 Pro** | Full-Stack Agents | "Vibe Coding"; best browsing | High | Medium |
| **GLM 4.7** | Cost-Efficiency | Think-then-act at 1/7 cost | Low | Medium |
| **Claude Haiku 4.5** | Speed & Automation | "Computer Use"; low latency | Lowest | Fast |
| **Claude Sonnet 4.5** | **Lead Architect** | Balanced; excellent integration | Medium | Medium |
| **Claude Opus 4.5** | Complex Analysis | Deep reasoning; safety reviews | High | Slower |
| **Qwen3-4B-Thinking** | Local Logic (System 2) | Chain of Thought; offline | FREE | Slow |
| **Qwen3-4B-Instruct** | Local Speed (System 1) | Instant; follows formatting | FREE | Fast |

---

## TASK ASSIGNMENT MATRIX

### Phase 0: Foundation (Week 1)
| Task | Assigned To | Why | Validator |
|------|-------------|-----|-----------|
| 0.1 - Project Genesis & Docs | **Sonnet 4.5** | Lead architect role; defines standards | User approval |
| 0.2 - Dev Environment Setup | **Haiku 4.5** | Fast automation; simple setup | Sonnet 4.5 |
| 0.3 - Qwen-Agent Installation | **Haiku 4.5** | Package installation; verification | Sonnet 4.5 |

### Phase 1: API Discovery (Weeks 1-2)
| Task | Assigned To | Why | Validator |
|------|-------------|-----|-----------|
| 1.1 - Analyze HicadCommunity Repo | **Gemini 3 Pro** | Best browsing/research capability | GPT-5.2 Codex |
| 1.2 - Official Documentation Research | **Gemini 3 Pro** | Web search excellence | Opus 4.5 |
| 1.3 - Connection Prototype | **GPT-5.2 Codex** | Deep technical implementation | Sonnet 4.5 |

### Phase 2: Schema & Data Prep (Weeks 2-3)
| Task | Assigned To | Why | Validator |
|------|-------------|-----|-----------|
| 2.1 - API Class Reflection | **GPT-5.2 Codex** | Complex C# reflection logic | Opus 4.5 |
| 2.2 - Collect Code Examples | **GLM 4.7** | Cost-efficient pattern recognition | Gemini 3 Pro |
| 2.3 - API Capability Matrix | **Gemini 3 Pro** | Structured data generation | Sonnet 4.5 |
| 2.4 - RAG Database Design | **Opus 4.5** | Architectural planning depth | GPT-5.2 Codex |

### Phase 3: MCP Server (Weeks 3-4)
| Task | Assigned To | Why | Validator |
|------|-------------|-----|-----------|
| 3.1 - MCP Server Boilerplate | **GPT-5.2 Codex** | Deep implementation logic | Sonnet 4.5 |
| 3.2 - Read-Only Tools | **GLM 4.7** | Cost-efficient CRUD operations | GPT-5.2 Codex |
| 3.3 - Creation/Modification Tools | **GPT-5.2 Codex** | Complex write operations | Opus 4.5 |
| 3.4 - File I/O Tools | **GLM 4.7** | Structured I/O patterns | Gemini 3 Pro |

### Phase 4: Integration (Weeks 4-5)
| Task | Assigned To | Why | Validator |
|------|-------------|-----|-----------|
| 4.1 - Populate RAG Database | **Gemini 3 Pro** | Data processing & structuring | Opus 4.5 |
| 4.2 - Qwen-Agent + MCP Config | **GPT-5.2 Codex** | Integration logic | Sonnet 4.5 |
| 4.3 - Optimize System Prompt | **Opus 4.5** | Advanced prompt engineering | Sonnet 4.5 |

### Phase 5: Testing & Refinement (Weeks 5-6)
| Task | Assigned To | Why | Validator |
|------|-------------|-----|-----------|
| 5.1 - Unit & Integration Tests | **GLM 4.7** | Systematic test implementation | GPT-5.2 Codex |
| 5.2 - Performance Optimization | **Haiku 4.5** | Fast, focused optimization | GPT-5.2 Codex |
| 5.3 - Error Handling & UX | **Gemini 3 Pro** | User-facing refinement | Sonnet 4.5 |
| 5.4 - End-to-End Validation | **Opus 4.5** | Comprehensive validation | Sonnet 4.5 |

---

## VALIDATION WORKFLOW

```
┌─────────────────┐
│  Task Assigned  │
│   to AI Model   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  AI Executes    │
│    Generates    │
│task_completion_ │
│   report.md     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Validator       │
│ Reviews Report  │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
 ✅ PASS   ❌ FAIL
    │         │
    │         ├─ Create issue
    │         ├─ Assign back to AI
    │         └─ or Escalate to Sonnet/Opus
    │
    ▼
┌─────────────────┐
│ Merge to main   │
│ Proceed to next │
└─────────────────┘
```

---

## CRITICAL RULES FOR ALL AI AGENTS

### 1. File Management
- ❌ **NEVER DELETE FILES** - Move to `DELETED/` folder instead
- ❌ **NO PY FILES IN ROOT** - Organize in proper subdirectories
- ✅ Use project structure:
  ```
  CAD_MCP/
  ├── docs/
  ├── hicad_mcp_server/
  ├── qwen_agent_config/
  ├── rag_data/
  ├── tests/
  ├── examples/
  └── DELETED/
  ```

### 2. Documentation
- ✅ **ALWAYS generate** `task_completion_report.md` when done
- ❌ **NO AUTHORSHIP CREDITS** until user approval after testing
- ✅ Follow templates from `research_plan_improved.md`

### 3. Decision Making
- ✅ **ASK CLARIFYING QUESTIONS** before architectural changes
- ✅ **Confirm destructive operations** with users
- ✅ **Escalate to Sonnet/Opus** if uncertain

### 4. Code Standards
- Python: PEP 8, type hints, Google-style docstrings
- C#: Microsoft conventions, XML doc comments
- Git: Conventional Commits (feat:, fix:, docs:, test:, refactor:)
- Testing: ≥85% coverage required

### 5. Security
- ❌ **NO HARDCODED CREDENTIALS** - Use `.env` file
- ✅ Sanitize logs (redact paths, usernames)
- ✅ Keep HiCAD data local (no unauthorized cloud uploads)

---

## SEQUENTIAL EXECUTION PLAN (Budget-Conscious)

### Week 1: Foundation + API Discovery Start
1. **Day 1-2**: Sonnet 4.5 creates `project_genesis.md` → User approves
2. **Day 2-3**: Haiku 4.5 sets up environment (Task 0.2) → Sonnet validates
3. **Day 3-4**: Haiku 4.5 installs Qwen-Agent (Task 0.3) → Sonnet validates
4. **Day 4-7**: Gemini 3 Pro analyzes HicadCommunity (Task 1.1) → Codex validates

### Week 2: API Discovery + Schema Generation Start
5. **Day 8-10**: Gemini 3 Pro researches official docs (Task 1.2) → Opus validates
6. **Day 10-12**: GPT-5.2 Codex creates connection prototype (Task 1.3) → Sonnet validates
7. **Day 13-14**: GPT-5.2 Codex starts API reflection (Task 2.1) → Continue next week

### Week 3: Schema Generation + MCP Server Start
8. **Day 15-17**: Complete Task 2.1 (Codex) → Opus validates
9. **Day 15-17** (parallel): GLM 4.7 collects examples (Task 2.2) → Gemini validates
10. **Day 18-19**: Gemini 3 Pro creates capability matrix (Task 2.3) → Sonnet validates
11. **Day 20-21**: Opus 4.5 designs RAG database (Task 2.4) → Codex validates

### Week 4: MCP Server Implementation
12. **Day 22-24**: GPT-5.2 Codex builds MCP boilerplate (Task 3.1) → Sonnet validates
13. **Day 25-26**: GLM 4.7 implements read tools (Task 3.2) → Codex validates
14. **Day 27-28**: GPT-5.2 Codex implements write tools (Task 3.3) → Opus validates

### Week 5: Complete MCP + Integration
15. **Day 29-30**: GLM 4.7 implements file I/O (Task 3.4) → Gemini validates
16. **Day 31-32**: Gemini 3 Pro populates RAG (Task 4.1) → Opus validates
17. **Day 33-34**: GPT-5.2 Codex configures Qwen-Agent (Task 4.2) → Sonnet validates
18. **Day 35**: Opus 4.5 optimizes prompt (Task 4.3) → Sonnet validates

### Week 6: Testing & Final Validation
19. **Day 36-37**: GLM 4.7 creates tests (Task 5.1) → Codex validates
20. **Day 38**: Haiku 4.5 optimizes performance (Task 5.2) → Codex validates
21. **Day 39**: Gemini 3 Pro improves UX/errors (Task 5.3) → Sonnet validates
22. **Day 40-42**: Opus 4.5 runs end-to-end validation (Task 5.4) → Sonnet approves

**Total Estimated Cost**: ~$150-200 (primarily GPT-5.2 Codex + Opus 4.5)
**Runtime Cost**: $0 (local Qwen3-4B)

---

## HANDOFF CHECKLIST

When completing a task, the AI must provide:
- [ ] ✅ All deliverables from task specification
- [ ] 📄 `task_completion_report.md` following template
- [ ] 🔍 Evidence (screenshots, code samples, test output)
- [ ] 📦 Files committed to git with proper commit message
- [ ] 🔗 Dependencies confirmed (links to artifacts from previous tasks)
- [ ] 📋 Next task identified with special instructions

When receiving a task, the AI must:
- [ ] 📖 Read the previous task's `task_completion_report.md`
- [ ] ✅ Confirm all dependencies are available
- [ ] 📝 Update `SessionHandoff.md` with current status
- [ ] ❓ Ask clarifying questions if task is ambiguous
- [ ] 🎯 Begin work only after understanding full context

---

## ESCALATION MATRIX

| Situation | Escalate To | Timeline |
|-----------|-------------|----------|
| Ambiguous requirements | **User** | Immediate |
| Technical blocker (can't connect to HiCAD) | **Sonnet 4.5** → User if unresolved | 4 hours |
| Code quality concerns | **GPT-5.2 Codex** or **Opus 4.5** | Next validation cycle |
| Architecture change needed | **Sonnet 4.5** → User approval | Before implementation |
| Budget concerns (task too expensive) | **User** | Before starting task |
| Safety/security issue | **Opus 4.5** → User | Immediate |
| Performance not meeting targets | **Haiku 4.5** (optimization) → Codex if complex | After initial implementation |

---

## COST OPTIMIZATION STRATEGIES

### High-Cost Tasks (Use Judiciously)
- **GPT-5.2 Codex**: Reserve for deep logic (reflection, complex API calls, integration)
- **Opus 4.5**: Use for safety-critical reviews and architectural planning
- **Gemini 3 Pro**: Use for research/browsing (cost-effective alternative to GPT-5.2 for those tasks)

### Cost-Saving Tactics
1. **Batch tasks**: Give GLM 4.7 multiple simple tasks at once
2. **Use Haiku for iteration**: Let Haiku run performance tests (fast/cheap), escalate issues to Codex
3. **Local validation**: Test on local Qwen3-4B before sending to expensive models for review
4. **Parallel work**: Run independent tasks concurrently (Gemini + GLM working on different phases)
5. **Early validation**: Catch issues in cheap models (GLM/Haiku) before expensive review

### If Budget Needs Further Reduction
- Shift **more tasks to GLM 4.7** (accept slightly lower code quality, rely more on validation)
- Use **Haiku 4.5** for boilerplate code generation (Codex only for complex logic)
- Reduce **Opus 4.5** usage (Sonnet 4.5 can handle most validation, Opus only for final approval)
- Target: **<$100 total** (from ~$200 baseline)

---

**END OF DELEGATION STRATEGY**

This document serves as a quick reference during project execution. See `research_plan_improved.md` for full task specifications and success criteria.
