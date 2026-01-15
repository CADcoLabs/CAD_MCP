# Task: Create Sheet Metal

## Description
Create a sheet metal plate with defined thickness and contour.

## API Methods
- `ISD.CAD.Creators.SheetMetalCreator`
- `ISD.CAD.SheetMetal.SheetAlongSketchCreator2`

## Python Example
```python
from ISD.CAD.SheetMetal import SheetAlongSketchCreator2

creator = SheetAlongSketchCreator2()
creator.Thickness = 10.0
# Define sketch/contour...
# creator.SetSketch(...)
sheet = creator.Create()
```
