# Task: Query Parts with Filter

## Description
Find parts in the document/assembly matching specific criteria (name, article number).

## API Methods
- `ISD.CAD.Data.PartService`
- `ISD.CAD.Data.PartService.GetParts`
- `ISD.CAD.Data.Filter`

## Python Example
```python
# Assuming connection
from ISD.CAD.Data import PartService, Filter

parts = PartService.GetParts(Filter.Name == "Plate*")
for part in parts:
    print(part.Name)
```
