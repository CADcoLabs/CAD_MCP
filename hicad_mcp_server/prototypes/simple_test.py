"""
Simple test to check HiCAD API accessibility
"""
import sys
import clr

print("Adding HiCAD API path to sys.path...")
hicad_api_path = r"C:\HiCAD\exe\API"
sys.path.append(hicad_api_path)

print("Loading ISD.Scripting assembly...")
try:
    clr.AddReference("ISD.Scripting")
    print("Successfully loaded ISD.Scripting")
except Exception as e:
    print(f"Failed to load ISD.Scripting: {e}")

print("Attempting to import ScriptBase...")
try:
    from ISD.Scripting import ScriptBase
    print(f"Successfully imported ScriptBase: {ScriptBase}")
    
    # Try to get attributes
    attrs = dir(ScriptBase)
    print(f"ScriptBase has {len(attrs)} attributes")
    
    # Show some public attributes
    public_attrs = [attr for attr in attrs if not attr.startswith('_')]
    print(f"Found {len(public_attrs)} public attributes")
    print("Sample public attributes:", public_attrs[:10])
    
except Exception as e:
    print(f"Failed to import ScriptBase: {e}")
    import traceback
    traceback.print_exc()

print("\nTesting other assemblies...")
assemblies_to_try = [
    "ISD.CAD.Contexts",
    "ISD.CAD.Data", 
    "ISD.CAD.Creators",
    "ISD.CAD.IO"
]

for assembly in assemblies_to_try:
    print(f"\nTrying to load {assembly}...")
    try:
        clr.AddReference(assembly)
        print(f"  Successfully loaded {assembly}")
        
        # Try to import the module
        try:
            module = __import__(assembly.replace('.', '_'), fromlist=[assembly.split('.')[-1]])
            print(f"  Successfully imported module: {module}")
        except ImportError as e:
            print(f"  Could not import module: {e}")
            
    except Exception as e:
        print(f"  Failed to load {assembly}: {e}")