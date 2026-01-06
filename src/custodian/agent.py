"""Main custodian agent implementation."""

import os
from typing import Literal
from dotenv import load_dotenv

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from custodian.state import CustodianState


# Load environment variables
load_dotenv()


class CustodianAgent:
    """Main custodian agent that manages the user's life."""
    
    def __init__(self, model_provider: Literal["openai", "anthropic", "gemini"] = "gemini"):
        """Initialize the custodian agent.
        
        Args:
            model_provider: Which LLM provider to use (openai, anthropic, or gemini)
        """
        self.model = self._initialize_model(model_provider)
        self.graph = self._build_graph()
        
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
        graph.add_node("understand_request", self.understand_request)
        graph.add_node("process_action", self.process_action)
        graph.add_node("check_human_input", self.check_human_input)
        graph.add_node("respond", self.respond)
        
        # Define the flow
        graph.add_edge(START, "understand_request")
        graph.add_edge("understand_request", "process_action")
        graph.add_conditional_edges(
            "process_action",
            self.should_request_human_input,
            {
                "human_input": "check_human_input",
                "respond": "respond",
            }
        )
        graph.add_edge("check_human_input", "respond")
        graph.add_conditional_edges(
            "respond",
            self.should_continue_execution,
            {
                "continue": "understand_request",
                "end": END,
            }
        )
        
        # Compile with checkpointing for persistence
        return graph.compile(checkpointer=checkpointer)
    
    def understand_request(self, state: CustodianState) -> dict:
        """Understand the user's request and update internal state."""
        messages = state["messages"]
        
        # System prompt for understanding user intent
        system_msg = SystemMessage(content="""You are a personal life custodian assistant.
Your role is to understand the user's needs, manage their tasks, reminders, and provide
proactive assistance. Analyze the user's message and determine what action is needed.""")
        
        # Get LLM response
        response = self.model.invoke([system_msg] + messages)
        
        return {
            "messages": [response],
            "agent_notes": f"Understanding: {response.content[:100]}...",
        }
    
    def process_action(self, state: CustodianState) -> dict:
        """Process any actions needed based on the request."""
        # This is where you'll integrate tools and take actions
        # For now, it's a placeholder
        
        return {
            "agent_notes": state["agent_notes"] + "\nProcessing actions...",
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
        """Generate final response to the user."""
        messages = state["messages"]
        
        # Create response
        system_msg = SystemMessage(content="""Provide a helpful, conversational response
to the user. Be proactive and friendly. Summarize what you've done or understood.""")
        
        response = self.model.invoke([system_msg] + messages[-3:])  # Last few messages
        
        return {
            "messages": [response],
            "should_continue": False,  # End by default, unless triggered to continue
        }
    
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
