"""
Shared library for mesh conversion operations.

This module contains all the common functions used by both
MeshBatchConvert and MeshConvertSelected scripts.
"""

import adsk.core
import adsk.fusion
import traceback
from typing import List, Optional, Tuple


# Global references (set by main scripts)
app: Optional[adsk.core.Application] = None
ui: Optional[adsk.core.UserInterface] = None


def init(application: adsk.core.Application, user_interface: adsk.core.UserInterface) -> None:
    """Initialize the library with Fusion 360 app and UI references."""
    global app, ui
    app = application
    ui = user_interface


def log(message: str) -> None:
    """Log a message to the Text Commands window."""
    if ui:
        ui.palettes.itemById('TextCommands').writeText(message)


def repair_mesh_wrap(
    component: adsk.fusion.Component,
    mesh_body: adsk.fusion.MeshBody,
) -> bool:
    """Repair a mesh body using the Wrap method."""
    try:
        features = component.features
        repair_features = features.meshRepairFeatures

        input_obj = repair_features.createInput(mesh_body)
        if not input_obj:
            log("  ✗ Failed to create repair input")
            return False

        # Set repair type to Wrap
        try:
            input_obj.meshRepairType = adsk.fusion.MeshRepairTypes.WrapMeshRepairType
        except AttributeError:
            try:
                input_obj.meshRepairType = adsk.fusion.MeshRepairTypes.ExtendedMeshRepairType
            except AttributeError:
                log("  ⚠ Could not set repair type - using default")

        result = repair_features.add(input_obj)
        if result and result.isValid:
            return True
        else:
            log("  ✗ Repair feature returned invalid result")
            return False

    except Exception as e:
        log(f"  ✗ Repair exception: {str(e)}")
        log(f"     {traceback.format_exc()}")
        return False


def generate_face_groups(
    component: adsk.fusion.Component,
    mesh_body: adsk.fusion.MeshBody,
    boundary_tolerance_cm: float = 0.01,
) -> bool:
    """Generate face groups using the Accurate method."""
    try:
        features = component.features
        face_group_features = features.meshGenerateFaceGroupsFeatures

        input_obj = face_group_features.createInput(mesh_body)
        if not input_obj:
            log("  ✗ Failed to create face groups input")
            log(f"     Component: {component.name}")
            log(f"     Mesh body valid: {mesh_body.isValid if mesh_body else 'None'}")
            return False

        # Set to Accurate method
        try:
            input_obj.meshGenerateFaceGroupsMethodType = (
                adsk.fusion.MeshGenerateFaceGroupsMethodTypes.AccurateGenerateFaceGroupsType
            )
        except AttributeError as e:
            log(f"  ⚠ Could not set face groups method type: {str(e)}")

        # Set boundary tolerance (needs ValueInput, not float)
        try:
            tolerance_value = adsk.core.ValueInput.createByReal(boundary_tolerance_cm)
            input_obj.boundaryTolerance = tolerance_value
        except Exception as e:
            log(f"  ⚠ Could not set boundary tolerance: {str(e)}")

        # Execute face group generation
        result = face_group_features.add(input_obj)

        if result and result.isValid:
            return True
        else:
            # Only log details on failure
            log("  ✗ Face groups generation failed")
            if result:
                if hasattr(result, 'healthState'):
                    log(f"     Health state: {result.healthState}")
                if hasattr(result, 'errorOrWarningMessage'):
                    log(f"     Error message: {result.errorOrWarningMessage}")
            else:
                log("     Result was None")
            return False

    except Exception as e:
        log(f"  ✗ Face groups exception: {str(e)}")
        log(f"     Exception type: {type(e).__name__}")
        log("     Full traceback:")
        for line in traceback.format_exc().split('\n'):
            log(f"     {line}")
        return False


