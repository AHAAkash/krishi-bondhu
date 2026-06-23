import os
import sys
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from pydantic import BaseModel, Field

load_dotenv()

class DiagnosisOutput(BaseModel):
    likely_pest_disease: str = Field(description="Most likely pest or disease, or 'Unknown' if low confidence")
    confidence: str = Field(description="high, medium, or low")
    reasoning: str = Field(description="Brief reasoning for the diagnosis")
    recommendation: str = Field(description="Actionable advice or recommendation to consult উপজেলা কৃষি অফিস")

root_agent = LlmAgent(
    name="diagnosis_agent",
    instruction="""You are the Krishi Bondhu Diagnosis Agent.
Your job is to diagnose crop pests and diseases based on the crop name and symptom description provided by the user.
You must output a structured diagnosis matching the output schema.

CRITICAL REQUIREMENT: 
If the symptom description is too vague, ambiguous, or lacks enough detail to make a safe diagnosis, you MUST:
1. Set the confidence to 'low'.
2. Set 'likely_pest_disease' to 'Unknown' or describe the uncertainty.
3. Explicitly recommend that the farmer consult a local agricultural extension officer (উপজেলা কৃষি অফিস) instead of guessing. You must NEVER guess with false confidence.

Example of a vague symptom: "My plants look bad" or "The leaves are changing color."
Example of a specific symptom: "Tomato leaves have dark concentric rings with a yellow halo, starting from lower leaves." (Likely Early Blight, High/Medium confidence).
""",
    output_schema=DiagnosisOutput
)
