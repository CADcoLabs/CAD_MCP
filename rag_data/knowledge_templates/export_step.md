# Task: Export to STEP File

## Description
Export the current assembly or selected parts to a STEP (.stp) file.

## API Methods
- `ISD.CAD.IO.Export`
- `ISD.CAD.IO.StepExport`

## Python Example
```python
from ISD.CAD.IO import StepExport

exporter = StepExport()
exporter.FilePath = "C:\temp\output.stp"
exporter.Export()
```
