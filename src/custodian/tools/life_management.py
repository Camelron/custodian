"""Tools for the custodian agent with Obsidian vault integration."""

from typing import Any
from datetime import datetime
from langchain_core.tools import tool

# Vault instance will be injected by the agent
_vault = None


def set_vault(vault):
    """Set the vault instance for tools to use."""
    global _vault
    _vault = vault


@tool
def store_note(category: str, title: str, content: str) -> str:
    """Store a note in the Obsidian vault.
    
    Args:
        category: Category/folder for the note (Goals, Tasks, People, Preferences, etc.)
        title: Title of the note
        content: Content to store in the note
        
    Returns:
        Confirmation message with path
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        path = _vault.create_note(category, title, content)
        return f"Created note: {path}"
    except Exception as e:
        return f"Error creating note: {str(e)}"


@tool
def retrieve_note(path: str) -> str:
    """Retrieve a note from the Obsidian vault.
    
    Args:
        path: Relative path to the note (e.g., "Goals/2026 Focus")
        
    Returns:
        Content of the note or error message
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        return _vault.read_note(path)
    except FileNotFoundError:
        return f"Note not found: {path}"
    except Exception as e:
        return f"Error reading note: {str(e)}"


@tool
def append_to_note(path: str, content: str) -> str:
    """Append content to an existing note or create if it doesn't exist.
    
    Args:
        path: Relative path to the note (e.g., "Goals/2026 Focus")
        content: Content to append
        
    Returns:
        Confirmation message
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        _vault.append_to_note(path, content)
        return f"Appended to note: {path}"
    except Exception as e:
        return f"Error appending to note: {str(e)}"


@tool
def list_notes(category: str = "") -> str:
    """List all notes in the vault or a specific category.
    
    Args:
        category: Optional category to filter by (Goals, Tasks, People, etc.)
        
    Returns:
        List of note paths
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        notes = _vault.list_notes(category if category else None)
        if not notes:
            return f"No notes found{' in ' + category if category else ''}"
        return "\n".join(notes)
    except Exception as e:
        return f"Error listing notes: {str(e)}"


@tool
def store_goal(goal: str, context: str = "") -> str:
    """Store a user goal in the Goals section.
    
    Args:
        goal: The goal to store
        context: Optional context about the goal
        
    Returns:
        Confirmation message
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        current_year = datetime.now().year
        path = f"Goals/{current_year} Focus Areas"
        
        # Format the goal entry
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        entry = f"\n## {goal}\n"
        if context:
            entry += f"{context}\n"
        entry += f"*Added: {timestamp}*\n"
        
        # Append to goals note
        _vault.append_to_note(path, entry)
        return f"Stored goal: {goal}"
    except Exception as e:
        return f"Error storing goal: {str(e)}"


@tool
def retrieve_goals() -> str:
    """Retrieve all user goals.
    
    Returns:
        Content of the goals note or error message
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        current_year = datetime.now().year
        path = f"Goals/{current_year} Focus Areas"
        
        if _vault.note_exists(path):
            return _vault.read_note(path)
        else:
            return "No goals found for this year."
    except Exception as e:
        return f"Error retrieving goals: {str(e)}"


@tool
def add_task(task_description: str, priority: str = "medium", due_date: str = "") -> str:
    """Add a new task to the user's task list.
    
    Args:
        task_description: Description of the task
        priority: Priority level (low, medium, high)
        due_date: Optional due date
        
    Returns:
        Confirmation message
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        path = "Tasks/Active Tasks"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        # Format task entry
        task_entry = f"\n- [ ] {task_description}"
        if priority:
            task_entry += f" `{priority}`"
        if due_date:
            task_entry += f" 📅 {due_date}"
        task_entry += f" *(added {timestamp})*\n"
        
        _vault.append_to_note(path, task_entry)
        return f"Added task: {task_description}"
    except Exception as e:
        return f"Error adding task: {str(e)}"


@tool
def list_tasks() -> str:
    """List all active tasks.
    
    Returns:
        Content of the tasks note
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        path = "Tasks/Active Tasks"
        if _vault.note_exists(path):
            return _vault.read_note(path)
        else:
            return "No active tasks found."
    except Exception as e:
        return f"Error listing tasks: {str(e)}"


@tool
def add_to_daily_note(content: str) -> str:
    """Add content to today's daily note.
    
    Args:
        content: Content to add to today's daily note
        
    Returns:
        Confirmation message
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        timestamp = datetime.now().strftime("%H:%M")
        entry = f"\n### {timestamp}\n{content}\n"
        path = _vault.create_daily_note(entry)
        return f"Added to daily note: {path}"
    except Exception as e:
        return f"Error adding to daily note: {str(e)}"


@tool
def store_preference(key: str, value: str) -> str:
    """Store a user preference.
    
    Args:
        key: Preference key (e.g., "favorite_color", "work_hours")
        value: Preference value
        
    Returns:
        Confirmation message
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        path = "Preferences/User Preferences"
        timestamp = datetime.now().strftime("%Y-%m-%d")
        
        entry = f"\n## {key}\n{value}\n*Updated: {timestamp}*\n"
        
        # Check if preference already exists and update
        if _vault.note_exists(path):
            content = _vault.read_note(path)
            # Simple replacement logic - could be more sophisticated
            if f"## {key}" in content:
                # Update existing preference
                lines = content.split("\n")
                new_lines = []
                skip_until_next = False
                for line in lines:
                    if line == f"## {key}":
                        skip_until_next = True
                        continue
                    if skip_until_next and line.startswith("## "):
                        skip_until_next = False
                    if not skip_until_next:
                        new_lines.append(line)
                content = "\n".join(new_lines) + entry
                _vault.update_note(path, content)
            else:
                _vault.append_to_note(path, entry)
        else:
            _vault.create_note("Preferences", "User Preferences", entry)
        
        return f"Stored preference: {key} = {value}"
    except Exception as e:
        return f"Error storing preference: {str(e)}"


@tool
def store_conversation_note(insight: str) -> str:
    """Store an important insight or detail from the conversation.
    
    Use this when you learn something important about the user that should be remembered
    long-term (beyond this conversation session). Examples include:
    - One-time exceptions to rules or goals
    - Preferences or constraints revealed in conversation
    - Commitments or decisions made
    - Behavioral patterns observed
    
    Args:
        insight: The insight or information to remember (be specific and include dates)
        
    Returns:
        Confirmation message
    """
    if _vault is None:
        return "Error: Vault not initialized"
    
    try:
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        path = "Conversations/Conversation Insights"
        
        entry = f"\n### {timestamp}\n{insight}\n"
        
        _vault.append_to_note(path, entry)
        return f"Stored insight: {insight[:50]}..."
    except Exception as e:
        return f"Error storing insight: {str(e)}"


# Export all tools as a list for easy integration
CUSTODIAN_TOOLS = [
    store_note,
    retrieve_note,
    append_to_note,
    list_notes,
    store_goal,
    retrieve_goals,
    add_task,
    list_tasks,
    add_to_daily_note,
    store_preference,
    store_conversation_note,
]
