# Krishi Bondhu (কৃষি বন্ধু)

An AI agent system that gives Bangladeshi smallholder farmers practical crop advisory: pest/disease diagnosis, local weather, market price context, and pesticide-safety guardrails, in plain Bangla/English.

Built for the Agents for Good hackathon track.

## Project Structure

- `agents/`: Contains the multi-agent system built with Google ADK (orchestrator, diagnosis, advisory).
- `mcp_server/`: Custom FastMCP server for tools (weather, market prices, pesticide safety).
- `data/`: Curated JSON/CSV data for market prices and restricted pesticides.
- `evals/`: Evaluation scripts and datasets to measure system performance and safety.
