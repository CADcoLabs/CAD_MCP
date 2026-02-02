# Gradio UI Redesign Prompt for HiCAD Assistant

## Project Context

You are redesigning the Gradio web interface for the **HiCAD AI Assistant**, a local-first AI chatbot that controls HiCAD 2025 CAD software through natural language commands. The system uses:
- **Qwen-Agent framework** (Python) for AI orchestration
- **Gradio** for the web interface
- **MCP (Model Context Protocol)** for tool integration
- **RAG database** for HiCAD API knowledge
- **Local LLM** (Qwen3-7B) running via LM Studio

**Current Status**: The UI is functional but needs visual/UX improvements. All backend integrations work correctly.

---

## File to Modify

**PRIMARY FILE**: `qwen_agent_config/custom_web_ui.py`

This file contains:
- Custom CSS (lines 26-410)
- `HiCADWebUI` class that extends Qwen-Agent's base UI
- All layout definitions (lines 593-804)
- Event handlers and callbacks

**DO NOT MODIFY**:
- `qwen_agent_config/run_web_ui.py` (launcher script)
- `qwen_agent_config/agent_config.py` (agent configuration)
- Backend MCP server files
- RAG database files

---

## HARD REQUIREMENTS (MUST PRESERVE)

### 1. Required UI Components

You **MUST** include all of these functional components:

#### Main Chat Area (Left Column)
- **Chatbot display** (`mgr.Chatbot`) with:
  - Avatar support (user + HiCAD agent)
  - Copy button for messages
  - LaTeX math rendering support
  - Bubble-style chat layout
  - Must use `mgr.Chatbot` from `qwen_agent.gui.gradio_dep` (NOT standard `gr.Chatbot`)

#### Input Controls
- **Text input** (`gr.Textbox`): Multi-line (1-4 lines), autofocus enabled
- **Send button** (`gr.Button`): Primary action to submit messages
- **Clear button** (`gr.Button`): Resets conversation history
- **Upload button** (`gr.UploadButton`): Multiple file uploads
- **Token counter** (`gr.HTML`): Live display of context usage with color coding
  - Green: < 20,000 tokens
  - Yellow: 20,000-28,000 tokens
  - Red: > 28,000 tokens (warning state)

#### Right Sidebar
- **Model selector** (`gr.Dropdown`): Switch between:
  - `qwen3-vl-4b-thinking` (default)
  - `qwen3-4b-instruct-2507` (faster)
- **Status panel** (`gr.HTML`): Live status indicators for:
  - **Database**: RAG availability
  - **MCP**: Tool count (currently 14 tools)
  - **HiCAD**: Sidecar connection status (Scene/MainAssembly/View)
- **Status refresh button** (`gr.Button`): Manual refresh trigger
- **Agent info block** (`gr.HTML`): Company logos + title
  - Mullets Aluminum logo (`docs/images/MulletsLogoSM.png`)
  - ISD Group HiCAD logo (`docs/images/ISD_Group_HiCAD-1A.png`)
  - "HiCAD Assistant" title
  - Subtitle: "AI assistant for HiCAD 2025 automation"
- **Suggested prompts** (`gr.Examples`): Pre-filled example queries (if configured)

### 2. Required Event Handlers

You **MUST** preserve these callback functions (lines 746-793):

```python
# Send message on Enter/button click
bind_send(input.submit)
bind_send(send_btn.click)

# Clear conversation
clear_btn.click(fn=self.clear_history, ...)

# Switch model
model_selector.change(fn=self.switch_model, ...)

# Refresh status
status_refresh.click(fn=self._refresh_status, ...)
demo.load(self._refresh_status, ...)  # Auto-refresh on page load
```

**DO NOT** change the function signatures or remove callbacks. The backend methods are already implemented.

### 3. Required Technical Specifications

- **Theme**: Must use `gr.themes.Default` or `gr.themes.Soft` (avoid `gr.themes.Base`)
- **Avatar images**: Must load from:
  - User: `self.user_config["avatar"]`
  - Agent: `docs/images/HiCAD.ico` (already configured)
- **Allowed paths**: Must include `docs/images` directory in `demo.launch(allowed_paths=[...])`
- **LaTeX delimiters**: Must preserve the 7 LaTeX delimiter configurations (lines 612-640)
- **State management**: Must use `gr.State([])` for chat history

### 4. Required Python Class Methods

You **MUST NOT** modify these methods (only call them):

- `_estimate_tokens(history)`: Token counting logic
- `_render_token_counter(token_count)`: Generates token display HTML
- `_probe_status()`: Checks RAG/MCP/HiCAD status
- `_render_status_html(entries)`: Generates status panel HTML
- `_refresh_status()`: Callback for status refresh
- `clear_history()`: Resets chat
- `switch_model(selected_model)`: Changes LLM model
- `update_token_counter(history)`: Updates token display
- `add_text(...)`: Adds user message to history
- `agent_run(...)`: Processes AI response
- `flushed()`: Re-enables input after response

