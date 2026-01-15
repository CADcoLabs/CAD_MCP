# Task: Get Part Attributes

## Description
Retrieve metadata (attributes) from a specific part.

## API Methods
- `ISD.CAD.Data.AttributeSet`
- `ISD.CAD.Data.Part.GetAttributes`

## Python Example
```python
attributes = part.GetAttributes()
material = attributes.GetValue("Material")
article_no = attributes.GetValue("ArticleNumber")
```
