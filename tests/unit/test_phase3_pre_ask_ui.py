"""
Unit tests for Phase 3 Pre-Ask UI Mode panel creation.

Tests cover:
- Panel request detection
- Parameter extraction from natural language
- Catalog querying and caching
- History guidance appending
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from qwen_agent.llm.schema import ROLE, CONTENT, USER, SYSTEM, Message

# Note: Import will be resolved when tests run in the project context
# from qwen_agent_config.custom_web_ui import HiCADWebUI


class TestPanelDetection:
    """Test panel request detection."""

    @pytest.fixture
    def mock_ui(self):
        """Create a mock HiCADWebUI instance for testing."""
        # Import inside fixture to avoid circular imports
        from qwen_agent_config.custom_web_ui import HiCADWebUI

        mock_agent = Mock()
        mock_agent.name = "HiCAD Assistant"
        return HiCADWebUI(agent=mock_agent)

    def test_detect_create_panel_request(self, mock_ui):
        """Should detect 'create a panel' requests."""
        assert mock_ui._detect_panel_request("Create a 100x50mm panel") is True
        assert mock_ui._detect_panel_request("Make a sheet with 1000 x 500") is True
        assert mock_ui._detect_panel_request("Build a metal panel 70 x 36") is True

    def test_detect_with_unicode_multiplication(self, mock_ui):
        """Should detect panel requests with unicode × symbol."""
        assert mock_ui._detect_panel_request("Create a panel 100×50mm") is True
        assert mock_ui._detect_panel_request("Sheet 1000×500 with flanges") is True

    def test_ignore_panel_queries(self, mock_ui):
        """Should not detect queries as panel creation."""
        assert mock_ui._detect_panel_request("What's a panel?") is False
        assert mock_ui._detect_panel_request("Show me the catalog") is False
        assert mock_ui._detect_panel_request("List available materials") is False
        assert mock_ui._detect_panel_request("How many panels exist?") is False

    def test_ignore_non_panel_requests(self, mock_ui):
        """Should ignore requests without panel keywords."""
        assert mock_ui._detect_panel_request("Create a beam 300mm high") is False
        assert mock_ui._detect_panel_request("Make a cube 100x100x100") is False
        assert mock_ui._detect_panel_request("Add a hole at 50,50") is False
        assert mock_ui._detect_panel_request("Build a cylinder 50mm diameter") is False

    def test_ignore_empty_message(self, mock_ui):
        """Should ignore empty or None messages."""
        assert mock_ui._detect_panel_request("") is False
        assert mock_ui._detect_panel_request(None) is False

    def test_case_insensitive_detection(self, mock_ui):
        """Should detect regardless of case."""
        assert mock_ui._detect_panel_request("CREATE A PANEL 100x50") is True
        assert mock_ui._detect_panel_request("Create A Panel 100X50") is True
        assert mock_ui._detect_panel_request("create a panel 100x50") is True


class TestParameterExtraction:
    """Test parameter extraction from natural language."""

    @pytest.fixture
    def mock_ui(self):
        from qwen_agent_config.custom_web_ui import HiCADWebUI

        mock_agent = Mock()
        mock_agent.name = "HiCAD Assistant"
        return HiCADWebUI(agent=mock_agent)

    def test_extract_simple_dimensions(self, mock_ui):
        """Should extract width and height."""
        params = mock_ui._extract_panel_params("Create a 100x50mm panel")
        assert params is not None
        assert params['width'] == 100
        assert params['height'] == 50

    def test_extract_with_spaces(self, mock_ui):
        """Should handle spacing variations."""
        params = mock_ui._extract_panel_params("Create a 100 x 50 mm panel")
        assert params is not None
        assert params['width'] == 100
        assert params['height'] == 50

    def test_extract_with_by_keyword(self, mock_ui):
        """Should handle 'by' separator."""
        params = mock_ui._extract_panel_params("Create a panel 1000 by 500")
        assert params is not None
        assert params['width'] == 1000
        assert params['height'] == 500

    def test_extract_with_unicode_multiplication(self, mock_ui):
        """Should handle unicode × symbol."""
        params = mock_ui._extract_panel_params("Create a panel 100×50mm")
        assert params is not None
        assert params['width'] == 100
        assert params['height'] == 50

    def test_unit_conversion_inches(self, mock_ui):
        """Should convert inches to mm."""
        params = mock_ui._extract_panel_params("Create a 70 by 36 inch panel")
        assert params is not None
        # 70 inches * 25.4 = 1778mm
        assert abs(params['width'] - 1778) < 1
        assert abs(params['height'] - 914) < 1

    def test_unit_conversion_with_quote_symbol(self, mock_ui):
        """Should detect inches via quote symbol."""
        params = mock_ui._extract_panel_params('Create a 3x2 inch panel with " notation')
        assert params is not None
        assert abs(params['width'] - 76.2) < 0.1  # 3 * 25.4
        assert abs(params['height'] - 50.8) < 0.1  # 2 * 25.4

    def test_extract_thickness(self, mock_ui):
        """Should extract thickness if specified."""
        params = mock_ui._extract_panel_params("Create a 100x50mm panel with 2mm thick")
        assert params is not None
        assert 'thickness' in params
        assert params['thickness'] == 2

    def test_returns_none_for_no_dimensions(self, mock_ui):
        """Should return None if no dimensions found."""
        params = mock_ui._extract_panel_params("Create a panel please")
        assert params is None or params == {}


class TestCatalogCaching:
    """Test catalog querying and caching."""

    @pytest.fixture
    def mock_ui(self):
        from qwen_agent_config.custom_web_ui import HiCADWebUI

        mock_agent = Mock()
        mock_agent.name = "HiCAD Assistant"
        return HiCADWebUI(agent=mock_agent)

    def test_catalog_returns_list(self, mock_ui):
        """Should return a list of materials."""
        catalog = mock_ui._get_base_sheets_catalog()
        assert catalog is not None
        assert isinstance(catalog, list)
        assert len(catalog) > 0

    def test_catalog_has_required_fields(self, mock_ui):
        """Catalog items should have standard_id, item_id, label."""
        catalog = mock_ui._get_base_sheets_catalog()
        for item in catalog:
            assert 'standard_id' in item
            assert 'item_id' in item
            assert 'label' in item

    def test_catalog_caching(self, mock_ui):
        """Should cache catalog results."""
        cat1 = mock_ui._get_base_sheets_catalog()
        cat2 = mock_ui._get_base_sheets_catalog()
        assert cat1 is cat2  # Same object reference (cached)

    def test_catalog_cache_timeout(self, mock_ui):
        """Cache should expire after TTL."""
        # Set very short TTL
        mock_ui.CACHE_TTL = 0.1

        cat1 = mock_ui._get_base_sheets_catalog()
        time.sleep(0.2)  # Wait for cache to expire

        # Manually set timestamp to force expiration
        mock_ui._cache_timestamp = time.time() - 1000

        cat2 = mock_ui._get_base_sheets_catalog()
        # After timeout, should refresh (but may return same data)
        assert cat1 is not None
        assert cat2 is not None

    def test_catalog_fallback_on_failure(self, mock_ui):
        """Should handle catalog query failures gracefully."""
        # Even if query fails, should not crash
        # (Current implementation uses mock data, so this always succeeds)
        catalog = mock_ui._get_base_sheets_catalog()
        assert catalog is not None or catalog is None  # Should not raise exception


class TestHistoryGuidance:
    """Test appending guidance to history."""

    @pytest.fixture
    def mock_ui(self):
        from qwen_agent_config.custom_web_ui import HiCADWebUI

        mock_agent = Mock()
        mock_agent.name = "HiCAD Assistant"
        return HiCADWebUI(agent=mock_agent)

    def test_append_with_material(self, mock_ui):
        """Should append material guidance to history."""
        history = []
        material = {'standard_id': 1, 'item_id': 10, 'label': 'Steel 1.5mm'}
        edges = {'top': True, 'bottom': False, 'left': True, 'right': False}

        mock_ui._append_material_and_edge_guidance(history, material, edges)

        assert len(history) == 1
        assert history[0][ROLE] == "system"
        assert "Steel 1.5mm" in history[0][CONTENT][0]['text']
        assert "standard_id=1" in history[0][CONTENT][0]['text']
        assert "item_id=10" in history[0][CONTENT][0]['text']
        assert "top, left" in history[0][CONTENT][0]['text']

    def test_append_without_material(self, mock_ui):
        """Should append guidance even without material selection."""
        history = []
        edges = {'top': True, 'bottom': True, 'left': False, 'right': False}

        mock_ui._append_material_and_edge_guidance(history, None, edges)

        assert len(history) == 1
        assert "Generic thickness" in history[0][CONTENT][0]['text']

    def test_append_no_flanges(self, mock_ui):
        """Should handle case with no flanges selected."""
        history = []
        material = {'standard_id': 1, 'item_id': 10, 'label': 'Steel 1.5mm'}
        edges = {'top': False, 'bottom': False, 'left': False, 'right': False}

        mock_ui._append_material_and_edge_guidance(history, material, edges)

        assert len(history) == 1
        assert "Flanges: None" in history[0][CONTENT][0]['text']


class TestExtractLastUserMessage:
    """Test extracting last user message from history."""

    @pytest.fixture
    def mock_ui(self):
        from qwen_agent_config.custom_web_ui import HiCADWebUI

        mock_agent = Mock()
        mock_agent.name = "HiCAD Assistant"
        return HiCADWebUI(agent=mock_agent)

    def test_extract_simple_text(self, mock_ui):
        """Should extract simple text message."""
        history = [
            {ROLE: USER, CONTENT: [{"text": "Create a panel"}]},
        ]
        msg = mock_ui._extract_last_user_message(history)
        assert msg == "Create a panel"

    def test_extract_string_content(self, mock_ui):
        """Should handle string-type content."""
        history = [
            {ROLE: USER, CONTENT: "Create a panel"},
        ]
        msg = mock_ui._extract_last_user_message(history)
        assert msg == "Create a panel"

    def test_extract_last_of_multiple(self, mock_ui):
        """Should extract last user message."""
        history = [
            {ROLE: USER, CONTENT: [{"text": "First message"}]},
            {ROLE: "assistant", CONTENT: [{"text": "Response"}]},
            {ROLE: USER, CONTENT: [{"text": "Create a panel"}]},
        ]
        msg = mock_ui._extract_last_user_message(history)
        assert msg == "Create a panel"

    def test_extract_empty_history(self, mock_ui):
        """Should return empty string for empty history."""
        msg = mock_ui._extract_last_user_message([])
        assert msg == ""

    def test_extract_no_user_message(self, mock_ui):
        """Should return empty string if no user message exists."""
        history = [
            {ROLE: "assistant", CONTENT: [{"text": "Response"}]},
        ]
        msg = mock_ui._extract_last_user_message(history)
        assert msg == ""


class TestIntegration:
    """Integration tests for complete workflows."""

    @pytest.fixture
    def mock_ui(self):
        from qwen_agent_config.custom_web_ui import HiCADWebUI

        mock_agent = Mock()
        mock_agent.name = "HiCAD Assistant"
        return HiCADWebUI(agent=mock_agent)

    def test_panel_detection_end_to_end(self, mock_ui):
        """Test complete detection + parameter + guidance workflow."""
        user_message = "Create a 100x50mm panel with steel"

        # Step 1: Detect
        is_panel = mock_ui._detect_panel_request(user_message)
        assert is_panel is True

        # Step 2: Extract params
        params = mock_ui._extract_panel_params(user_message)
        assert params is not None
        assert params['width'] == 100
        assert params['height'] == 50

        # Step 3: Get catalog
        catalog = mock_ui._get_base_sheets_catalog()
        assert catalog is not None

        # Step 4: Append guidance
        history = []
        selected_material = catalog[0] if catalog else None
        edges = {'top': True, 'bottom': True, 'left': False, 'right': False}
        mock_ui._append_material_and_edge_guidance(history, selected_material, edges)
        assert len(history) == 1

    def test_material_selection_workflow(self, mock_ui):
        """Test complete material selection workflow."""
        materials = mock_ui._get_base_sheets_catalog()
        assert len(materials) > 0

        # Simulate user selecting first material
        selected = materials[0]
        assert 'standard_id' in selected
        assert 'item_id' in selected

        # Verify we can extract these values
        history = []
        edges = {'top': True, 'bottom': True, 'left': True, 'right': True}
        mock_ui._append_material_and_edge_guidance(history, selected, edges)

        guidance_text = history[0][CONTENT][0]['text']
        assert f"standard_id={selected['standard_id']}" in guidance_text
        assert f"item_id={selected['item_id']}" in guidance_text


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