def convert_mesh_to_parametric(
    component: adsk.fusion.Component,
    mesh_body: adsk.fusion.MeshBody,
) -> bool:
    """Convert a mesh body to parametric BRep."""
    try:
        features = component.features
        convert_features = features.meshConvertFeatures

        # createInput takes an array of mesh bodies as parameter
        input_obj = convert_features.createInput([mesh_body])
        if not input_obj:
            log("  ✗ Failed to create convert input")
            return False

        # Set operation type to Parametric
        try:
            input_obj.meshConvertOperationType = (
                adsk.fusion.MeshConvertOperationTypes.ParametricFeatureMeshConvertOperationType
            )
        except AttributeError:
            log("  ⚠ Could not set convert operation type - using default")

        # Set method type
        try:
            input_obj.meshConvertMethodType = (
                adsk.fusion.MeshConvertMethodTypes.PrismaticMeshConvertMethodType
            )
        except AttributeError:
            try:
                input_obj.meshConvertMethodType = (
                    adsk.fusion.MeshConvertMethodTypes.FacetedMeshConvertMethodType
                )
            except AttributeError:
                log("  ⚠ Could not set convert method type - using default")

        result = convert_features.add(input_obj)
        if result and result.isValid:
            return True
        else:
            log("  ✗ Conversion returned invalid result")
            return False

    except Exception as e:
        log(f"  ✗ Conversion exception: {str(e)}")
        log(f"     {traceback.format_exc()}")
        return False


def combine_mesh_bodies(
    component: adsk.fusion.Component,
    mesh_bodies: List[adsk.fusion.MeshBody],
) -> Optional[adsk.fusion.MeshBody]:
    """Combine multiple mesh bodies into one."""
    if len(mesh_bodies) < 2:
        return mesh_bodies[0] if mesh_bodies else None

    try:
        features = component.features
        combine_features = features.meshCombineFeatures

        target_body = mesh_bodies[0]
        tool_bodies = mesh_bodies[1:]

        input_obj = combine_features.createInput(target_body, tool_bodies)
        if not input_obj:
            log("  ✗ Failed to create combine input")
            return None

        # Try Merge first (what we want), then fall back to Join
        try:
            input_obj.meshCombineOperationType = (
                adsk.fusion.MeshCombineOperationTypes.MergeMeshCombineType
            )
        except AttributeError:
            try:
                input_obj.meshCombineOperationType = (
                    adsk.fusion.MeshCombineOperationTypes.JoinMeshCombineType
                )
            except AttributeError:
                log("  ⚠ Could not set combine operation type - using default")

        result = combine_features.add(input_obj)
        if result and result.isValid and result.bodies and result.bodies.count > 0:
            log(f"  ✓ Combined {len(mesh_bodies)} mesh bodies")
            return result.bodies.item(0)
        else:
            log("  ✗ Combine failed")
            return None

    except Exception as e:
        log(f"  ✗ Combine exception: {str(e)}")
        log(f"     {traceback.format_exc()}")
        return None


def get_fresh_mesh_reference(
    component: adsk.fusion.Component,
    original_name: str,
) -> Optional[adsk.fusion.MeshBody]:
    """Get a fresh reference to a mesh body after operations."""
    try:
        # Check mesh bodies collection
        for i in range(component.meshBodies.count):
            body = component.meshBodies.item(i)
            if body.name == original_name:
                return body

        # Also check BRep bodies with mesh data
        for body in component.bRepBodies:
            if body.name == original_name:
                if hasattr(body, 'meshManager') and body.meshManager:
                    return body

        return None
    except Exception:
        return None


