# -*- coding: utf-8 -*-
import adsk.core
import adsk.fusion
import traceback
import os
import re
from typing import Tuple, Optional, List

# Global variables used across functions
app: adsk.core.Application = None
ui: adsk.core.UserInterface = None
design: adsk.fusion.Design = None

def run(context):
    """Main entry point for script"""
    global app, ui, design

    try:
        # Initialize Fusion 360 API
        app = adsk.core.Application.get()
        ui = app.userInterface

        # Get the active design
        design = app.activeProduct
        if not design or not design.designType == adsk.fusion.DesignTypes.ParametricDesignType:
            ui.messageBox('Please open a Fusion 360 parametric design file.')
            return

        # Prompt for the folder containing DXF files
        folder_path = get_folder_path()
        if not folder_path:
            return

        # Process all DXF files in the folder
        dxf_files = get_dxf_files(folder_path)

        if not dxf_files:
            ui.messageBox('No DXF files found in the selected folder.')
            return

        # Initialize result message
        result_msg = ""

        # Check if there are multiple files to process
        if len(dxf_files) > 1:
            progress = ui.createProgressDialog()
            progress.cancelButtonText = 'Cancel'
            progress.isBackgroundTranslucent = False
            progress.title = 'Importing DXF files'
            progress.show('Processing DXF files', '%p%', 0, len(dxf_files))
        else:
            progress = None

        # Process each DXF file
        for i, file_path in enumerate(dxf_files):
            if progress:
                if progress.wasCancelled:
                    break
                progress.progressValue = i
                progress.message = f'Processing: {os.path.basename(file_path)}'

            try:
                # Get the base name without extension for component naming
                base_name = os.path.splitext(os.path.basename(file_path))[0]

                # Extract extrusion height and component name from filename
                height_mm, component_name = parse_filename(os.path.basename(file_path))

                # Use full base name as component name to avoid collisions
                full_component_name = base_name

                # Create a new component for each DXF file
                success = import_and_extrude_dxf(file_path, height_mm, full_component_name)

                if success:
                    result_msg += f"Successfully processed: {full_component_name}\n"
                else:
                    result_msg += f"Failed to process: {full_component_name}\n"

            except Exception as e:
                file_name = os.path.basename(file_path)
                result_msg += f"Error processing {file_name}: {str(e)}\n"

        # Close the progress dialog
        if progress:
            progress.hide()

        # Show results
        if result_msg:
            ui.messageBox(result_msg)

    except Exception:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))


def get_folder_path() -> Optional[str]:
    """Show a folder selection dialog and return the selected path."""
    try:
        folder_dlg = ui.createFolderDialog()
        folder_dlg.title = 'Select folder containing DXF files'

        if folder_dlg.showDialog() != adsk.core.DialogResults.DialogOK:
            return None

        return folder_dlg.folder
    except:
        ui.messageBox('Failed to show folder dialog:\n{}'.format(traceback.format_exc()))
        return None


def get_dxf_files(folder_path: str) -> List[str]:
    """Get all DXF files in the specified folder."""
    dxf_files = []

    try:
        for file in os.listdir(folder_path):
            if file.lower().endswith('.dxf'):
                full_path = os.path.join(folder_path, file)
                dxf_files.append(full_path)
    except:
        ui.messageBox('Failed to read folder contents:\n{}'.format(traceback.format_exc()))

    return dxf_files


def parse_filename(file_name: str) -> Tuple[float, str]:
    """
    Parse the file name to extract the extrusion height and component name.
    Example: "8mm - B06x1 (NEMA 145T).dxf" -> (8.0, "B06x1 (NEMA 145T)")
    """
    # Remove the .dxf extension
    base_name = os.path.splitext(file_name)[0]

    # Extract the height and the component name
    match = re.match(r'(\d+(?:\.\d+)?)mm\s*-\s*(.*)', base_name)

    if not match:
        raise ValueError(f"File name '{file_name}' does not match the expected pattern '[height]mm - [component name].dxf'")

    height_str = match.group(1)
    component_name = match.group(2).strip()

    # Convert height to float
    try:
        height_mm = float(height_str)
    except ValueError:
        raise ValueError(f"Invalid height value '{height_str}' in file name '{file_name}'")

    return height_mm, component_name


def import_and_extrude_dxf(file_path: str, height_mm: float, component_name: str) -> bool:
    """Import a DXF file, create a component, and extrude the profile."""
    try:
        # Create a new component
        root_comp = design.rootComponent
        new_occ = root_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        new_comp = new_occ.component
        new_comp.name = component_name

        # Get the XY plane of the new component
        xyPlane = new_comp.xYConstructionPlane
        
        # Use ImportManager to import the DXF file
        importManager = app.importManager
        dxfOptions = importManager.createDXF2DImportOptions(file_path, xyPlane)
        importResult = importManager.importToTarget(dxfOptions, new_comp)
        
        # Get the resulting sketch from the import operation
        sketch = dxfOptions.results.item(0)

        # Create extrusion input
        profiles = adsk.core.ObjectCollection.create()

        # Check if there are any valid profiles in the sketch
        has_valid_profiles = False
        for profile in sketch.profiles:
            profiles.add(profile)
            has_valid_profiles = True

        if not has_valid_profiles:
            ui.messageBox(f"No valid profiles found in {os.path.basename(file_path)}")
            return False

        # Create an extrusion
        extrudes = new_comp.features.extrudeFeatures
        distance = adsk.core.ValueInput.createByReal(height_mm / 10)  # Convert mm to cm (Fusion's internal units)
        extrude_input = extrudes.createInput(profiles, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        extrude_input.setDistanceExtent(False, distance)
        extrudes.add(extrude_input)

        return True
    except:
        ui.messageBox(f'Failed to process {os.path.basename(file_path)}:\n{traceback.format_exc()}')
        return False