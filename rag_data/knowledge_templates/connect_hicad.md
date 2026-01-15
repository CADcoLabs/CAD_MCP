# Task: Connect to HiCAD Application

## Description
Establish a connection to the running HiCAD instance to perform API operations.

## API Methods
- `ISD.CAD.Base.HicadConnection`
- `ISD.CAD.Base.HicadConnection.Open`

## Python Example
```python
import clr
clr.AddReference("ISD.CAD.Base")
from ISD.CAD.Base import HicadConnection

conn = HicadConnection()
if conn.Open():
    print("Connected to HiCAD!")
else:
    print("Failed to connect.")
```
