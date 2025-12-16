"""
Batch convert mesh bodies to parametric BRep throughout a Fusion 360 design.

This script walks through all components in the active design and processes mesh bodies by:
1. Merging multiple mesh bodies in a component (if needed)
2. Repairing meshes (wrap method)
3. Generating face groups (accurate method, 0.1mm tolerance) - optional
4. Converting to parametric BRep (prismatic method)

Preserves component hierarchy and processes direct children only.
"""

import adsk.core
import adsk.fusion
import sys
import os
import traceback

# Add script directory to Python path for imports
script_dir = os.path.dirname(os.path.realpath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

import mesh_convert_lib as lib


# Global variables for Fusion 360 app and UI
app = adsk.core.Application.get()
ui = app.userInterface


def run(_context: dict) -> None:
    """Main entry point for the script."""
    try:
        # Initialize the library with app and ui
        lib.init(app, ui)

        lib.log("\n" + "="*60)
        lib.log("MESH BATCH CONVERSION STARTING")
        lib.log("="*60)

        # Get the active design
        design = app.activeProduct
        if not design:
            ui.messageBox('No active Fusion design', 'Error')
            return

        if not isinstance(design, adsk.fusion.Design):
            ui.messageBox('Active product is not a Fusion design', 'Error')
            return

        # Always generate face groups
        generate_face_groups_flag = True

        lib.log("\nSettings:")
        lib.log("  - Generate face groups: YES (always enabled)")
        lib.log("  - Boundary tolerance: 0.1mm (0.01cm)")
        lib.log("  - Repair method: Wrap")
        lib.log("  - Convert method: Parametric (Prismatic)")
        lib.log("")

        # Get root component
        root_component = design.rootComponent

        # Process all components
        (total_successful, total_failed) = lib.process_all_components(
            root_component,
            generate_face_groups_flag
        )

        # Summary
        lib.log(f"\n✓ Batch conversion complete: {total_successful}/{total_successful + total_failed} meshes")

        if total_failed > 0:
            ui.messageBox(
                f'{total_failed} mesh(es) failed to convert.\n\nCheck Text Commands window for details.',
                'Some Conversions Failed',
                adsk.core.MessageBoxButtonTypes.OKButtonType,
                adsk.core.MessageBoxIconTypes.WarningIconType
            )

    except Exception as e:
        lib.log("\n✗✗✗ FATAL ERROR ✗✗✗")
        lib.log(f"{str(e)}")
        lib.log(traceback.format_exc())
        if ui:
            ui.messageBox(f'Error: {str(e)}')