def process_single_mesh(
    component: adsk.fusion.Component,
    mesh_body: adsk.fusion.MeshBody,
    generate_face_groups_flag: bool = True,
) -> bool:
    """Process a single mesh body through the full workflow."""
    mesh_name = mesh_body.name
    log(f"\nProcessing mesh: {mesh_name}")

    # Step 1: Repair
    log("[1/3] Repairing...")
    if not repair_mesh_wrap(component, mesh_body):
        log("  ✗ Repair failed")
        return False
    log("  ✓ Repair complete")

    # Get fresh reference
    mesh_body = get_fresh_mesh_reference(component, mesh_name)
    if not mesh_body:
        log("  ✗ Could not get fresh mesh reference after repair")
        return False

    # Step 2: Generate face groups (optional)
    if generate_face_groups_flag:
        log("[2/3] Generating face groups...")
        if not generate_face_groups(component, mesh_body):
            log("  ✗ Face groups generation failed")
            return False
        log("  ✓ Face groups complete")

        # Get fresh reference
        mesh_body = get_fresh_mesh_reference(component, mesh_name)
        if not mesh_body:
            log("  ✗ Could not get fresh mesh reference after face groups")
            return False
    else:
        log("[2/3] Skipping face groups generation")

    # Step 3: Convert to parametric
    log("[3/3] Converting to parametric...")
    if not convert_mesh_to_parametric(component, mesh_body):
        log("  ✗ Conversion failed")
        return False
    log("  ✓ Conversion complete")

    log(f"\n✓✓✓ Successfully processed {mesh_name}")
    return True


def get_direct_mesh_bodies(component: adsk.fusion.Component) -> List[adsk.fusion.MeshBody]:
    """Get mesh bodies directly in this component."""
    direct_meshes = []
    try:
        for i in range(component.meshBodies.count):
            mesh = component.meshBodies.item(i)
            if mesh and mesh.assemblyContext is None:
                direct_meshes.append(mesh)
    except Exception as e:
        log(f"Error getting mesh bodies: {str(e)}")
    return direct_meshes


def process_component(
    component: adsk.fusion.Component,
    generate_face_groups_flag: bool = True,
) -> Tuple[int, int]:
    """Process all direct mesh bodies in a component."""
    mesh_bodies = get_direct_mesh_bodies(component)

    if not mesh_bodies:
        return (0, 0)

    log("\n" + "="*60)
    log(f"Component: {component.name} - Found {len(mesh_bodies)} mesh bodies")
    log("="*60)

    successful = 0
    failed = 0

    # If multiple meshes, combine them first
    if len(mesh_bodies) > 1:
        log(f"\nCombining {len(mesh_bodies)} mesh bodies...")
        combined_mesh = combine_mesh_bodies(component, mesh_bodies)
        if combined_mesh:
            mesh_bodies = [combined_mesh]
        else:
            log("  ✗ Failed to combine, refreshing mesh body list...")
            # Get fresh list of mesh bodies after failed combine
            # (the combine may have partially succeeded or invalidated references)
            mesh_bodies = get_direct_mesh_bodies(component)
            if not mesh_bodies:
                log("  ✗ No mesh bodies found after failed combine")
                return (0, 0)
            log(f"  ℹ Found {len(mesh_bodies)} mesh bodies after refresh")

    # Process each mesh body
    for mesh_body in mesh_bodies:
        try:
            if process_single_mesh(component, mesh_body, generate_face_groups_flag):
                successful += 1
            else:
                failed += 1
        except Exception as e:
            log(f"  ✗ Unhandled exception: {str(e)}")
            log(traceback.format_exc())
            failed += 1

    return (successful, failed)


def process_all_components(
    component: adsk.fusion.Component,
    generate_face_groups_flag: bool = True,
) -> Tuple[int, int]:
    """Recursively process all components (children first)."""
    total_successful = 0
    total_failed = 0

    # Process child components first
    for occurrence in component.occurrences:
        child_component = occurrence.component
        (child_success, child_fail) = process_all_components(
            child_component,
            generate_face_groups_flag
        )
        total_successful += child_success
        total_failed += child_fail

    # Then process this component
    (comp_success, comp_fail) = process_component(component, generate_face_groups_flag)
    total_successful += comp_success
    total_failed += comp_fail

    return (total_successful, total_failed)
