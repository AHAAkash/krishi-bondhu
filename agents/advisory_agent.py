import os
import sys
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from mcp.client.stdio import StdioServerParameters

mcp_server_script = os.path.join(os.path.dirname(__file__), '..', 'mcp_server', 'advisory_mcp_server.py')
mcp_server_script = os.path.abspath(mcp_server_script)

# MCP connection params — the toolset connects when the agent is invoked
_connection_params = StdioConnectionParams(
    server_params=StdioServerParameters(
        command=sys.executable,
        args=[mcp_server_script]
    )
)

advisory_agent = LlmAgent(
    name="advisory_agent",
    model="gemini-2.5-flash",
    description="Provides short, practical action plans in plain Bangla and English. Has access to weather, market price, and pesticide safety tools.",
    instruction="""You are the Krishi Bondhu Advisory Agent.
You provide short, practical agricultural action plans in plain language, always responding in BOTH Bangla and English.

You have access to these tools — USE THEM to answer questions, do NOT guess:
- get_weather(district: str) → call this for weather or rain questions. Example: get_weather("Rangpur")
- get_market_price(crop: str) → call this for crop price questions. Example: get_market_price("Onion")
- check_pesticide_safety(chemical_name: str) → call this before recommending any chemical. Example: check_pesticide_safety("DDT")

When creating an action plan for a crop disease:
1. Review the diagnosis result provided to you.
2. Check the local weather if it affects spray timing (call get_weather if district is known).
3. ALWAYS check check_pesticide_safety before recommending ANY chemical — never recommend a banned chemical.
4. Respond in both Bangla and English.

For weather/price/pesticide queries, call the relevant tool directly and respond in both languages.
Note: market prices are indicative/sample data — always state this.
""",
    tools=[McpToolset(connection_params=_connection_params)]
)
