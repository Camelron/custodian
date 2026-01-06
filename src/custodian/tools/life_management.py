"""Example tool for storing and retrieving structured life data."""

from typing import Any
from langchain_core.tools import tool


@tool
def store_life_data(category: str, key: str, value: Any) -> str:
    """Store structured data about the user's life.
    
    Args:
        category: The category of data (e.g., 'preferences', 'contacts', 'goals')
        key: The specific key within that category
        value: The value to store
        
    Returns:
        Confirmation message
    """
    # TODO: Implement actual storage (database, JSON file, etc.)
    # For now, this is a placeholder
    return f"Stored {category}.{key} = {value}"


@tool
def retrieve_life_data(category: str, key: str) -> Any:
    """Retrieve structured data about the user's life.
    
    Args:
        category: The category of data
        key: The specific key within that category
        
    Returns:
        The stored value or None if not found
    """
    # TODO: Implement actual retrieval
    return None


@tool
def add_task(task_description: str, priority: str = "medium", due_date: str | None = None) -> str:
    """Add a new task to the user's task list.
    
    Args:
        task_description: Description of the task
        priority: Priority level (low, medium, high)
        due_date: Optional due date in YYYY-MM-DD format
        
    Returns:
        Confirmation message with task ID
    """
    # TODO: Implement task storage
    return f"Added task: {task_description} (priority: {priority})"


@tool
def list_tasks(status: str = "pending") -> list[dict[str, Any]]:
    """List tasks based on status.
    
    Args:
        status: Filter by status (pending, completed, all)
        
    Returns:
        List of tasks
    """
    # TODO: Implement task retrieval
    return []


@tool
def set_reminder(message: str, trigger_time: str) -> str:
    """Set a reminder for a specific time.
    
    Args:
        message: The reminder message
        trigger_time: When to trigger (ISO format or natural language)
        
    Returns:
        Confirmation with reminder ID
    """
    # TODO: Implement reminder scheduling
    return f"Reminder set: {message} at {trigger_time}"


# Export all tools as a list for easy integration
CUSTODIAN_TOOLS = [
    store_life_data,
    retrieve_life_data,
    add_task,
    list_tasks,
    set_reminder,
]
