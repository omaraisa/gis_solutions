# Gemini Field Rename & Aliaser

An AI-powered ArcGIS Pro tool that automatically cleans up field names and provides readable aliases based on data content.

## Features
- **Context-Aware:** Samples 5 rows per field to help the AI understand the purpose of the column.
- **Multilingual Aliases:** Supports generating aliases in English or Arabic.
- **Standardized Naming:** Enforces naming conventions like `snake_case`, `PascalCase`, or `camelCase`.
- **Lightweight:** No external Python libraries needed; uses the Gemini REST API directly.

## Prerequisites
- **Gemini API Key:** Get one from [Google AI Studio](https://aistudio.google.com/).
- **Data Source:** Works best with File Geodatabases or Enterprise Geodatabases where `AlterField` is supported.

## Usage
1. Open the `.pyt` file in ArcGIS Pro.
2. Select the target Feature Class or Table.
3. Choose the desired Alias Language and Naming Convention.
4. Provide your Gemini API Key.
5. Run the tool.

## Technical Details
- **Throttling:** Includes a 4-second delay between field processing to respect the 15 Requests Per Minute (RPM) limit of the Gemini free tier.
- **REST API:** Communicates via standard `urllib.request`.
