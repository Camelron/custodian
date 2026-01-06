"""State definition for the custodian agent."""

from typing import Annotated, TypedDict
from langgraph.graph import MessagesState
from langchain_core.messages import AnyMessage


class CustodianState(MessagesState):
    """Extended state for the custodian agent.
    
    Inherits from MessagesState which provides:
    - messages: List of messages in the conversation
    
    Additional state fields for life management:
    """
    
    # User context and preferences
    user_context: dict[str, str | int | bool] = {}
    
    # Pending tasks or reminders
    pending_actions: list[dict[str, str]] = []
    
    # Agent's internal reasoning/notes
    agent_notes: str = ""
    
    # Flags for control flow
    requires_human_input: bool = False
    should_continue: bool = True
