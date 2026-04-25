import unittest
from unittest.mock import MagicMock, patch
import sys
import os
import json
import shutil

# 1. Create mocks
mock_arcpy = MagicMock()
mock_arcpy.management = MagicMock()
mock_arcpy.da = MagicMock()

class MockParameter:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)
        self.valueAsText = None
mock_arcpy.Parameter = MockParameter

# 2. Inject mocks
sys.modules['arcpy'] = mock_arcpy
sys.modules['arcpy.da'] = mock_arcpy.da
sys.modules['arcpy.management'] = mock_arcpy.management

# 3. Load tool
pyt_path = "GeminiFieldRenameAliaser.pyt"
py_temp_path = "GeminiFieldRenameAliaser_temp.py"
shutil.copy2(pyt_path, py_temp_path)

import GeminiFieldRenameAliaser_temp as GeminiFieldRenameAliaser

class TestGeminiFieldRenameAliaser(unittest.TestCase):
    def setUp(self):
        self.tool = GeminiFieldRenameAliaser.GeminiFieldRenameAliaser()
        self.params = [MockParameter(name=n) for n in ["target_fc", "alias_lang", "naming_convention", "api_key"]]
        self.params[0].valueAsText = "test_layer"
        self.params[1].valueAsText = "English"
        self.params[2].valueAsText = "snake_case"
        self.params[3].valueAsText = "fake_key"

    @patch('urllib.request.urlopen')
    def test_execute_logic(self, mock_urlopen):
        # Setup field mocks
        mock_field = MagicMock()
        mock_field.name = "POP_2020"
        mock_field.aliasName = "POP_2020"
        mock_field.required = False
        mock_field.type = "Integer"

        mock_arcpy.ListFields.return_value = [mock_field]

        # Mock SearchCursor
        mock_cursor = MagicMock()
        mock_cursor.__enter__.return_value = [("1000",), ("2000",)]
        mock_arcpy.da.SearchCursor.return_value = mock_cursor

        # Mock API Response
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "candidates": [{
                "content": {
                    "parts": [{"text": '{"new_name": "population_2020", "new_alias": "Population 2020"}'}]
                }
            }]
        }).encode('utf-8')
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        # Execute
        # We need to monkey-patch time.sleep to avoid waiting during tests
        with patch('time.sleep', return_value=None):
            self.tool.execute(self.params, None)

        # Verify AlterField was called
        mock_arcpy.management.AlterField.assert_called_with(
            "test_layer", "POP_2020", "population_2020", "Population 2020"
        )

if __name__ == '__main__':
    try:
        unittest.main()
    finally:
        if os.path.exists(py_temp_path):
            os.remove(py_temp_path)
