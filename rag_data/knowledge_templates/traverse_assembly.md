# Task: Traverse Assembly Structure

## Description
Walk through the assembly tree to inspect sub-assemblies and parts.

## API Methods
- `ISD.CAD.Data.Assembly`
- `ISD.CAD.Data.Component.GetChildren`

## Python Example
```python
def traverse(component, level=0):
    print("  " * level + component.Name)
    for child in component.GetChildren():
        traverse(child, level + 1)

root = HicadConnection.ActiveDocument.GetRootAssembly()
traverse(root)
```
