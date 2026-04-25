import arcpy
import json
import urllib.request
import time

class Toolbox(object):
    def __init__(self):
        """Define the toolbox (the name of the toolbox is the name of the
        .pyt file)."""
        self.label = "Gemini GIS Tools"
        self.alias = "GeminiGISTools"

        # List of tool classes associated with this toolbox
        self.tools = [GeminiFieldRenameAliaser]

class GeminiFieldRenameAliaser(object):
    def __init__(self):
        """Define the tool (tool name is the name of the class)."""
        self.label = "Gemini Field Rename & Aliaser | مغير أسماء الحقول"
        self.description = "Renames fields and updates aliases using AI by analyzing content samples."
        self.can_run_background = False

    def getParameterInfo(self):
        """Define parameter definitions"""
        params = []

        target_fc = arcpy.Parameter(
            displayName="Target Feature Class or Table",
            name="target_fc",
            datatype=["GPFeatureLayer", "GPTableView"],
            parameterType="Required",
            direction="Input")
        params.append(target_fc)

        alias_lang = arcpy.Parameter(
            displayName="Alias Language",
            name="alias_lang",
            datatype="GPString",
            parameterType="Required",
            direction="Input")
        alias_lang.filter.type = "ValueList"
        alias_lang.filter.list = ["English", "Arabic"]
        alias_lang.value = "English"
        params.append(alias_lang)

        naming_convention = arcpy.Parameter(
            displayName="Naming Convention",
            name="naming_convention",
            datatype="GPString",
            parameterType="Required",
            direction="Input")
        naming_convention.filter.type = "ValueList"
        naming_convention.filter.list = ["snake_case", "PascalCase", "camelCase"]
        naming_convention.value = "snake_case"
        params.append(naming_convention)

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
        target_fc = parameters[0].valueAsText
        alias_lang = parameters[1].valueAsText
        convention = parameters[2].valueAsText
        api_key = parameters[3].valueAsText

        # Filter out required and system fields
        fields = [f for f in arcpy.ListFields(target_fc)
                  if not f.required and f.type not in ["OID", "Geometry", "GlobalID", "Guid"]]

        if not fields:
            arcpy.AddWarning("No editable fields found to process.")
            return

        arcpy.AddMessage(f"Found {len(fields)} fields. Starting AI analysis...")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"

        for field in fields:
            # Sample 5 values from the field
            samples = []
            try:
                with arcpy.da.SearchCursor(target_fc, [field.name]) as cursor:
                    count = 0
                    for row in cursor:
                        if row[0] is not None and str(row[0]).strip():
                            samples.append(str(row[0]))
                            count += 1
                        if count >= 5:
                            break
            except Exception as e:
                arcpy.AddWarning(f"Could not sample field '{field.name}': {str(e)}")

            samples_str = ", ".join(samples) if samples else "No sample data available"

            prompt = (
                f"You are a GIS data schema expert. Analyze the following field and suggest a clean, professional "
                f"technical field name and a readable alias.\n\n"
                f"Original Name: '{field.name}'\n"
                f"Original Alias: '{field.aliasName}'\n"
                f"Sample Values: [{samples_str}]\n"
                f"Naming Convention for Name: '{convention}'\n"
                f"Language for Alias: '{alias_lang}'\n\n"
                f"Respond ONLY with a valid JSON object in this format: "
                f"{{\"new_name\": \"...\", \"new_alias\": \"...\"}}"
            )

            request_body = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }]
            }

            try:
                req = urllib.request.Request(
                    url,
                    data=json.dumps(request_body).encode('utf-8'),
                    headers={'Content-Type': 'application/json'}
                )

                with urllib.request.urlopen(req) as response:
                    res_data = json.loads(response.read().decode('utf-8'))

                    if 'candidates' not in res_data:
                        arcpy.AddWarning(f"No AI suggestions for field '{field.name}'.")
                        continue

                    text_response = res_data['candidates'][0]['content']['parts'][0]['text'].strip()

                    # Robust JSON extraction
                    try:
                        start_idx = text_response.find('{')
                        end_idx = text_response.rfind('}')
                        if start_idx != -1 and end_idx != -1:
                            json_str = text_response[start_idx:end_idx+1]
                            suggestions = json.loads(json_str)
                        else:
                            raise ValueError("JSON braces not found in response")
                        new_name = suggestions.get("new_name", field.name)
                        new_alias = suggestions.get("new_alias", field.aliasName)

                        arcpy.AddMessage(f"Renaming '{field.name}' -> '{new_name}' (Alias: {new_alias})")

                        # Apply changes using AlterField
                        # Note: This works best on File Geodatabases and Enterprise Geodatabases.
                        arcpy.management.AlterField(target_fc, field.name, new_name, new_alias)

                    except json.JSONDecodeError:
                        arcpy.AddWarning(f"AI returned invalid JSON for field '{field.name}': {text_response}")

                # Rate limiting for Gemini Flash free tier (approx 15 RPM)
                time.sleep(4.1)

            except Exception as e:
                arcpy.AddWarning(f"Error communicating with Gemini API for field '{field.name}': {str(e)}")

        arcpy.AddMessage("Field rename and alias update completed.")
        return
