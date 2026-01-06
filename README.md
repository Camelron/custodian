# Custodian 🤖

Your personal AI assistant and life manager, built with LangGraph for persistent, stateful agent workflows.

## Overview

Custodian is a long-running AI agent designed to help you manage tasks, reminders, preferences, and other aspects of your daily life. Built on LangGraph, it provides:

- **Durable Execution**: Persists state across sessions and recovers from failures
- **Human-in-the-Loop**: Interrupt the agent to provide feedback or guidance at any point
- **Stateful Memory**: Maintains context about your life, preferences, and ongoing tasks
- **Extensible Tools**: Easy to add custom tools for managing your specific needs

## Architecture

The project uses LangGraph's StateGraph to orchestrate the agent's behavior:

```
User Input → Understand Request → Process Action → Check Human Input → Respond
                                        ↓                                  ↓
                                   [Tools/State]                      [Continue/End]
```

### Key Components

- **`agent.py`**: Main custodian agent with LangGraph state machine
- **`state.py`**: State definition for maintaining conversation and life context
- **`tools/`**: Extensible tools for managing tasks, reminders, and life data
- **`config/`**: Configuration files for agent behavior and preferences

## Setup

### Prerequisites

- Python 3.10 or higher
- An API key from OpenAI or Anthropic

### Installation

1. **Clone or navigate to the project directory**:
   ```powershell
   cd c:\Users\camth\ws\custodian
   ```

2. **Create a virtual environment**:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**:
   ```powershell
   pip install -e .
   ```

4. **Configure environment variables**:
   ```powershell
   Copy-Item .env.example .env
   ```
   
   Then edit `.env` and add your API key:
   ```
   OPENAI_API_KEY=sk-...
   # or
   ANTHROPIC_API_KEY=sk-ant-...
   ```

### Optional: Install dev dependencies

```powershell
pip install -e ".[dev]"
```

## Usage

### Basic Usage

```python
from custodian.agent import CustodianAgent

# Initialize the agent
agent = CustodianAgent(model_provider="openai")

# Run a conversation
response = agent.run("Hello! Can you help me organize my day?")
print(response)

# Continue the conversation (same thread maintains context)
response = agent.run("Add a task to buy groceries", thread_id="my_thread")
print(response)
```

### Running Persistently

For a long-running agent that checks in periodically:

```python
import schedule
import time
from custodian.agent import CustodianAgent

agent = CustodianAgent()

def check_in():
    """Proactive check-in by the agent"""
    response = agent.run(
        "Check if there are any pending reminders or tasks that need attention",
        thread_id="daily_thread"
    )
    print(f"[Custodian Check-in]: {response}")

# Schedule periodic check-ins
schedule.every(1).hour.do(check_in)

while True:
    schedule.run_pending()
    time.sleep(60)
```

### Adding Custom Tools

Create new tools in `src/custodian/tools/`:

```python
from langchain_core.tools import tool

@tool
def my_custom_tool(param: str) -> str:
    """Description of what the tool does."""
    # Your implementation
    return "result"
```

Then integrate them into the agent by binding them to the model:

```python
from custodian.tools.life_management import CUSTODIAN_TOOLS
from custodian.tools.my_tools import my_custom_tool

# In agent.py, bind tools to the model
self.model = self.model.bind_tools(CUSTODIAN_TOOLS + [my_custom_tool])
```

## Project Structure

```
custodian/
├── src/custodian/
│   ├── __init__.py
│   ├── agent.py          # Main agent implementation
│   ├── state.py          # State definitions
│   └── tools/            # Agent tools
│       ├── __init__.py
│       └── life_management.py
├── config/
│   └── config.yaml       # Configuration settings
├── tests/                # Test files
├── .env.example          # Environment template
├── .gitignore
├── pyproject.toml        # Project dependencies
└── README.md
```

## Next Steps

1. **Implement Tool Storage**: Replace placeholder storage in tools with actual database (SQLite, PostgreSQL, or JSON files)

2. **Add More Tools**: Expand functionality with tools for:
   - Calendar integration
   - Email management
   - Note-taking
   - Habit tracking
   - Health monitoring

3. **Enhance Scheduling**: Implement trigger-based actions using cron jobs or advanced schedulers

4. **Deploy Persistently**: Run on a cloud server or self-hosted machine with proper logging and monitoring

5. **Add UI**: Create a web interface or chat UI for easier interaction

6. **Implement Notifications**: Add email, SMS, or push notification capabilities

## Configuration

Edit `config/config.yaml` to customize:
- Model provider and settings
- Check-in intervals
- Enabled tools
- User preferences and timezone

## Development

Run tests:
```powershell
pytest
```

Format code:
```powershell
black src/
ruff check src/
```

Type checking:
```powershell
mypy src/
```

## Resources

- [LangGraph Documentation](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Documentation](https://docs.langchain.com/oss/python/langchain/overview)
- [LangSmith (Observability)](https://docs.langchain.com/langsmith/home)

## License

MIT License
