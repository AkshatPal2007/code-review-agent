"""
Model factory for dynamic model selection.
"""
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.models.groq import GroqModel
from agent.state import AgentState

def get_model(state: AgentState):
    """Dynamically instantiate the model based on state config."""
    provider = state.get("model_provider", "gemini")
    name = state.get("model_name", "gemini-2.5-flash")
    
    if provider == "groq":
        return GroqModel(name)
    return GoogleModel(name)