### 5. Required CSS Variables/Classes

**PRESERVE** these CSS class names (used by backend):

- `.layout-root`: Main container
- `.chat-column`: Left column wrapper
- `.side-column`: Right sidebar wrapper
- `.chatbot-holder`: Chatbot container
- `.chat-panel`: Chatbot styling
- `.input-row`: Input controls row
- `.token-counter-row`: Token counter row
- `.token-counter` with `.low`, `.medium`, `.high` classes
- `.status-wrapper`, `.status-pill`, `.status-dot`, `.status-text`
- `.model-selector-wrapper`
- `.logos-info-section`

---

## WHAT YOU CAN CHANGE (Design Freedom)

### 1. Visual Design

**Colors & Styling**:
- Change color scheme (currently dark blue gradient)
- Modify button styles (currently rounded with shadows)
- Change typography (fonts, sizes, weights)
- Adjust spacing, padding, margins
- Update border styles and radii
- Modify hover effects and transitions
- Change status indicator colors (keep red/green semantics)

**Layout Proportions**:
- Adjust column scale ratios (currently 9:3 chat:sidebar)
- Change component sizing (button heights, input widths)
- Modify vertical space distribution
- Adjust logo sizes (currently max 80px and 55px)

**Animations**:
- Add/remove hover animations
- Modify pulse animations on status dots
- Change transition timings

### 2. CSS Organization

- Reorganize CSS structure
- Use CSS Grid instead of Flexbox (if desired)
- Add CSS custom properties (CSS variables)
- Use different naming conventions
- Add media queries for responsive design

### 3. Component Styling

- Change button variant styles (`variant="primary"/"secondary"`)
- Modify input placeholder text
- Update status pill design
- Redesign token counter appearance
- Restyle model selector dropdown
- Update logo presentation

### 4. Non-Functional Elements

- Add decorative elements (backgrounds, gradients, icons)
- Include branding elements (within constraints)
- Add tooltips or help text
- Improve accessibility (ARIA labels)

---

## WHAT YOU MUST NOT DO (Constraints)

### 1. DO NOT Remove Required Components

❌ **NEVER** remove: chatbot, input, send button, clear button, upload button, token counter, model selector, status panel, refresh button, logos, suggested prompts

### 2. DO NOT Break Backend Integrations

❌ **NEVER** change:
- Method names or signatures (e.g., `self.clear_history()`)
- Callback parameter names (e.g., `inputs=[chatbot, history]`)
- Event handler connections
- State variable structure

### 3. DO NOT Modify Data Flow

❌ **NEVER** alter:
- How messages are added to history
- Token estimation logic
- Status probing mechanism
- Model switching workflow
- File upload handling

### 4. DO NOT Change Technical Dependencies

❌ **NEVER**:
- Replace Gradio with another framework
- Remove Qwen-Agent integration
- Change `mgr.Chatbot` to standard `gr.Chatbot`
- Modify `demo.launch()` parameters (except styling)
- Remove LaTeX rendering support

### 5. DO NOT Add External Dependencies

❌ **NEVER**:
- Require new Python packages (unless absolutely necessary)
- Add JavaScript frameworks (Gradio handles JS)
- Require external CDNs
- Add backend API calls (use existing probes)

---

## Design Goals & Criteria

### Primary Goals

1. **Professional appearance**: Suitable for industrial CAD workflow
2. **Clear visual hierarchy**: Chat area dominates, sidebar is accessible
3. **Status visibility**: User should instantly see RAG/MCP/HiCAD status
4. **Context awareness**: Token counter warns before hitting limits
5. **Brand alignment**: Mullets Aluminum + ISD Group HiCAD branding
6. **Dark theme optimized**: Reduces eye strain for long CAD sessions

### Success Criteria

- ✅ All 14 MCP tools remain accessible
- ✅ Status indicators update in real-time
- ✅ Token counter prevents context overflow
- ✅ Model switching preserves all integrations
- ✅ Chat history survives clear/refresh actions
- ✅ No visual regressions (test on 1920x1080 minimum)

---

