import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# 1. Create ALL mocks first
mock_arcpy = MagicMock()
mock_arcpy.management = MagicMock()
mock_arcpy.da = MagicMock()

class MockParameter:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)
        self.valueAsText = None
mock_arcpy.Parameter = MockParameter

mock_genai = MagicMock()

# 2. Inject into sys.modules BEFORE any other imports
sys.modules['arcpy'] = mock_arcpy
sys.modules['arcpy.da'] = mock_arcpy.da
sys.modules['arcpy.management'] = mock_arcpy.management
sys.modules['google'] = MagicMock()
sys.modules['google.generativeai'] = mock_genai

# 3. Import from the temp .py file
# Standard practice for testing .pyt is to copy it to .py temporarily
pyt_path = "GeminiSemanticClassifier.pyt"
py_path = "GeminiSemanticClassifier_temp.py"
import shutil
shutil.copy2(pyt_path, py_path)

import GeminiSemanticClassifier_temp as GeminiSemanticClassifier

class TestGeminiSemanticClassifier(unittest.TestCase):
    def setUp(self):
        self.tool = GeminiSemanticClassifier.GeminiSemanticClassifier()
        self.params = [MockParameter(name=n) for n in ["input_table", "input_field", "categories", "output_field", "api_key"]]
        self.params[0].valueAsText = "test_table"
        self.params[1].valueAsText = "description"
        self.params[2].valueAsText = "Cat1, Cat2, Cat3"
        self.params[3].valueAsText = "category"
        self.params[4].valueAsText = "fake_key"

    def test_parameter_info(self):
        params = self.tool.getParameterInfo()
        self.assertEqual(len(params), 5)
        self.assertTrue(hasattr(params[1], 'parameterDependencies'))
        self.assertEqual(params[1].parameterDependencies, ["input_table"])

    def test_execute_logic(self):
        # Local refs to mocks for convenience
        import arcpy
        import google.generativeai as genai

        # Setup arcpy mocks
        arcpy.ListFields.return_value = []

        # Mock SearchCursor
        mock_cursor = MagicMock()
        mock_cursor.__enter__.return_value = [("Value 1",), ("Value 2",)]
        arcpy.da.SearchCursor.return_value = mock_cursor

        # Mock UpdateCursor
        mock_row1 = ["Value 1", None]
        mock_row2 = ["Value 2", None]

        class MockUpdateCursor:
            def __init__(self, rows):
                self.rows = rows
                self.index = 0
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def __iter__(self): return self
            def __next__(self):
                if self.index < len(self.rows):
                    res = self.rows[self.index]
                    self.index += 1
                    return res
                raise StopIteration
            def updateRow(self, row): pass

        arcpy.da.UpdateCursor.side_effect = lambda *args: MockUpdateCursor([mock_row1, mock_row2])

        # Setup genai mocks
        mock_model = MagicMock()
        genai.GenerativeModel.return_value = mock_model

        mock_response1 = MagicMock()
        mock_response1.text = "Cat1"
        mock_response2 = MagicMock()
        mock_response2.text = "Cat2"
        mock_model.generate_content.side_effect = [mock_response1, mock_response2]

        # Execute
        self.tool.execute(self.params, None)

        # Verify
        self.assertTrue(genai.configure.called)
        genai.configure.assert_called_with(api_key="fake_key")
        self.assertEqual(mock_model.generate_content.call_count, 2)
        # Unique values are sorted, so Value 1 comes first.
        self.assertEqual(mock_row1[1], "Cat1")
        self.assertEqual(mock_row2[1], "Cat2")

if __name__ == '__main__':
    try:
        unittest.main()
    finally:
        if os.path.exists(py_path):
            os.remove(py_path)
