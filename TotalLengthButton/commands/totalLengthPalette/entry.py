import json
import adsk.core
import adsk.fusion
import os
from ...lib import fusionAddInUtils as futil
from ... import config

app = adsk.core.Application.get()
ui = app.userInterface


# Handler for selection changes
class SelectionChangedHandler:
    def __init__(self, palette):
        self.palette = palette
        
    def notify(self, args: adsk.core.ActiveSelectionEventArgs):
        try:
            # When selection changes, recalculate total length
            calculate_total_length(self.palette)
        except:
            futil.handle_error('SelectionChangedHandler.notify')


# Handler for sketch edit commands starting
class CommandStartHandler:
    def __init__(self, palette):
        self.palette = palette
        
    def notify(self, args):
        try:
            # Check if the palette is still valid
            if not self.palette.isValid:
                return
                
            # Cast the args to the correct type
            eventArgs = adsk.core.CommandEventArgs.cast(args)
            
            # Check if we have a valid commandId
            if not eventArgs or not hasattr(eventArgs, 'commandId') or not eventArgs.commandId:
                return
                
            cmdId = eventArgs.commandId
            
            # Check if this is a sketch edit command
            if cmdId == 'SketchEditCmd':
                # Wait a brief moment for the sketch to be fully activated
                import time
                time.sleep(0.1)
                # Update the environment
                check_environment(self.palette)
        except:
            futil.handle_error('CommandStartHandler.notify')


# Handler for sketch edit commands ending
class CommandTerminateHandler:
    def __init__(self, palette):
        self.palette = palette
        
    def notify(self, args):
        try:
            # Check if the palette is still valid
            if not self.palette.isValid:
                return
                
            # Cast the args to the correct type
            eventArgs = adsk.core.CommandEventArgs.cast(args)
            
            # Check if we have a valid commandId
            if not eventArgs or not hasattr(eventArgs, 'commandId') or not eventArgs.commandId:
                return
                
            cmdId = eventArgs.commandId
            
            # Check if this is a sketch edit command
            if cmdId == 'SketchEditCmd':
                # Update the environment
                check_environment(self.palette)
        except:
            futil.handle_error('CommandTerminateHandler.notify')

# Command information
CMD_ID = config.total_length_cmd_id
CMD_NAME = 'Total Length'
CMD_Description = 'Shows the total length of selected sketch objects'
PALETTE_NAME = 'Total Length'
IS_PROMOTED = True

# Palette information
PALETTE_ID = config.total_length_palette_id
PALETTE_URL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resources', 'html', 'index.html')
PALETTE_URL = PALETTE_URL.replace('\\', '/')
PALETTE_DOCKING = adsk.core.PaletteDockingStates.PaletteDockStateRight

# UI location
WORKSPACE_ID = config.WORKSPACE_ID
PANEL_ID = config.PANEL_ID
COMMAND_BESIDE_ID = config.COMMAND_BESIDE_ID

# Resource location for command icons
ICON_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resources', '')

# Local event handlers
local_handlers = []
selection_handlers = []
command_handlers = []
document_handlers = []
workspace_handlers = []


# Executed when add-in is run
def start():
    # Create a command Definition
    cmd_def = ui.commandDefinitions.addButtonDefinition(CMD_ID, CMD_NAME, CMD_Description, ICON_FOLDER)

    # Define an event handler for the command created event
    futil.add_handler(cmd_def.commandCreated, command_created)

    # Add the button to the UI
    workspace = ui.workspaces.itemById(WORKSPACE_ID)
    panel = workspace.toolbarPanels.itemById(PANEL_ID)
    
    # Create the button command control in the UI
    control = panel.controls.addCommand(cmd_def, COMMAND_BESIDE_ID, False)
    control.isPromoted = IS_PROMOTED


