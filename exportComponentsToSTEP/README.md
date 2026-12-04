# Export Components to STEP

A Fusion 360 add-in that exports each component or configuration to its own file: components to STEP or 3MF, configurations to STEP.

## Features

- Export each component in the active design to separate STEP files
- Export each configuration in the active design to separate STEP files
- Export each component in the active design to separate 3MF files
- Automatically names files based on component or configuration names
- Removes version suffixes (like _v1, _v42) from filenames for cleaner output
- Adds three buttons to the Utilities › Add-Ins panel

## Installation

For installation instructions, see: https://tapnair.github.io/installation.html

## Usage

### Export Components
1. Open a design with multiple components in Fusion 360
2. Click the "Export Components to STEP" button in the Utilities panel
3. Each component will be exported as a separate STEP file

### Export Configurations
1. Open a configured design in Fusion 360
2. Click the "Export Configurations to STEP" button in the Utilities panel
3. Each configuration will be exported as a separate STEP file

## Output

- You'll be prompted to select a folder for the STEP files (starting in the last folder used, else Downloads)
- Files are named based on component/configuration names with version suffixes removed
- Errors are shown in a dialog; success is reported in the TEXT COMMANDS palette

## Requirements

- Autodesk Fusion 360
- Python support enabled in Fusion 360