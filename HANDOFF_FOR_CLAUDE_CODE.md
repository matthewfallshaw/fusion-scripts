# Fusion 360 Mesh Batch Conversion — Claude Code Handoff

## Problem Statement

Matt has a complex assembly imported from SketchUp into Fusion 360 containing ~100 mesh bodies nested in components. Every mesh body needs:
1. Repair (open boundaries, self-intersections)
2. Face group generation (for curved surfaces)
3. Conversion to parametric BRep

His current **manual workflow** varies by body complexity:

### Workflow 1: Rectilinear bodies (majority)
1. Prepare > Repair > Wrap
2. Modify > Convert > Parametric

### Workflow 2: Bodies with curved surfaces (most curved)
1. Prepare > Repair > Wrap
2. Prepare > Generate face groups > Accurate > Boundary tolerance: 0.1mm
3. Modify > Convert > Parametric

### Workflow 3: Bodies needing manual face group fixes
1. Prepare > Repair > Wrap
2. Prepare > Generate face groups > Accurate > Boundary tolerance: 0.1mm
3. Modify > Direct edit > manually fix face groups
4. Modify > Convert > Parametric

### Workflow 4: Components with multiple mesh bodies
1. Modify > Combine > Merge > select all bodies in component
2. Continue with workflow 1-3 above

### Workflow 5: Edge cases
Some bodies fail and need manual intervention — acceptable to skip these in automation.

## Key Requirements

1. **Preserve component structure** — don't flatten the hierarchy
2. **Process direct children only** — when processing a component, only handle mesh bodies directly in that component, not in child components
3. **Merge before convert** — if a component has multiple direct mesh bodies, merge them first
4. **Consistent parameters**:
   - Repair type: Wrap
   - Face groups: Accurate method, 0.1mm boundary tolerance
   - Convert: Parametric operation, Prismatic method (uses face groups)
5. **Error handling**: Log failures, continue processing other bodies. Timeline allows manual fixup later.

## API Research Summary

I searched for Fusion 360 API coverage. Here's what I found:

### APIs Available (all Preview status)

| Feature | API Objects | Introduced |
|---------|-------------|------------|
| Mesh Repair | `MeshRepairFeature`, `MeshRepairFeatures`, `MeshRepairFeatureInput` | March 2024 |
| Generate Face Groups | `MeshGenerateFaceGroupsFeature`, `MeshGenerateFaceGroupsFeatures`, `MeshGenerateFaceGroupsFeatureInput` | January 2025 |
| Convert Mesh | `MeshConvertFeature`, `MeshConvertFeatures`, `MeshConvertFeatureInput` | July 2025 |
| Mesh Combine | `MeshCombineFeature`, `MeshCombineFeatures`, `MeshCombineFeatureInput` | Unknown (need to verify) |

### CORRECTION NEEDED

In my initial scripts, I assumed Mesh Repair had no API and used text commands. **This is wrong** — `MeshRepairFeatures` exists (March 2024). The scripts should be updated to use the proper API.

### Text Command Fallbacks (from forum posts)

If APIs aren't available or fail, text commands can be used:

```python
# Repair > Wrap
app.executeTextCommand("Commands.Start ParaMeshRepairCommand")
app.executeTextCommand("Commands.SetString infoRepairType infoTypeExtended")  # Wrap
app.executeTextCommand("NuCommands.CommitCmd")

# Mesh Combine > Merge
app.executeTextCommand("Commands.Start MeshCombineCommand")
app.executeTextCommand("Commands.SetString meshCombineType meshCombineMerge")
app.executeTextCommand("NuCommands.CommitCmd")

# Convert to BRep (older method)
app.executeTextCommand("Commands.Start Mesh2BRepCommand")
app.executeTextCommand("NuCommands.CommitCmd")
```

## API Documentation Access

