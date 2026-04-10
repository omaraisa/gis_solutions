import arcpy
import os
import time

class Toolbox(object):
    def __init__(self):
        """Define the toolbox (the name of the toolbox is the name of the
        .pyt file)."""
        self.label = "Gemini GIS Tools"
        self.alias = "GeminiGISTools"

        # List of tool classes associated with this toolbox
        self.tools = [GeminiSemanticClassifier]

class GeminiSemanticClassifier(object):
    def __init__(self):
        """Define the tool (tool name is the name of the class)."""
        self.label = "Gemini Semantic Classifier | مصنف البيانات الدلالي"
        self.description = "Classifies text attributes into predefined categories using Google Gemini AI."
        self.can_run_background = False

    def getParameterInfo(self):
        """Define parameter definitions"""
        params = []

        input_table = arcpy.Parameter(
            displayName="Input Table or Feature Class",
            name="input_table",
            datatype="GPTableView",
            parameterType="Required",
            direction="Input")
        params.append(input_table)

        input_field = arcpy.Parameter(
            displayName="Field to Categorize",
            name="input_field",
            datatype="Field",
            parameterType="Required",
            direction="Input")
        # Fixed: Using parameterDependencies instead of parameterContext
        input_field.parameterDependencies = [input_table.name]
        params.append(input_field)

        categories = arcpy.Parameter(
            displayName="Target Categories (Comma Separated)",
            name="categories",
            datatype="GPString",
            parameterType="Required",
            direction="Input")
        params.append(categories)

        output_field = arcpy.Parameter(
            displayName="Output Category Field",
            name="output_field",
            datatype="GPString",
            parameterType="Required",
            direction="Input")
        params.append(output_field)

        api_key = arcpy.Parameter(
            displayName="Gemini API Key",
            name="api_key",
            datatype="GPStringHidden",
            parameterType="Required",
            direction="Input")
        params.append(api_key)

        return params

    def isLicensed(self):
        """Set whether the tool is licensed to execute."""
        return True

    def updateParameters(self, parameters):
        """Modify the values and properties of parameters before internal
        validation is performed.  This method is called whenever a parameter
        has been changed."""
        return

    def updateMessages(self, parameters):
        """Modify the messages created by internal validation for each tool
        parameter.  This method is called after internal validation."""
        return

    def execute(self, parameters, messages):
        """The source code of the tool."""
        input_table = parameters[0].valueAsText
        input_field = parameters[1].valueAsText
        categories_str = parameters[2].valueAsText
        output_field = parameters[3].valueAsText
        api_key = parameters[4].valueAsText

        categories_list = [c.strip() for c in categories_str.split(",") if c.strip()]

        if not categories_list:
            arcpy.AddError("Please provide at least one target category.")
            return

        try:
            import google.generativeai as genai
        except ImportError:
            arcpy.AddError("The 'google-generativeai' library is required. Please install it in your ArcGIS Pro Python environment using: pip install google-generativeai")
            return

        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')

            # Improved field check: Check if output field exists, if not create it
            fields = arcpy.ListFields(input_table, output_field)
            if not fields:
                arcpy.management.AddField(input_table, output_field, "TEXT", field_length=255)
                arcpy.AddMessage(f"Created new field: {output_field}")
            else:
                if fields[0].type != "String":
                    arcpy.AddError(f"Field '{output_field}' already exists but is not a TEXT field.")
                    return

            # Collect unique values to minimize API calls
            unique_values = sorted(list(set()))
            with arcpy.da.SearchCursor(input_table, [input_field]) as cursor:
                for row in cursor:
                    if row[0] is not None:
                        unique_values.append(str(row[0]))

            # Deduplicate while preserving order if needed, but sorted is better for testability
            unique_values = sorted(list(set(unique_values)))

            if not unique_values:
                arcpy.AddWarning("No values found to classify.")
                return

            arcpy.AddMessage(f"Found {len(unique_values)} unique values. Categorizing...")

            classification_map = {}

            # Simple throttling logic to respect free tier limits (e.g. 15 RPM)
            request_count = 0
            start_time = time.time()

            for val in unique_values:
                # Basic throttling: avoid more than 15 requests per minute
                if request_count >= 14:
                    elapsed = time.time() - start_time
                    if elapsed < 60:
                        sleep_time = 60 - elapsed + 1
                        arcpy.AddMessage(f"Throttling: Sleeping for {sleep_time:.1f} seconds to respect API limits...")
                        time.sleep(sleep_time)
                    request_count = 0
                    start_time = time.time()

                prompt = (
                    f"You are a GIS data assistant. Categorize the following text into EXACTLY ONE of these categories: {', '.join(categories_list)}. "
                    f"Text: '{val}'. "
                    "If it doesn't fit any, choose the closest one or 'Other'. Respond only with the category name."
                )

                try:
                    response = model.generate_content(prompt)
                    result = response.text.strip()
                    request_count += 1

                    # Exact match check
                    matched = False
                    for cat in categories_list:
                        if result.lower() == cat.lower():
                            classification_map[val] = cat
                            matched = True
                            break

                    if not matched:
                        # Fallback: check if any category is contained in the response
                        for cat in categories_list:
                            if cat.lower() in result.lower():
                                classification_map[val] = cat
                                matched = True
                                break

                    if not matched:
                        classification_map[val] = "Other"

                except Exception as e:
                    arcpy.AddWarning(f"Error classifying '{val}': {str(e)}")
                    classification_map[val] = None

            # Apply classifications to the table
            with arcpy.da.UpdateCursor(input_table, [input_field, output_field]) as cursor:
                for row in cursor:
                    val = str(row[0]) if row[0] is not None else None
                    if val in classification_map:
                        row[1] = classification_map[val]
                        cursor.updateRow(row)

            arcpy.AddMessage("Successfully categorized all records.")

        except Exception as e:
            arcpy.AddError(f"An unexpected error occurred: {str(e)}")
            return

        return
