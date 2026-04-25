# Gemini Semantic Classifier

A Gemini-powered ArcGIS Pro tool for semantic classification of attribute values.

## Purpose
This tool uses Google Gemini AI to classify text descriptions in your attribute table into a predefined list of categories. It is particularly useful for cleaning up messy, inconsistent, or human-entered data.

## Features
- **Semantic Understanding:** Uses LLM to understand context, not just keyword matching.
- **Batch Processing:** Minimizes API calls by processing unique values.
- **Automated Schema:** Creates the output field if it doesn't already exist.

## Prerequisites
1. **Gemini API Key:** Obtain one from the [Google AI Studio](https://aistudio.google.com/).
2. **Python Library:** Install `google-generativeai` in your ArcGIS Pro Python environment:
   ```bash
   pip install google-generativeai
   ```

## Usage
1. Open the `.pyt` file in ArcGIS Pro.
2. Select your Input Table and the field you want to categorize.
3. Provide a comma-separated list of target categories (e.g., `Residential, Commercial, Industrial, Green Space`).
4. Specify the name for the Output Field.
5. Enter your Gemini API Key.
6. Run the tool.

## License
Permissive Open Source