Use the `fusion-apidocs` CLI tool (https://github.com/matthewfallshaw/fusion-apidocs):

```bash
# Search for objects
fusion-apidocs search MeshRepair

# Show full documentation for an object by GUID
fusion-apidocs show GUID-96FF88A8-0028-4D2B-A121-394823078D44

# Show with URLs
fusion-apidocs --show-urls show GUID-...
```

### Key GUIDs to look up

- `MeshRepairFeature`: GUID-96FF88A8-0028-4D2B-A121-394823078D44
- `MeshRepairFeatures`: (search for it)
- `MeshRepairFeatureInput`: (search for it)
- `MeshRepairTypes`: (enum for repair type — need WrapMeshRepairType)
- `MeshGenerateFaceGroupsFeature`: GUID-7CD5D349-BB74-4A93-A78E-4F71B4D67B62
- `MeshGenerateFaceGroupsFeatures`: GUID-C752F65E-2D68-402F-ACA5-974718B09482
- `MeshGenerateFaceGroupsFeatureInput`: GUID-265D3D2C-E796-4EF2-AB81-9183802B5CC2
- `MeshConvertFeature`: (search for it)
- `MeshConvertFeatures`: (search for it)
- `MeshCombineFeature`: (search for it)

## Current Script State

I created three scripts, but they need revision now that we know the Repair API exists:

### 1. `mesh_batch_convert.py`
- Walks entire document recursively (children first)
- For each component: merge direct mesh bodies if >1, then process each
- Uses text commands for repair (WRONG — should use API)
- Uses API for face groups with text command fallback (OK)
- Uses API for convert with text command fallback (OK)

### 2. `mesh_convert_selected.py`
- Processes single selected mesh body
- Full workflow: repair → face groups → convert
- Same API/text command issues as batch script

### 3. `mesh_facegroups_convert.py`
- Skips repair
- Just face groups → convert
- For bodies already repaired

## What Needs Doing

1. **Look up the actual MeshRepairFeatures API** — find `createInput()`, understand `MeshRepairTypes` enum (need `WrapMeshRepairType`)

2. **Look up MeshCombineFeatures API** — verify it exists and how to use it for Merge operation

3. **Rewrite repair function** to use proper API:
```python
def repair_mesh_wrap_api(
    component: adsk.fusion.Component,
    mesh_body: adsk.fusion.MeshBody,
) -> bool:
    features = component.features
    repair_features = features.meshRepairFeatures
    input_obj = repair_features.createInput(mesh_body)
    input_obj.meshRepairType = adsk.fusion.MeshRepairTypes.WrapMeshRepairType
    result = repair_features.add(input_obj)
    return result is not None and result.isValid
```

4. **Similar rewrite for mesh combine** if API exists

5. **Test and iterate** — the scripts may need adjustment based on actual API behavior

## Fusion 360 API Patterns

Standard pattern for creating features:

```python
# Get the features collection from component
features = component.features

# Get the specific feature collection (e.g., extrudeFeatures, meshRepairFeatures)
specific_features = features.meshRepairFeatures

# Create an input object
input_obj = specific_features.createInput(...)

# Configure the input
input_obj.someProperty = someValue

# Execute by adding
result = specific_features.add(input_obj)
```

For mesh operations, you typically need to re-fetch the mesh body after each operation because the original reference becomes invalid.

## Units

Fusion internal units are **centimeters**. So:
- 0.1mm = 0.01cm
- Boundary tolerance of 0.1mm → `input_obj.boundaryTolerance = 0.01`

## Error Handling Approach

```python
try:
    # Attempt operation
    result = some_features.add(input_obj)
    if result and result.isValid:
        return True
    return False
except Exception:
    return False
```

On failure, log the error and continue with the next body. The timeline captures each operation, so Matt can manually fix failures later.

## File Locations

Scripts go in:
- Windows: `%appdata%\Autodesk\Autodesk Fusion 360\API\Scripts\<ScriptName>\<ScriptName>.py`
- Mac: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/Scripts/<ScriptName>/<ScriptName>.py`

## Testing Approach

1. Start with single-body script on a known-good mesh
2. Verify each step works individually
3. Then test batch on a small subset (maybe hide most bodies, process visible only?)
4. Finally run on full document

Matt has parametric modeling enabled, so timeline rollback is available for fixing issues.
