# Notes: Blender MCP Server Integration Research

## Environment Verification

### System Requirements Checklist
| Component | Required | Installed | Version | Notes |
|-----------|----------|-----------|---------|-------|
| Python | Yes | ✅ Yes | System | For add-on dependencies |
| NodeJS | Yes | ✅ Yes | npm/npx 10.8.2 | Verified 2026-01-04 |
| Blender | 4.x | ✅ Yes | 4.3.2 | Build 2024-12-17 |
| Claude Desktop | Yes | ✅ Yes | Latest | Config at `%APPDATA%\Claude` |

### Blender Installation Path
```
C:\Program Files\Blender Foundation\Blender 4.3\blender.exe
```

## Blender MCP Add-on Research

### Source: HarleyCoops/blender-mcp (Personal Fork)
- Repository: https://github.com/HarleyCoops/blender-mcp
- Clone URL: https://github.com/HarleyCoops/blender-mcp.git
- License: MIT (assumed)
- Note: Always use this personal repo, NOT ahujasid/blender-mcp

### Available MCP Tools (expected)
Based on typical implementations:
- `create_object` - Create primitives (cube, sphere, cylinder, etc.)
- `set_material` - Apply materials and colors to objects
- `transform_object` - Move, rotate, scale objects
- `delete_object` - Remove objects from scene
- `get_scene_info` - Query current scene state
- `render_scene` - Trigger viewport/final render

### Add-on Installation Path
```
1. Clone: git clone https://github.com/HarleyCoops/blender-mcp.git
2. Save to: C:\Users\chris\Daily\Projects\Blender\blender-mcp\
3. Install via: Blender → Edit → Preferences → Add-ons → Install → Select addon.py
```

## Claude Desktop Configuration

### Config File Location
```
Windows: %APPDATA%\Claude\claude_desktop_config.json
Expanded: C:\Users\chris\AppData\Roaming\Claude\claude_desktop_config.json
```

**Current Status:** MCP config file does NOT exist yet. Only `config.json` (general settings) exists.
Need to create `claude_desktop_config.json` with mcpServers section.

### Sample Configuration (Blender MCP)
```json
{
  "mcpServers": {
    "blender": {
      "command": "npx",
      "args": ["-y", "blender-mcp-server"],
      "env": {
        "BLENDER_PORT": "9876"
      }
    }
  }
}
```

### If Other MCPs Already Exist
Ensure proper comma placement:
```json
{
  "mcpServers": {
    "existing-server": { ... },
    "blender": {
      "command": "npx",
      "args": ["-y", "blender-mcp-server"]
    }
  }
}
```

## Protocol Details

### MCP Communication Flow
```
Claude Desktop
    ↓ (sends tool call via MCP protocol)
MCP Client (Claude Desktop built-in)
    ↓ (stdio/websocket)
MCP Server (npx blender-mcp-server)
    ↓ (JSON-RPC to Blender add-on)
Blender MCP Add-on (port 9876)
    ↓ (bpy API calls)
Blender Scene
```

### Server Startup Sequence
1. Open Blender
2. Press 'N' to open sidebar
3. Click "Blender MCP" tab
4. Click "Start MCP Server"
5. Server listens on port 9876
6. Restart Claude Desktop to detect tools

## Integration with Existing Project

### Current Architecture (Batch Rendering)
```python
# mcp_entrypoint.py - unchanged
from rotating_spot_demo import build_scene_and_render
result = render_rotating_spot(lat=50.0383, lon=-110.6766, ...)
```

### Hybrid Workflow (Live + Batch)
```
1. Claude Desktop → MCP → Blender: Build scene interactively
   - Create terrain mesh
   - Place markers
   - Position camera
   - Adjust lighting

2. When ready to render:
   - Claude Desktop → MCP → Blender: Export scene as .blend
   - OR: Use existing subprocess for final render

3. Batch render via existing pipeline:
   blender --background --python mcp_entrypoint.py -- [args]
```

### Potential Conflicts
- Both systems control Blender, but:
  - MCP: Live interactive control
  - Subprocess: Headless batch rendering
- Resolution: Use MCP for scene setup, subprocess for final render

## Troubleshooting Notes

### Common Issues
1. **MCP icon not showing in Claude Desktop**
   - Ensure config JSON is valid (no trailing commas)
   - Fully close and restart Claude Desktop
   - Check Developer Console for errors

2. **Server not responding on port 9876**
   - Verify add-on is enabled in Blender
   - Check "Start MCP Server" was clicked
   - Look for port conflicts: `netstat -an | findstr 9876`

3. **Tools available but commands fail**
   - Blender must be in foreground/active
   - Check Blender console for Python errors
   - Verify bpy operations are permitted in current context

## Version Compatibility Matrix

| Blender | Add-on | NodeJS | Claude Desktop | Status |
|---------|--------|--------|----------------|--------|
| 4.4+ | Latest | 18+ | Latest | Recommended |
| 4.0-4.3 | Latest | 18+ | Latest | May work |
| 3.6 | Older | 16+ | Latest | Limited support |

## Next Research Steps
- [x] Verify exact NodeJS version required → npm/npx 10.8.2 confirmed
- [ ] Check ahujasid/blender-mcp README for specific instructions
- [ ] Document exact tool schemas from add-on source
- [ ] Test with simple "create cube" command

---

## Session Log: 2026-01-04

### Ready for Phase 2
Environment verified. Proceeding with add-on download and installation.

### Claude Desktop Config Path
```
C:\Users\chris\AppData\Roaming\Claude\claude_desktop_config.json
```

### Blender MCP Config (Confirmed - uses uvx)
Add this to `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "blender": {
      "command": "uvx",
      "args": ["blender-mcp"]
    }
  }
}
```
**Note:** Requires `uv` package manager installed first.

### Blender Version Note
- Installed: **4.3.2** (2024-12-17 build)
- Transcript referenced: 4.4
- Should work - both are 4.x series, add-on targets modern Blender API
