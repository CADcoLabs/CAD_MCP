# Task: Set Part Attributes

## Description
Modify or add metadata attributes to a part.

## API Methods
- `ISD.CAD.Data.AttributeSet`
- `ISD.CAD.Data.Part.SetAttributes`

## Python Example
```python
attributes = part.GetAttributes()
attributes.SetValue("Material", "Steel S235")
part.SetAttributes(attributes)
```
