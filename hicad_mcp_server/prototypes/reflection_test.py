"""
Reflection test to see what classes are available in HiCAD assemblies
"""
import sys
import clr
from System.Reflection import Assembly

print("Adding HiCAD API path to sys.path...")
hicad_api_path = r"C:\HiCAD\exe\API"
sys.path.append(hicad_api_path)

# Load assemblies and inspect their types
assemblies_to_inspect = [
    "ISD.Scripting",
    "ISD.CAD.Contexts", 
    "ISD.CAD.Data",
    "ISD.CAD.Creators",
    "ISD.CAD.IO"
]

for assembly_name in assemblies_to_inspect:
    print(f"\n=== Inspecting {assembly_name} ===")
    try:
        clr.AddReference(assembly_name)
        print(f"Successfully loaded {assembly_name}")
        
        # Get the assembly
        assembly = Assembly.LoadWithPartialName(assembly_name)
        if assembly is None:
            # Alternative way to get loaded assembly
            import System
            assemblies = System.AppDomain.CurrentDomain.GetAssemblies()
            assembly = None
            for asm in assemblies:
                if asm.FullName.startswith(assembly_name):
                    assembly = asm
                    break
        
        if assembly:
            # Get all types in the assembly
            types = assembly.GetTypes()
            print(f"Found {len(types)} types in {assembly_name}")
            
            # Print some of the available types
            public_types = [t for t in types if not t.IsNested]
            print(f"Public types in {assembly_name}:")
            for i, t in enumerate(public_types[:10]):  # Show first 10
                print(f"  {t.Name}")
            if len(public_types) > 10:
                print(f"  ... and {len(public_types) - 10} more")
        else:
            print(f"Could not get assembly reference for {assembly_name}")
            
    except Exception as e:
        print(f"Failed to inspect {assembly_name}: {e}")
        import traceback
        traceback.print_exc()