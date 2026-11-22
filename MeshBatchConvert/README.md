# MeshBatchConvert

Fusion 360 script to batch convert mesh bodies to parametric BRep.

## Overview

These scripts automate the conversion of imported mesh bodies (e.g., from SketchUp) to parametric solid bodies in Fusion 360. The conversion process includes:

1. **Repair** - Fixes mesh issues using the Wrap method
2. **Generate Face Groups** (optional) - Creates face groups for curved surfaces using Accurate method with 0.1mm boundary tolerance
3. **Convert** - Converts mesh to parametric BRep using the Prismatic method

## Description

Batch processes **all mesh bodies** throughout the entire design:

- Walks through component hierarchy (children first)
- Preserves component structure
- Processes only direct children of each component (not nested)
- **Merges multiple mesh bodies** in a component before processing
- Handles ~100 mesh bodies automatically
- Provides detailed logging to Text Commands window

For single mesh testing, see [MeshConvertSelected](../MeshConvertSelected/).

## Installation

1. **Mac:**
   ```bash
   ln -s /Users/matt/code/fusion-scripts/MeshBatchConvert \
     ~/Library/Application\ Support/Autodesk/Autodesk\ Fusion\ 360/API/Scripts/MeshBatchConvert
   ```

2. **Windows:**
   ```powershell
   mklink /J "%appdata%\Autodesk\Autodesk Fusion 360\API\Scripts\MeshBatchConvert" "C:\path\to\fusion-scripts\MeshBatchConvert"
   ```

3. In Fusion 360, open **Scripts and Add-Ins** dialog (Shift+S)
4. Look in the **Scripts** tab for **MeshBatchConvert**

## Usage

1. Open your design with mesh bodies in Fusion 360
2. Open Scripts and Add-Ins (Shift+S)
3. Navigate to **Scripts** tab → **MeshBatchConvert** → `MeshBatchConvert.py`
4. Click **Run**
5. Choose whether to generate face groups:
   - **YES**: For bodies with curved surfaces (slower but more accurate)
   - **NO**: For rectilinear bodies only (faster)
6. Wait for processing to complete
7. Check **Text Commands** window for detailed progress

## Workflow Details

### Workflow 1: Rectilinear bodies (NO face groups)
1. Repair → Wrap
2. Convert → Parametric

### Workflow 2: Bodies with curved surfaces (YES face groups)
1. Repair → Wrap
2. Generate Face Groups → Accurate, 0.1mm boundary tolerance
3. Convert → Parametric (Prismatic method uses face groups)

### Workflow 3: Components with multiple mesh bodies
1. Merge all mesh bodies in component
2. Continue with Workflow 1 or 2

## Parameters

- **Repair Type**: Wrap (extended mesh repair)
- **Face Groups Method**: Accurate
- **Boundary Tolerance**: 0.1mm (0.01cm in Fusion's internal units)
- **Convert Operation**: Parametric Feature
- **Convert Method**: Prismatic (uses face groups when available)

## Error Handling

- Each operation is logged to the Text Commands window
- Failed operations are tracked and reported
- Processing continues even if individual bodies fail
- Timeline allows manual fixup of failed conversions later
- Success/failure summary displayed at completion

## Known Issues

### Preview APIs

All mesh operations use **Preview APIs** introduced in:
- `MeshRepairFeatures`: March 2024
- `MeshGenerateFaceGroupsFeatures`: January 2025
- `MeshConvertFeatures`: July 2025
- `MeshCombineFeatures`: January 2025

Preview APIs may change in future Fusion 360 versions.

### Enum Name Uncertainties

Some enum constants may have different names than expected:
- Repair type: `WrapMeshRepairType` vs `ExtendedMeshRepairType`
- Convert method: `PrismaticMeshConvertMethodType` vs `FacetedMeshConvertMethodType`

The scripts try multiple names and fall back to defaults.

### Mesh Reference Invalidation

After each operation (repair, face groups, convert), the mesh body reference becomes invalid. The scripts handle this by:
- Re-fetching mesh references by name after each operation
- This may fail if the mesh name changes during processing

## Testing Approach

1. **Start small**: Test [MeshConvertSelected](../MeshConvertSelected/) on a single known-good mesh
2. **Verify each step**: Check timeline to see if repair, face groups, and convert all succeeded
3. **Test batch on subset**: Hide most bodies, make a few visible, run batch script
4. **Full batch**: Run on complete design once confident

## Timeline and Undo

- Each operation creates a timeline item
- You can roll back the timeline to before the script ran
- Failed conversions can be fixed manually and retried
- Parametric modeling must be enabled for timeline features

## Performance

- Processing ~100 mesh bodies can take significant time
- Face group generation is the slowest step (only for curved surfaces)
- Bottom-up processing (children first) is necessary to avoid reference issues
- Each operation is logged so you can track progress

## Troubleshooting

### "No active Fusion design"
- Ensure a design is open (not just Fusion 360)

### Script doesn't appear in Fusion 360
- Make sure the directory name matches: `MeshBatchConvert`
- Check the symlink is correct
- Restart Fusion 360 if needed

### Individual mesh failures
- Check Text Commands window for specific error messages
- Some meshes may need manual intervention
- Try without face groups first (faster, may work for simpler geometry)

### Reference errors
- The script attempts to handle reference invalidation automatically
- If it fails, check that mesh names are unique in each component

## Development

### API Documentation

This project uses [`fusion-apidocs`](https://github.com/matthewfallshaw/fusion-apidocs) for API documentation lookup:

```bash
cd /Users/matt/code/fusion-scripts/MeshBatchConvert
source .venv/bin/activate

# Look up API objects
fusion-apidocs reference | grep -i MeshRepair

# Show documentation for a specific object
fusion-apidocs show GUID-7AF86CCE-1A10-4F1D-BD17-C1D2E51F350B
```

### Type Checking

```bash
mypy MeshBatchConvert.py
```

## License

Created for personal use by Matt Fallshaw.

## Related

See also:
- [MeshConvertSelected](../MeshConvertSelected/) - Convert a single selected mesh body
- [exportComponentsToSTEP](../exportComponentsToSTEP/) - Export components to STEP files
- [TotalLengthButton](../TotalLengthButton/) - Live total length of selected sketch entities