# Executed when add-in is stopped
def stop():
    # Get the various UI elements for this command
    workspace = ui.workspaces.itemById(WORKSPACE_ID)
    panel = workspace.toolbarPanels.itemById(PANEL_ID)
    command_control = panel.controls.itemById(CMD_ID)
    command_definition = ui.commandDefinitions.itemById(CMD_ID)
    palette = ui.palettes.itemById(PALETTE_ID)

    # Delete the button command control
    if command_control:
        command_control.deleteMe()

    # Delete the command definition
    if command_definition:
        command_definition.deleteMe()

    # Delete the Palette
    if palette:
        palette.deleteMe()

    # Clear all handlers
    global selection_handlers, command_handlers, document_handlers, workspace_handlers
    selection_handlers = []
    command_handlers = []
    document_handlers = []
    workspace_handlers = []


# Function that is called when a user clicks the command button in the UI
def command_created(args: adsk.core.CommandCreatedEventArgs):
    # Create the event handlers you will need for this instance of the command
    futil.add_handler(args.command.execute, command_execute, local_handlers=local_handlers)
    futil.add_handler(args.command.destroy, command_destroy, local_handlers=local_handlers)


# Execute event handler - creates or shows the palette
def command_execute(args: adsk.core.CommandEventArgs):

    # Create or show the palette
    palettes = ui.palettes
    palette = palettes.itemById(PALETTE_ID)
    
    if palette is None:
        # Create the palette
        palette = palettes.add(
            id=PALETTE_ID,
            name=PALETTE_NAME,
            htmlFileURL=PALETTE_URL,
            isVisible=True,
            showCloseButton=True,
            isResizable=True,
            width=300,
            height=200,
            useNewWebBrowser=True
        )
        
        # Add event handlers for the palette
        futil.add_handler(palette.closed, palette_closed)
        futil.add_handler(palette.incomingFromHTML, palette_incoming)
        
        # Add handler for edit object changes
        setup_edit_object_tracking(palette)
    else:
        # Just show the palette if it exists
        palette.isVisible = True
        
        # Make sure the edit object handler is active
        setup_edit_object_tracking(palette)
    
    if palette.dockingState == adsk.core.PaletteDockingStates.PaletteDockStateFloating:
        palette.dockingState = PALETTE_DOCKING

    palette.isVisible = True


# Check environment and set up selection tracking if in a sketch
def check_environment(palette, log_update=False):
    message_action = 'updateStatus'
    
    # Try to get the active sketch
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        message_data = {
            'status': 'Not in Fusion Design environment',
            'inSketch': False
        }
        
        # Send the message to the palette
        message_json = json.dumps(message_data)
        palette.sendInfoToHTML(message_action, message_json)
        return
    
    # Check if we're editing a sketch
    edit_object = app.activeEditObject
    if edit_object and edit_object.objectType == adsk.fusion.Sketch.classType():
        # We're in a sketch
        message_data = {
            'status': 'Ready - In active sketch',
            'inSketch': True
        }
        
        # Send the message to the palette
        message_json = json.dumps(message_data)
        palette.sendInfoToHTML(message_action, message_json)
        
        # Set up selection tracking
        setup_selection_tracking(palette)
        
        # Calculate initial length (if anything is already selected)
        calculate_total_length(palette)
    else:
        # Not in a sketch
        message_data = {
            'status': 'Not editing a sketch - please double-click a sketch to edit',
            'inSketch': False
        }
        
        # Send the message to the palette
        message_json = json.dumps(message_data)
        palette.sendInfoToHTML(message_action, message_json)


# Set up selection tracking by attaching to the activeSelectionChanged event
def setup_selection_tracking(palette):
    global selection_handlers
    
    # Clear any existing handlers (not actually needed but good practice)
    selection_handlers = []
    
    # Create a new selection handler
    selection_handler = SelectionChangedHandler(palette)
    futil.add_handler(ui.activeSelectionChanged, selection_handler.notify, local_handlers=selection_handlers)


