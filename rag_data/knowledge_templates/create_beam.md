# Task: Create a Structural Beam

## Description
Create a linear beam element (e.g., I-beam, U-profile) defined by a profile and length/points.

## API Methods
- `ISD.CAD.Creators.BeamCreator`
- `ISD.CAD.Creators.BeamCreator.Create`

## Python Example
```python
import clr
clr.AddReference("ISD.CAD.Creators")
from ISD.CAD.Creators import BeamCreator

creator = BeamCreator()
# Profile, height, width, length, position
beam = creator.Create("IPE 200", 200.0, 100.0, 5000.0, [0.0, 0.0, 0.0])
```
