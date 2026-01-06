"""Main custodian agent implementation."""

import os
import logging
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
import yaml

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from custodian.state import CustodianState
from custodian.vault import ObsidianVault
from custodian.semantic_index import SemanticIndex
from custodian.tools.life_management import CUSTODIAN_TOOLS, set_vault


# Load environment variables
load_dotenv()

# Setup logging
logger = logging.getLogger("custodian")


def setup_logging(level: str = "INFO") -> None:
    """Setup logging configuration.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    # Configure logger
    logger.setLevel(log_level)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    
    # Formatter
    if log_level == logging.DEBUG:
        formatter = logging.Formatter(
            '[%(asctime)s] %(name)s.%(funcName)s:%(lineno)d - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
    else:
        formatter = logging.Formatter(
            '[%(asctime)s] %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
    
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)


def load_config(config_path: str | Path | None = None) -> dict:
    """Load configuration from config.yaml.
    
    Args:
        config_path: Path to config file (defaults to config/config.yaml)
        
    Returns:
        Configuration dictionary
    """
    if config_path is None:
        # Try to find config.yaml relative to this file
        current_dir = Path(__file__).parent
        config_path = current_dir.parent.parent / "config" / "config.yaml"
    
    config_path = Path(config_path)
    
    if not config_path.exists():
        # Return default config if file doesn't exist
        return {
            "storage": {
                "type": "obsidian",
                "path": "./custodian-vault"
            }
        }
    
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


class CustodianAgent:
    """Main custodian agent that manages the user's life."""
    
    def __init__(self, model_provider: Literal["openai", "anthropic", "gemini"] = "gemini", vault_path: str | None = None, config_path: str | Path | None = None, debug: bool = False):
        """Initialize the custodian agent.
        
        Args:
            model_provider: Which LLM provider to use (openai, anthropic, or gemini)
            vault_path: Path to Obsidian vault (overrides config if provided)
            config_path: Path to config.yaml file (defaults to config/config.yaml)
            debug: Enable debug logging
        """
        # Setup logging
        setup_logging("DEBUG" if debug else "INFO")
        self.debug = debug
        
        logger.info("Initializing Custodian Agent...")
        
        # Load configuration
        self.config = load_config(config_path)
        logger.debug(f"Loaded config: {self.config}")
        
        # Initialize vault
        if vault_path is None:
            # Try config.yaml first, then env var, then default
            vault_path = self.config.get("storage", {}).get("path", os.getenv("VAULT_PATH", "./custodian-vault"))
        
        # Expand environment variables and user home directory
        vault_path = os.path.expandvars(os.path.expanduser(vault_path))
        
        self.vault = ObsidianVault(vault_path)
        set_vault(self.vault)  # Make vault available to tools
        
        logger.info(f"Initialized vault at: {vault_path}")
        
        # Initialize semantic index
        self.semantic_index = SemanticIndex(Path(vault_path))
        
        # Check if index needs rebuilding (smart check based on file modifications)
        if self.semantic_index.needs_rebuild():
            logger.info("Vault contents changed, rebuilding semantic index...")
            self.semantic_index.rebuild_index(self.vault)
        else:
            logger.info("Semantic index is up to date")
        
        # Initialize model
        logger.debug(f"Initializing {model_provider} model...")
        self.model = self._initialize_model(model_provider)
        self.model_with_tools = self.model.bind_tools(CUSTODIAN_TOOLS)
        logger.info(f"Model initialized: {model_provider}")
        
        # Build graph
        logger.debug("Building state graph...")
        self.graph = self._build_graph()
        logger.info("Custodian Agent ready!")
        
    def _initialize_model(self, provider: str):
        """Initialize the LLM model."""
        if provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model="gpt-4o-mini",
                temperature=0.7,
            )
        elif provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model="claude-3-5-sonnet-20241022",
                temperature=0.7,
            )
        elif provider == "gemini":
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model="gemini-2.0-flash-exp",
                temperature=0.7,
            )
        else:
            raise ValueError(f"Unknown provider: {provider}")
    
    def _build_graph(self) -> StateGraph:
        """Build the agent's state graph."""
        # Create the graph with memory persistence
        checkpointer = MemorySaver()
        graph = StateGraph(CustodianState)
        
        # Add nodes
        graph.add_node("process_action", self.process_action)
        graph.add_node("check_human_input", self.check_human_input)
        graph.add_node("respond", self.respond)
        graph.add_node("reflect_and_store", self.reflect_and_store)
        
        # Define the flow
        graph.add_edge(START, "process_action")
        graph.add_conditional_edges(
            "process_action",
            self.should_request_human_input,
            {
                "human_input": "check_human_input",
                "respond": "respond",
            }
        )
        graph.add_edge("check_human_input", "respond")
        graph.add_edge("respond", "reflect_and_store")
        graph.add_edge("reflect_and_store", END)
        
        # Compile with checkpointing for persistence
        return graph.compile(checkpointer=checkpointer)
    
    def process_action(self, state: CustodianState) -> dict:
        """Process any actions needed based on the request."""
        messages = state["messages"]
        user_message = messages[-1].content if messages else ""
        
        logger.debug(f"Processing action for message: {user_message[:100]}...")
        
        # Retrieve relevant context from vault via semantic search
        relevant_docs = self.semantic_index.search(user_message, top_k=3)
        logger.info(f"Semantic search found {len(relevant_docs)} relevant documents")
        
        if self.debug and relevant_docs:
            for i, doc in enumerate(relevant_docs):
                logger.debug(f"  Doc {i+1}: {doc['title']} (score: {doc['score']:.3f})")
        
        # Build context string from retrieved documents
        context_str = ""
        if relevant_docs:
            context_str = "\n\nRELEVANT CONTEXT FROM USER'S VAULT:\n"
            for doc in relevant_docs:
                context_str += f"\n--- {doc['title']} ---\n"
                # Truncate long documents
                content = doc['content'][:500] + "..." if len(doc['content']) > 500 else doc['content']
                context_str += content + "\n"
        
        # System prompt with context
        system_msg = SystemMessage(content=f"""You are a personal life custodian assistant.
Your role is to understand the user's needs, manage their tasks, reminders, and provide
proactive assistance.

You have access to tools to store and retrieve information from the user's Obsidian vault.
Use these tools when:
- The user shares information worth remembering (goals, preferences, important details)
- The user wants to create tasks or set goals
- You learn something new about the user during conversation

IMPORTANT: You have full conversation history. Reference previous exchanges in this conversation
to provide context-aware responses. If the user grants an exception or clarifies something,
remember it for the rest of this conversation.
{context_str}""")
        
        # Call model with tools to let it decide what actions to take
        logger.debug("Calling LLM with tools...")
        response = self.model_with_tools.invoke([system_msg] + messages)
        
        # Check if there are tool calls to execute
        if hasattr(response, "tool_calls") and response.tool_calls:
            logger.info(f"Executing {len(response.tool_calls)} tool call(s)")
            # Execute tool calls
            from langchain_core.messages import ToolMessage
            
            tool_messages = []
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call["args"]
                logger.info(f"  → {tool_name}({', '.join(f'{k}={v!r}' for k, v in tool_args.items())})") 
                
                # Find the tool
                tool = next((t for t in CUSTODIAN_TOOLS if t.name == tool_name), None)
                if tool:
                    try:
                        # Execute the tool
                        result = tool.invoke(tool_args)
                        logger.debug(f"  ← {tool_name} result: {result}")
                        tool_messages.append(
                            ToolMessage(content=str(result), tool_call_id=tool_call["id"])
                        )
                    except Exception as e:
                        logger.error(f"  ✗ {tool_name} error: {e}")
                        tool_messages.append(
                            ToolMessage(content=f"Error: {str(e)}", tool_call_id=tool_call["id"])
                        )
            
            # Get final response after tool execution
            logger.debug("Getting final response after tool execution...")
            final_response = self.model.invoke([system_msg] + messages + [response] + tool_messages)
            
            return {
                "messages": [response] + tool_messages + [final_response],
                "agent_notes": f"Executed tools: {', '.join(tc['name'] for tc in response.tool_calls)}",
            }
        
        # No tools needed, response is final
        logger.debug("No tools called, returning direct response")
        return {
            "messages": [response],
            "agent_notes": "No tools executed.",
        }
    
    def should_request_human_input(self, state: CustodianState) -> str:
        """Determine if human input is required."""
        # Logic to determine if we need to interrupt for human feedback
        if state.get("requires_human_input", False):
            return "human_input"
        return "respond"
    
    def check_human_input(self, state: CustodianState) -> dict:
        """Handle human-in-the-loop interaction."""
        # This would pause and wait for human input
        # LangGraph's interrupt mechanism handles this
        return {
            "requires_human_input": False,
        }
    
    def respond(self, state: CustodianState) -> dict:
        """Final response node - just marks completion."""
        return {
            "should_continue": False,
        }
    
    def reflect_and_store(self, state: CustodianState) -> dict:
        """Reflect on the conversation and store important insights."""
        messages = state["messages"]
        
        # Only reflect if there are recent messages (don't reflect on empty conversations)
        if len(messages) < 2:
            logger.debug("Skipping reflection - not enough messages")
            return {}
        
        logger.debug("Running post-conversation reflection...")
        
        # Take last several messages for reflection (user + assistant exchanges)
        recent_messages = messages[-6:] if len(messages) >= 6 else messages
        
        # Create reflection prompt
        reflection_prompt = SystemMessage(content="""Review this conversation and determine if you learned anything important about the user that should be remembered long-term.

You have access to the store_conversation_note tool. Use it to save insights such as:
- User granted an exception to a rule or goal (e.g., "User requested one-time exception to bar rule on 2026-01-05")
- User revealed a preference, constraint, or pattern (e.g., "User prefers to study in the morning")
- User shared important life context (e.g., "User has a big exam on Friday")
- User made a commitment or decision (e.g., "User committed to reduce drinking to weekends only")
- Behavioral patterns observed (e.g., "User frequently asks for bar recommendations on Thursdays")

Be selective - only store genuinely important information, not routine chitchat.
If nothing significant was learned, don't call any tools.

IMPORTANT: Be concise. Write insights in third person ("User...") for future reference.""")
        
        # Call model with tools to decide what to store
        response = self.model_with_tools.invoke([reflection_prompt] + recent_messages)
        
        # Execute any tool calls (likely store_conversation_note)
        if hasattr(response, "tool_calls") and response.tool_calls:
            logger.info(f"Reflection: Storing {len(response.tool_calls)} insight(s)")
            from langchain_core.messages import ToolMessage
            
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                logger.debug(f"  → Reflection calling {tool_name}")
                tool = next((t for t in CUSTODIAN_TOOLS if t.name == tool_name), None)
                if tool:
                    try:
                        result = tool.invoke(tool_call["args"])
                        logger.info(f"  ✓ Stored: {result}")
                    except Exception as e:
                        logger.error(f"  ✗ Error storing reflection: {e}")
        else:
            logger.debug("Reflection: Nothing significant to store")
        
        # Return empty dict - reflection doesn't modify user-facing state
        return {}
    
    def should_continue_execution(self, state: CustodianState) -> str:
        """Determine if agent should continue processing or end."""
        if state.get("should_continue", False):
            return "continue"
        return "end"
    
    def run(self, user_input: str, thread_id: str = "default") -> str:
        """Run the agent with user input.
        
        Args:
            user_input: The user's message
            thread_id: Unique identifier for this conversation thread (for persistence)
            
        Returns:
            The agent's response
        """
        config = {"configurable": {"thread_id": thread_id}}
        
        # Invoke the graph - it will append to existing messages in the thread
        result = self.graph.invoke(
            {"messages": [HumanMessage(content=user_input)]},
            config=config,
        )
        
        # Return the last AI message
        for msg in reversed(result["messages"]):
            if isinstance(msg, AIMessage):
                return msg.content
        
        return "I'm sorry, I couldn't process that request."
    
    async def run_async(self, user_input: str, thread_id: str = "default") -> str:
        """Async version of run method."""
        config = {"configurable": {"thread_id": thread_id}}
        
        result = await self.graph.ainvoke(
            {"messages": [HumanMessage(content=user_input)]},
            config=config,
        )
        
        for msg in reversed(result["messages"]):
            if isinstance(msg, AIMessage):
                return msg.content
        
        return "I'm sorry, I couldn't process that request."


if __name__ == "__main__":
    # Simple test
    agent = CustodianAgent()
    response = agent.run("Hello! Can you help me organize my tasks?")
    print(response)
