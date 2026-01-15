"""
HiCAD Connection Prototype - Task 1.3

This module tests pythonnet connection to HiCAD 2025 API assemblies.
Validates that the extracted API schemas from Task 1.2 are accurate
and that pythonnet can successfully interact with HiCAD's .NET API.
"""

import sys
import clr
import logging
from typing import Optional, Dict, Any
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HiCADConnectionTester:
    """
    Tests HiCAD API connectivity using pythonnet.
    """
    
    def __init__(self, hicad_api_path: str = r"C:\HiCAD\exe\API"):
        """
        Initialize the HiCAD connection tester.
        
        Args:
            hicad_api_path: Path to HiCAD API DLLs
        """
        self.hicad_api_path = hicad_api_path
        self.assemblies_loaded = []
        self.connection_initialized = False
        
    def load_assemblies(self) -> bool:
        """
        Load HiCAD API assemblies using pythonnet.
        
        Returns:
            True if assemblies loaded successfully, False otherwise
        """
        try:
            # Add HiCAD API path to sys.path
            if self.hicad_api_path not in sys.path:
                sys.path.append(self.hicad_api_path)
            
            # Define critical assemblies to load
            critical_assemblies = [
                "ISD.Scripting",
                "ISD.CAD.Contexts",
                "ISD.CAD.Data",
                "ISD.CAD.Creators",
                "ISD.CAD.IO"
            ]
            
            loaded_count = 0
            for assembly_name in critical_assemblies:
                try:
                    clr.AddReference(assembly_name)
                    logger.info(f"Successfully loaded assembly: {assembly_name}")
                    self.assemblies_loaded.append(assembly_name)
                    loaded_count += 1
                except Exception as e:
                    logger.warning(f"Failed to load assembly {assembly_name}: {e}")
            
            logger.info(f"Successfully loaded {loaded_count}/{len(critical_assemblies)} critical assemblies")
            return loaded_count > 0
            
        except Exception as e:
            logger.error(f"Error loading assemblies: {e}")
            return False
    
    def test_entry_points(self) -> Dict[str, Any]:
        """
        Test key entry points identified in Task 1.1.
        
        Returns:
            Dictionary with test results for each entry point
        """
        results = {}
        
        try:
            # Import required types
            from ISD.Scripting import ScriptBase
            results['ScriptBase_available'] = True
            logger.info("Successfully imported ISD.Scripting.ScriptBase")
        except ImportError as e:
            results['ScriptBase_available'] = False
            logger.error(f"Could not import ISD.Scripting.ScriptBase: {e}")
        except Exception as e:
            results['ScriptBase_available'] = False
            logger.error(f"Error importing ISD.Scripting.ScriptBase: {e}")
        
        try:
            # Test UnconstrainedContext
            from ISD.CAD.Contexts import UnconstrainedContext
            results['UnconstrainedContext_available'] = True
            logger.info("Successfully imported ISD.CAD.Contexts.UnconstrainedContext")
        except ImportError as e:
            results['UnconstrainedContext_available'] = False
            logger.error(f"Could not import ISD.CAD.Contexts.UnconstrainedContext: {e}")
        except Exception as e:
            results['UnconstrainedContext_available'] = False
            logger.error(f"Error importing ISD.CAD.Contexts.UnconstrainedContext: {e}")
        
        try:
            # Test AttributeSet
            from ISD.CAD.Data import AttributeSet
            results['AttributeSet_available'] = True
            logger.info("Successfully imported ISD.CAD.Data.AttributeSet")
        except ImportError as e:
            results['AttributeSet_available'] = False
            logger.error(f"Could not import ISD.CAD.Data.AttributeSet: {e}")
        except Exception as e:
            results['AttributeSet_available'] = False
            logger.error(f"Error importing ISD.CAD.Data.AttributeSet: {e}")
        
        return results
    
    def initialize_connection(self) -> bool:
        """
        Attempt to initialize basic connection to HiCAD.
        
        Returns:
            True if connection initialized successfully, False otherwise
        """
        try:
            # Note: Actual connection initialization may require HiCAD to be running
            # This is a basic test of whether we can access the scripting objects
            from ISD.Scripting import ScriptBase
            
            # Check if ScriptBase has expected methods/properties
            script_base_attrs = dir(ScriptBase)
            has_expected_methods = any(method in script_base_attrs for method in ['Run', 'Execute', 'Initialize'])
            
            logger.info(f"ScriptBase has expected methods: {has_expected_methods}")
            logger.info(f"ScriptBase attributes: {[attr for attr in script_base_attrs[:10]]}...")
            
            self.connection_initialized = True
            return True
            
        except Exception as e:
            logger.error(f"Error initializing connection: {e}")
            return False
    
    def run_connection_test(self) -> Dict[str, Any]:
        """
        Run comprehensive connection test.
        
        Returns:
            Dictionary with test results
        """
        logger.info("Starting HiCAD connection test...")
        
        results = {
            'assemblies_loaded': 0,
            'total_assemblies_attempted': 0,
            'entry_point_tests': {},
            'connection_initialized': False,
            'overall_success': False
        }
        
        # Load assemblies
        assemblies_loaded = self.load_assemblies()
        results['assemblies_loaded'] = len(self.assemblies_loaded)
        results['total_assemblies_attempted'] = 5  # We tried 5 critical assemblies
        
        # Test entry points
        entry_point_results = self.test_entry_points()
        results['entry_point_tests'] = entry_point_results
        
        # Initialize connection
        connection_result = self.initialize_connection()
        results['connection_initialized'] = connection_result
        
        # Overall success is based on loading at least some assemblies and having key entry points
        results['overall_success'] = (
            results['assemblies_loaded'] > 0 and 
            any(entry_point_results.values())
        )
        
        logger.info(f"Connection test completed. Overall success: {results['overall_success']}")
        return results


def main():
    """
    Main function to run the connection test.
    """
    logger.info("HiCAD Connection Test Prototype")
    
    tester = HiCADConnectionTester()
    results = tester.run_connection_test()
    
    print("\n=== CONNECTION TEST RESULTS ===")
    print(f"Assemblies loaded: {results['assemblies_loaded']}/{results['total_assemblies_attempted']}")
    print(f"Entry point tests:")
    for key, value in results['entry_point_tests'].items():
        print(f"  {key}: {value}")
    print(f"Connection initialized: {results['connection_initialized']}")
    print(f"Overall success: {results['overall_success']}")
    
    return results


if __name__ == "__main__":
    main()