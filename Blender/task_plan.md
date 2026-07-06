# Task Plan: Blender MCP Server Integration (Claude Desktop Bridge)

## Goal
Establish a bidirectional real-time bridge between Claude Desktop and Blender, allowing Claude to programmatically create objects, assign materials, and manipulate the 3D environment via a local MCP server on port 9876.

## Current vs Target Architecture

### Current (one-way subprocess)
```
Claude Code → subprocess → blender --python mcp_entrypoint.py → MP4/JSON output
```
- Batch rendering only
- No real-time interaction
- Returns structured JSON metadata

### Target (bidirectional real-time)
```
Claude Desktop ←→ MCP Protocol ←→ Blender MCP Server (port 9876) ←→ Live Scene
```
- Real-time object creation (create_object, set_material)
- Interactive scene manipulation
- Live preview in Blender viewport

## Phases

### Phase 1: Environment Verification
- [x] Python installed on Windows
- [x] Blender installed: **4.3.2** at `C:\Program Files\Blender Foundation\Blender 4.3`
- [x] NodeJS installed: **npm/npx 10.8.2**
- [x] Claude Desktop installed at `C:\Users\chris\AppData\Roaming\Claude`
- [x] Document versions in notes.md

### Phase 2: Download Blender MCP Add-on
- [x] Clone `HarleyCoops/blender-mcp` repository ✅ 2026-01-04
- [x] Locate `addon.py` file → `C:\Users\chris\Daily\Projects\Blender\blender-mcp\addon.py`
- [ ] Review add-on source for port/protocol details
- [x] Store add-on path in notes.md

### Phase 3: Install Blender Add-on
- [ ] Open Blender → Edit → Preferences → Add-ons
- [ ] Click Install → Select `addon.py`
- [ ] Enable "Blender MCP" checkbox
- [ ] Verify add-on appears in N-panel sidebar
- [ ] Screenshot/document the panel location

### Phase 4: Configure Claude Desktop MCP
- [x] Locate `claude_desktop_config.json` → `C:\Users\chris\AppData\Roaming\Claude\`
- [x] Add Blender MCP server entry to `mcpServers` section ✅ 2026-01-04
- [ ] Save config and fully restart Claude Desktop
- [x] Document exact config JSON in notes.md

### Phase 5: Test Connectivity
- [ ] Start Blender MCP Server (N-panel → Blender MCP tab → Start)
- [ ] Verify server running on port 9876
- [ ] In Claude Desktop, verify MCP icon (plug symbol) shows Blender tools
- [ ] Test basic command: "Create a red cube in Blender"
- [ ] Document available tools (create_object, set_material, etc.)

### Phase 6: Integrate with Existing LIDAR Workflow
- [ ] Review how current `mcp_entrypoint.py` can coexist with live MCP
- [ ] Plan hybrid workflow: live scene building → batch render
- [ ] Document integration points in ARCHITECTURE.md

### Phase 7: Update Documentation
- [ ] Add "Live MCP Server" section to README.md
- [ ] Update ROADMAP.md with new Phase 5.5 (Live Control)
- [ ] Update ARCHITECTURE.md with MCP server architecture diagram

## Key Questions
1. **Which add-on?** → `HarleyCoops/blender-mcp` (personal fork - always use this)
2. **Claude Desktop vs Claude Code?** → Claude Desktop for live MCP; Claude Code for batch subprocess
3. **How to bridge LIDAR data?** → Use live MCP for scene setup, existing entrypoint for final render
4. **Blender version?** → 3.0+ supported, we have 4.3.2 ✅
5. **Package manager?** → Uses `uvx` (uv), NOT npx

## Configuration Details

### Claude Desktop Config Location
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Full path: `C:\Users\chris\AppData\Roaming\Claude\claude_desktop_config.json`

### MCP Server Config Template
```json
{
  "mcpServers": {
    "blender": {
      "command": "npx",
      "args": ["-y", "@anthropics/blender-mcp"]
    }
  }
}
```
*(Note: Actual args may differ based on ahujasid/blender-mcp setup)*

### Blender MCP Default Port
- Port: 9876
- Protocol: JSON-RPC over stdio/websocket

## Decisions Made
- Use `ahujasid/blender-mcp` add-on (popular, matches user's transcript)
- Target Claude Desktop (not Claude Code) for live MCP integration
- Keep existing `mcp_entrypoint.py` for batch rendering (hybrid approach)

## Errors Encountered
- (none yet)

## Dependencies
- NodeJS (for npx server launcher)
- Blender 4.4+ (for add-on compatibility)
- Claude Desktop (for MCP client)
- `ahujasid/blender-mcp` add-on

## Related Files
- `notes.md` - Research findings and version details
- `mcp_entrypoint.py` - Existing batch render entrypoint (unchanged)
- `ARCHITECTURE.md` - Will be updated with MCP server architecture
- `ROADMAP.md` - Will add Phase 5.5 for live control

## Status
**Phase 3 READY** - Add-on downloaded, config created. Ready for Blender installation.

### Environment Summary (2026-01-04)
- NodeJS: npm/npx 10.8.2 ✅
- Blender: 4.3.2 ✅
- Claude Desktop: Installed ✅ (needs `claude_desktop_config.json` created)

---

## Quick Reference: Implementation Steps

### Immediate Next Actions
1. **Download add-on** from https://github.com/ahujasid/blender-mcp/blob/main/addon.py
2. **Install in Blender**: Edit → Preferences → Add-ons → Install → Select addon.py
3. **Enable checkbox** for "Blender MCP"
4. **Start server**: Press 'N' → Blender MCP tab → Start MCP Server (port 9876)
5. **Configure Claude Desktop**: File → Settings → Developer Mode → Edit Config
6. **Restart Claude Desktop** to detect new MCP tools

### Verification Checklist
- [ ] MCP icon (plug symbol) visible in Claude Desktop
- [ ] Blender tools listed (create_object, set_material, etc.)
- [ ] Test: "Create a red cube in Blender"