## Current Layout Structure (For Reference)

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Browser Window (100vh)                       │
├──────────────────────────────────────────┬──────────────────────────┤
│  CHAT COLUMN (scale 9)                   │  SIDEBAR (scale 3)       │
│  ┌────────────────────────────────────┐  │  ┌──────────────────┐   │
│  │ CHATBOT (flex-grow)                │  │  │ Model Selector   │   │
│  │ - Avatar bubbles                   │  │  └──────────────────┘   │
│  │ - Copy buttons                     │  │  ┌──────────────────┐   │
│  │ - LaTeX rendering                  │  │  │ Status Panel     │   │
│  └────────────────────────────────────┘  │  │ • Database       │   │
│  ┌────────────────────────────────────┐  │  │ • MCP (14 tools) │   │
│  │ INPUT ROW                          │  │  │ • HiCAD Sidecar  │   │
│  │ [Input] [Send]                     │  │  └──────────────────┘   │
│  └────────────────────────────────────┘  │  ┌──────────────────┐   │
│  ┌────────────────────────────────────┐  │  │ Refresh Button   │   │
│  │ TOKEN COUNTER ROW                  │  │  └──────────────────┘   │
│  │ [Clear] [Tokens: X] [Upload]       │  │  ┌──────────────────┐   │
│  └────────────────────────────────────┘  │  │ Logos + Title    │   │
│                                          │  │ [Mullets logo]   │   │
│                                          │  │ [HiCAD logo]     │   │
│                                          │  │ "HiCAD Assistant"│   │
│                                          │  └──────────────────┘   │
│                                          │  ┌──────────────────┐   │
│                                          │  │ Suggested Prompts│   │
│                                          │  └──────────────────┘   │
└──────────────────────────────────────────┴──────────────────────────┘
```

---

## Technical Environment

- **Python**: 3.13.11
- **Gradio**: 4.x (from Qwen-Agent dependencies)
- **Browser Support**: Chrome/Edge/Firefox (modern browsers)
- **Resolution**: Optimized for 1920x1080 and above
- **OS**: Primarily Windows (HiCAD runs on Windows)

---

## Testing Requirements

After making changes, you **MUST** verify:

1. **Functional Tests**:
   - [ ] Chat messages send and display correctly
   - [ ] Clear button resets conversation
   - [ ] Model selector switches models without errors
   - [ ] Upload button accepts files
   - [ ] Status panel shows correct states
   - [ ] Token counter updates after each message
   - [ ] Suggested prompts populate input field

2. **Visual Tests**:
   - [ ] No layout overflow (vertical or horizontal scroll where inappropriate)
   - [ ] Logos display correctly (not broken images)
   - [ ] Status indicators pulse/animate smoothly
   - [ ] Token counter changes color at thresholds
   - [ ] Hover effects work on all interactive elements
   - [ ] Text is readable (sufficient contrast)

3. **Integration Tests**:
   - [ ] Run `demo_run.cmd` and verify UI launches
   - [ ] Test creating a panel: "Create a 70×36 ACM panel"
   - [ ] Verify status panel shows: Database ✓, MCP (14 tools) ✓, HiCAD ✓
   - [ ] Confirm token counter increments with conversation length

---

## Deliverables

Please provide:

1. **Modified `custom_web_ui.py`** file with:
   - Updated CSS in `CUSTOM_CSS` variable (lines 26-410)
   - Modified layout structure (lines 593-804)
   - Preserved all Python class methods and callbacks

2. **Change Summary** documenting:
   - Visual changes made (colors, spacing, layout)
   - Rationale for design decisions
   - Any new CSS classes or variables added
   - Confirmation that all hard requirements are met

3. **Test Results**:
   - Screenshots of new UI (before/after comparison)
   - Confirmation that functional tests pass
   - List of any issues or limitations

---

## Design Inspiration (Optional)

Consider these modern UI patterns:
- **VSCode/GitHub Dark Theme**: Professional developer aesthetic
- **Notion/Linear**: Clean, minimal, focus on content
- **Figma**: Floating panels with subtle shadows
- **CAD Software UX**: Toolbars, status bars, organized workspaces

**Avoid**:
- Overly playful/consumer designs (this is industrial software)
- Excessive gradients or shadows (performance concerns)
- Low-contrast text (accessibility issue)

---

## Example Starting Points

### Option 1: Modern Glassmorphism
- Frosted glass effect on panels
- Subtle backdrop blur
- Elevated floating cards
- Soft shadows and borders

### Option 2: Industrial Minimalism
- Flat design with sharp edges
- High contrast status indicators
- Monospace fonts for technical data
- Grid-based layout

### Option 3: Gradient Hero
- Bold gradient backgrounds
- Bright accent colors for CTAs
- Smooth transitions
- Card-based component grouping

---

## Questions to Consider

Before starting, ask yourself:

1. **Who is the user?** → CAD engineers in industrial settings
2. **What's the primary task?** → Issuing natural language commands to HiCAD
3. **What's the priority?** → Chat area (main interaction point)
4. **What needs attention?** → Status indicators (critical for debugging)
5. **What's the brand?** → Mullets Aluminum + ISD Group HiCAD (conservative)

---

## Final Notes

- **Preserve functionality first**: If unsure, keep existing behavior
- **Test thoroughly**: The UI is the only interface to the AI assistant
- **Communicate changes**: Document what you changed and why
- **Ask questions**: If requirements are unclear, ask before implementing

**Good luck!** The goal is to make the UI more visually appealing and user-friendly while maintaining 100% functional compatibility with the existing backend.
