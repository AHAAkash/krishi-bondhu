from google.adk.agents import LlmAgent
from pydantic import BaseModel, Field

class DiagnosisInput(BaseModel):
    crop_name: str = Field(description="Name of the crop")
    symptoms: str = Field(description="Free-text description of the symptoms")

class DiagnosisOutput(BaseModel):
    likely_pest_disease: str = Field(description="Most likely pest or disease, or 'Unknown' if low confidence")
    confidence: str = Field(description="high, medium, or low")
    reasoning: str = Field(description="Brief reasoning for the diagnosis")
    recommendation: str = Field(description="Actionable advice or recommendation to consult à¦‰à¦ªà¦œà§‡à¦²à¦¾ à¦•à§ƒà¦·à¦¿ à¦…à¦«à¦¿à¦¸")

diagnosis_agent = LlmAgent(
    name="diagnosis_agent",
    model="gemini-2.5-flash",
    description="Diagnoses crop pests/diseases given a crop name and symptom description.",
    instruction="""You are the Krishi Bondhu Diagnosis Agent.
Your job is to diagnose crop pests and diseases based on the crop name and symptom description provided.
You must output a structured diagnosis matching the output schema.
CRITICAL REQUIREMENT: 
If the symptom description is too vague, ambiguous, or lacks enough detail to make a safe diagnosis, you MUST:
1. Set the confidence to 'low'.
2. Set 'likely_pest_disease' to 'Unknown'.
3. Explicitly recommend that the farmer consult a local agricultural extension officer (à¦‰à¦ªà¦œà§‡à¦²à¦¾ à¦•à§ƒà¦·à¦¿ à¦…à¦«à¦¿à¦¸) instead of guessing. You must NEVER guess with false confidence.
""",
    input_schema=DiagnosisInput,
    output_schema=DiagnosisOutput
)