# Set up tracking for sketch edit commands starting and ending
def setup_edit_object_tracking(palette):
    global command_handlers
    
    # Clear any existing handlers
    command_handlers = []
    
    # Create command handlers
    start_handler = CommandStartHandler(palette)
    term_handler = CommandTerminateHandler(palette)
    
    # Add handlers for command events
    futil.add_handler(ui.commandStarting, start_handler.notify, local_handlers=command_handlers)
    futil.add_handler(ui.commandTerminated, term_handler.notify, local_handlers=command_handlers)
    
    # Also start a periodic check (every 2 seconds) to ensure our status stays in sync
    setup_periodic_check(palette)


# Set up a periodic check to keep status up to date
def setup_periodic_check(palette):
    import threading
    
    # Function to check status and restart timer
    def check_and_restart():
        try:
            if palette.isValid:
                # Run environment check - using a quiet variant to reduce log noise
                check_environment(palette, log_update=False)
                # Restart timer
                timer = threading.Timer(2.0, check_and_restart)
                timer.daemon = True
                timer.start()
                command_handlers.append(timer)  # Store timer in command_handlers for cleanup
        except:
            futil.handle_error('periodic_check')
    
    # Start the first timer
    timer = threading.Timer(2.0, check_and_restart)
    timer.daemon = True
    timer.start()
    command_handlers.append(timer)


# Calculate total length of selected sketch objects and update the palette
def calculate_total_length(palette):
    total_length = 0
    count = 0
    
    # Get the current selections
    selections = ui.activeSelections
    
    for i in range(selections.count):
        selection = selections.item(i)
        entity = selection.entity
        
        # Check the type of the selected entity
        if entity.objectType == adsk.fusion.SketchLine.classType():
            # It's a line
            line = adsk.fusion.SketchLine.cast(entity)
            total_length += line.length
            count += 1
            
        elif entity.objectType == adsk.fusion.SketchArc.classType():
            # It's an arc
            arc = adsk.fusion.SketchArc.cast(entity)
            total_length += arc.length
            count += 1
            
        elif entity.objectType == adsk.fusion.SketchCircle.classType():
            # It's a circle
            circle = adsk.fusion.SketchCircle.cast(entity)
            total_length += circle.length  # Circumference
            count += 1
            
        elif entity.objectType == adsk.fusion.SketchFittedSpline.classType() or \
             entity.objectType == adsk.fusion.SketchControlPointSpline.classType():
            # It's a spline
            spline = entity  # Both spline types have a length property
            total_length += spline.length
            count += 1
    
    # Format the total length using the current units
    if count > 0:
        design = adsk.fusion.Design.cast(app.activeProduct)
        units_mgr = design.unitsManager
        length_string = units_mgr.formatInternalValue(
            total_length,
            units_mgr.defaultLengthUnits,
            True
        )
    else:
        length_string = "0"
    
    # Update the palette with the total length
    message_action = 'updateLength'
    message_data = {
        'length': length_string,
        'count': count
    }
    
    message_json = json.dumps(message_data)
    palette.sendInfoToHTML(message_action, message_json)


# Palette closed event handler
def palette_closed(args: adsk.core.UserInterfaceGeneralEventArgs):
    # Clean up any event handlers
    global selection_handlers, command_handlers, document_handlers, workspace_handlers
    selection_handlers = []
    command_handlers = []
    document_handlers = []
    workspace_handlers = []


# Handle messages from the palette
def palette_incoming(html_args: adsk.core.HTMLEventArgs):
    message_data = json.loads(html_args.data)
    message_action = html_args.action
    
    if message_action == 'htmlLoaded':
        # HTML page has loaded, now we can check environment
        check_environment(html_args.firingEvent.sender)
        html_args.returnData = 'Environment checked'
    else:
        # For other messages, just acknowledge without logging
        html_args.returnData = 'OK'


# Command destroy event handler
def command_destroy(args: adsk.core.CommandEventArgs):
    global local_handlers
    local_handlers = []