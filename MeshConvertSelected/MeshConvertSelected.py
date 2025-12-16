"""
Convert selected mesh body or component meshes to parametric BRep.

This script processes the currently selected entity:
- If a mesh body is selected: converts just that mesh
- If a component/occurrence is selected: converts all meshes in that component and children

Workflow:
1. Repairing (wrap method)
2. Generating face groups (accurate method, 0.1mm tolerance) - always enabled
3. Converting to parametric BRep (prismatic method)

Useful for testing the conversion workflow on individual meshes or components.
"""

import adsk.core
import adsk.fusion
import sys
import os
import traceback
from typing import Optional, Union

# Add script directory to Python path for imports
script_dir = os.path.dirname(os.path.realpath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

import mesh_convert_lib as lib


# Global variables for Fusion 360 app and UI
app = adsk.core.Application.get()
ui = app.userInterface


def get_selection() -> Optional[Union[tuple, adsk.fusion.Component]]:
    """
    Get the currently selected entity.

    Returns:
        - Tuple of (mesh_body, component) if a mesh body is selected
        - Component if a component/occurrence is selected
        - None if nothing relevant is selected
    """
    try:
        selection = ui.activeSelections
        if selection.count == 0:
            return None

        for i in range(selection.count):
            selected_entity = selection.item(i).entity

            # Check if it's a mesh body
            if isinstance(selected_entity, adsk.fusion.MeshBody):
                component = selected_entity.parentComponent
                return (selected_entity, component)

            # Check if it's a BRepBody with mesh data
            if isinstance(selected_entity, adsk.fusion.BRepBody):
                if hasattr(selected_entity, 'meshManager') and selected_entity.meshManager:
                    component = selected_entity.parentComponent
                    return (selected_entity, component)

            # Check if it's an Occurrence
            if isinstance(selected_entity, adsk.fusion.Occurrence):
                return selected_entity.component

            # Check if it's a Component
            if isinstance(selected_entity, adsk.fusion.Component):
                return selected_entity

        return None

    except Exception as e:
        lib.log(f"Error getting selection: {str(e)}")
        lib.log(traceback.format_exc())
        return None


def run(_context: dict) -> None:
    """Main entry point for the script."""
    try:
        # Initialize the library with app and ui
        lib.init(app, ui)

        lib.log("\n" + "="*60)
        lib.log("CONVERT SELECTED MESH/COMPONENT")
        lib.log("="*60)

        # Get the active design
        design = app.activeProduct
        if not design or not isinstance(design, adsk.fusion.Design):
            ui.messageBox('No active Fusion design', 'Error')
            return

        # Get selection
        selection_data = get_selection()
        if not selection_data:
            ui.messageBox(
                'Please select:\n'
                '- A mesh body to convert just that mesh\n'
                '- A component to convert all meshes in that component and children',
                'Nothing Selected',
                adsk.core.MessageBoxButtonTypes.OKButtonType,
                adsk.core.MessageBoxIconTypes.WarningIconType
            )
            return

        lib.log("\nSettings:")
        lib.log("  - Generate face groups: YES (always enabled)")
        lib.log("  - Boundary tolerance: 0.1mm (0.01cm)")
        lib.log("  - Repair method: Wrap")
        lib.log("  - Convert method: Parametric (Prismatic)")
        lib.log("")

        # Process based on selection type
        if isinstance(selection_data, tuple):
            # Single mesh body selected
            mesh_body, component = selection_data
            lib.log(f"Selected: Mesh body '{mesh_body.name}' in component '{component.name}'")

            success = lib.process_single_mesh(component, mesh_body, generate_face_groups_flag=True)

            if success:
                lib.log(f"\n✓ Successfully converted mesh '{mesh_body.name}'")
            else:
                lib.log("\n✗ Conversion failed - see details above")
                ui.messageBox(
                    f"Conversion failed for '{mesh_body.name}'.\n\nCheck Text Commands window for details.",
                    'Conversion Failed',
                    adsk.core.MessageBoxButtonTypes.OKButtonType,
                    adsk.core.MessageBoxIconTypes.WarningIconType
                )

        elif isinstance(selection_data, adsk.fusion.Component):
            # Component selected
            component = selection_data
            lib.log(f"Selected: Component '{component.name}'")
            lib.log("Will process all mesh bodies in this component and its children")

            (total_successful, total_failed) = lib.process_all_components(component, generate_face_groups_flag=True)

            lib.log(f"\n✓ Processed {total_successful}/{total_successful + total_failed} meshes successfully")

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
            ui.messageBox(f'Error: {str(e)}', 'Error')
