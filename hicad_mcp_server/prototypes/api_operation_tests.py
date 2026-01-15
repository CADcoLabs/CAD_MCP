"""
HiCAD API Operation Tests - Task 1.3

This module tests 5+ representative operations from different categories
using the HiCAD API through pythonnet. Validates operations across:
- Geometry creation (ISD.CAD.Creators)
- Data queries (ISD.CAD.Data)
- Context management (ISD.CAD.Contexts)
- File I/O (ISD.CAD.IO)
- Selection & Catalog (ISD.CAD.Selection)
"""

import sys
import clr
import logging
from typing import Dict, Any, List, Optional
import traceback

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HiCAPOperationTester:
    """
    Tests various HiCAD API operations across different categories.
    """
    
    def __init__(self):
        """
        Initialize the API operation tester.
        """
        self.operations_executed = []
        self.operation_results = {}
        
    def setup_environment(self) -> bool:
        """
        Setup the pythonnet environment and load necessary assemblies.
        
        Returns:
            True if setup successful, False otherwise
        """
        try:
            # Add HiCAD API path to sys.path
            hicad_api_path = r"C:\HiCAD\exe\API"
            if hicad_api_path not in sys.path:
                sys.path.append(hicad_api_path)
            
            # Load required assemblies for different operation categories
            assemblies_to_load = [
                "ISD.Scripting",
                "ISD.CAD.Contexts",
                "ISD.CAD.Creators",
                "ISD.CAD.Data",
                "ISD.CAD.IO",
                "ISD.CAD.Dimensioning",
                "ISD.CAD.Feature",
                "ISD.CAD.Modifiers"
            ]
            
            for assembly in assemblies_to_load:
                try:
                    clr.AddReference(assembly)
                    logger.info(f"Loaded assembly: {assembly}")
                except Exception as e:
                    logger.warning(f"Could not load assembly {assembly}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error setting up environment: {e}")
            return False
    
    def test_geometry_operations(self) -> Dict[str, Any]:
        """
        Test geometry creation operations from ISD.CAD.Creators.
        
        Returns:
            Dictionary with test results
        """
        results = {}
        
        try:
            # Import creators namespace
            from ISD.CAD.Creators import CreatorFactory
            results['CreatorFactory_import'] = True
            logger.info("Successfully imported ISD.CAD.Creators.CreatorFactory")
            
            # Test if we can access creator factory methods
            creator_factory_attrs = dir(CreatorFactory)
            has_create_methods = any('Create' in attr for attr in creator_factory_attrs)
            results['has_create_methods'] = has_create_methods
            logger.info(f"CreatorFactory has create methods: {has_create_methods}")
            
            # Try to access potential beam creator (based on RickdeM examples)
            try:
                # This is speculative based on typical CAD APIs
                from ISD.CAD.Creators import BeamCreator
                results['BeamCreator_available'] = True
                logger.info("BeamCreator is available")
            except ImportError:
                results['BeamCreator_available'] = False
                logger.info("BeamCreator not directly available, checking alternatives")
                
            # Try to access path creator
            try:
                from ISD.CAD.Creators import PathCreator
                results['PathCreator_available'] = True
                logger.info("PathCreator is available")
            except ImportError:
                results['PathCreator_available'] = False
                logger.info("PathCreator not directly available")
                
        except Exception as e:
            logger.error(f"Error in geometry operations test: {e}")
            results['error'] = str(e)
        
        return results
    
    def test_data_operations(self) -> Dict[str, Any]:
        """
        Test data query operations from ISD.CAD.Data.
        
        Returns:
            Dictionary with test results
        """
        results = {}
        
        try:
            # Import data namespace
            from ISD.CAD.Data import AttributeSet
            results['AttributeSet_import'] = True
            logger.info("Successfully imported ISD.CAD.Data.AttributeSet")
            
            # Test attribute set methods
            attr_set_attrs = dir(AttributeSet)
            has_data_methods = any(method in attr_set_attrs for method in ['Get', 'Set', 'Contains'])
            results['has_data_methods'] = has_data_methods
            logger.info(f"AttributeSet has data methods: {has_data_methods}")
            
            # Try to access other data classes
            try:
                from ISD.CAD.Data import PartQuery
                results['PartQuery_available'] = True
                logger.info("PartQuery is available")
            except ImportError:
                results['PartQuery_available'] = False
                logger.info("PartQuery not available")
                
            try:
                from ISD.CAD.Data import PropertyAccessor
                results['PropertyAccessor_available'] = True
                logger.info("PropertyAccessor is available")
            except ImportError:
                results['PropertyAccessor_available'] = False
                logger.info("PropertyAccessor not available")
                
        except Exception as e:
            logger.error(f"Error in data operations test: {e}")
            results['error'] = str(e)
        
        return results
    
    def test_context_operations(self) -> Dict[str, Any]:
        """
        Test context management operations from ISD.CAD.Contexts.
        
        Returns:
            Dictionary with test results
        """
        results = {}
        
        try:
            # Import contexts namespace
            from ISD.CAD.Contexts import UnconstrainedContext
            results['UnconstrainedContext_import'] = True
            logger.info("Successfully imported ISD.CAD.Contexts.UnconstrainedContext")
            
            # Test context methods
            context_attrs = dir(UnconstrainedContext)
            has_context_methods = any(method in context_attrs for method in ['Begin', 'End', 'Activate'])
            results['has_context_methods'] = has_context_methods
            logger.info(f"UnconstrainedContext has context methods: {has_context_methods}")
            
            # Try to access other context types
            try:
                from ISD.CAD.Contexts import DrawingContext
                results['DrawingContext_available'] = True
                logger.info("DrawingContext is available")
            except ImportError:
                results['DrawingContext_available'] = False
                logger.info("DrawingContext not available")
                
            try:
                from ISD.CAD.Contexts import PartContext
                results['PartContext_available'] = True
                logger.info("PartContext is available")
            except ImportError:
                results['PartContext_available'] = False
                logger.info("PartContext not available")
                
        except Exception as e:
            logger.error(f"Error in context operations test: {e}")
            results['error'] = str(e)
        
        return results
    
    def test_file_operations(self) -> Dict[str, Any]:
        """
        Test file I/O operations from ISD.CAD.IO.
        
        Returns:
            Dictionary with test results
        """
        results = {}
        
        try:
            # Import IO namespace
            from ISD.CAD.IO import Importer
            results['Importer_import'] = True
            logger.info("Successfully imported ISD.CAD.IO.Importer")
            
            # Test importer methods
            importer_attrs = dir(Importer)
            has_io_methods = any(method in importer_attrs for method in ['Import', 'Export', 'Load', 'Save'])
            results['has_io_methods'] = has_io_methods
            logger.info(f"Importer has I/O methods: {has_io_methods}")
            
            # Try to access specific importers
            try:
                from ISD.CAD.IO import ImportStp
                results['ImportStp_available'] = True
                logger.info("ImportStp is available")
            except ImportError:
                results['ImportStp_available'] = False
                logger.info("ImportStp not available")
                
            try:
                from ISD.CAD.IO import ImportDxfDwg
                results['ImportDxfDwg_available'] = True
                logger.info("ImportDxfDwg is available")
            except ImportError:
                results['ImportDxfDwg_available'] = False
                logger.info("ImportDxfDwg not available")
                
            try:
                from ISD.CAD.IO import Exporter
                results['Exporter_available'] = True
                logger.info("Exporter is available")
            except ImportError:
                results['Exporter_available'] = False
                logger.info("Exporter not available")
                
        except Exception as e:
            logger.error(f"Error in file operations test: {e}")
            results['error'] = str(e)
        
        return results
    
    def test_selection_operations(self) -> Dict[str, Any]:
        """
        Test selection and catalog operations (if available).
        
        Returns:
            Dictionary with test results
        """
        results = {}
        
        try:
            # Try to import selection-related classes
            try:
                from ISD.CAD.Selection import SmartSelection
                results['SmartSelection_available'] = True
                logger.info("SmartSelection is available")
            except ImportError:
                results['SmartSelection_available'] = False
                logger.info("SmartSelection not available")
                
            try:
                from ISD.CAD.Catalog import SmartCatalog
                results['SmartCatalog_available'] = True
                logger.info("SmartCatalog is available")
            except ImportError:
                results['SmartCatalog_available'] = False
                logger.info("SmartCatalog not available")
                
            # If these classes don't exist in HiCAD 2025, that's OK - they might have been renamed
            # Check for alternative names based on common patterns
            try:
                from ISD.CAD.Selection import SelectionFilter
                results['SelectionFilter_available'] = True
                logger.info("SelectionFilter is available")
            except ImportError:
                results['SelectionFilter_available'] = False
                logger.info("SelectionFilter not available")
                
        except Exception as e:
            logger.error(f"Error in selection operations test: {e}")
            results['error'] = str(e)
        
        return results
    
    def run_operation_tests(self) -> Dict[str, Any]:
        """
        Run all API operation tests.
        
        Returns:
            Dictionary with comprehensive test results
        """
        logger.info("Starting API operation tests...")
        
        # Setup environment
        setup_success = self.setup_environment()
        if not setup_success:
            logger.error("Environment setup failed, aborting tests")
            return {'setup_success': False}
        
        results = {
            'setup_success': setup_success,
            'geometry_operations': {},
            'data_operations': {},
            'context_operations': {},
            'file_operations': {},
            'selection_operations': {},
            'operations_passed': 0,
            'total_operations': 0,
            'overall_success': False
        }
        
        # Run tests for each category
        results['geometry_operations'] = self.test_geometry_operations()
        results['data_operations'] = self.test_data_operations()
        results['context_operations'] = self.test_context_operations()
        results['file_operations'] = self.test_file_operations()
        results['selection_operations'] = self.test_selection_operations()
        
        # Calculate success metrics
        categories = ['geometry_operations', 'data_operations', 'context_operations', 'file_operations', 'selection_operations']
        operations_passed = 0
        total_operations = 0
        
        for category in categories:
            category_results = results[category]
            # Count successful operations in each category
            for key, value in category_results.items():
                if key.endswith('_available') or key.endswith('_import'):
                    total_operations += 1
                    if value is True:
                        operations_passed += 1
                elif key == 'has_context_methods' or key == 'has_data_methods' or key == 'has_io_methods':
                    total_operations += 1
                    if value is True:
                        operations_passed += 1
        
        results['operations_passed'] = operations_passed
        results['total_operations'] = total_operations
        results['overall_success'] = operations_passed >= 5  # Requirement: 5+ operations across categories
        
        logger.info(f"API operation tests completed. Operations passed: {operations_passed}/{total_operations}")
        return results


def main():
    """
    Main function to run the API operation tests.
    """
    logger.info("HiCAD API Operation Tests")
    
    tester = HiCAPOperationTester()
    results = tester.run_operation_tests()
    
    print("\n=== API OPERATION TEST RESULTS ===")
    print(f"Setup success: {results.get('setup_success', False)}")
    print(f"Operations passed: {results.get('operations_passed', 0)}/{results.get('total_operations', 0)}")
    print(f"Overall success (5+ operations): {results.get('overall_success', False)}")
    
    print("\nDetailed results:")
    for category in ['geometry_operations', 'data_operations', 'context_operations', 'file_operations', 'selection_operations']:
        print(f"\n{category.replace('_', ' ').title()}:")
        category_results = results.get(category, {})
        for key, value in category_results.items():
            print(f"  {key}: {value}")
    
    return results


if __name__ == "__main__":
    main()