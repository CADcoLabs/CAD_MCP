# Task: Delete Part

## Description
Remove a part or assembly from the document.

## API Methods
- `ISD.CAD.Data.Part.Delete`

## Python Example
```python
part_to_delete = PartService.Find("ObsoletePart")
if part_to_delete:
    part_to_delete.Delete()
```
