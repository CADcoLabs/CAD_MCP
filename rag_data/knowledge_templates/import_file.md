# Task: Import 3D Model File

## Description
Import an external CAD file (STEP, IGES, DXF) into the current document.

## API Methods
- `ISD.CAD.IO.Import`

## Python Example
```python
from ISD.CAD.IO import Import

importer = Import()
importer.ImportFile("C:\temp\input.stp")
```
