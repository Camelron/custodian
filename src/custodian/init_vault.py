"""Script to initialize a new Obsidian vault for the custodian."""

from pathlib import Path
from custodian.vault import ObsidianVault


def initialize_vault(vault_path: str) -> None:
    """Initialize a new Obsidian vault with starter notes.
    
    Args:
        vault_path: Path where the vault should be created
    """
    print(f"Initializing Obsidian vault at: {vault_path}")
    
    # Create vault (this will create directory structure)
    vault = ObsidianVault(vault_path)
    print("✓ Created vault directory structure")
    
    # Create starter notes
    
    # 1. Welcome note
    welcome_content = """# Welcome to Your Custodian Vault

This vault is managed by your personal Custodian AI assistant. It will automatically organize your:
- Goals and aspirations
- Tasks and to-dos  
- Daily notes and reflections
- Preferences and settings
- People and relationships

Feel free to edit any notes manually - the Custodian will respect your changes!

## Getting Started

1. Talk to your Custodian about your goals
2. Ask it to track tasks for you
3. Let it add to your daily notes
4. Build your personal knowledge base together

---
*Created by Custodian v0.1.0*
"""
    vault.create_note("", "Welcome", welcome_content)
    print("✓ Created Welcome.md")
    
    # 2. Goals starter
    goals_content = """# 2026 Focus Areas

## Primary Goals
(Your custodian will add goals here as you discuss them)

## Progress Notes
"""
    vault.create_note("Goals", "2026 Focus Areas", goals_content)
    print("✓ Created Goals/2026 Focus Areas.md")
    
    # 3. Tasks starter
    tasks_content = """# Active Tasks

## Today
- [ ] Talk to your Custodian!

## This Week

## Backlog
"""
    vault.create_note("Tasks", "Active Tasks", tasks_content)
    print("✓ Created Tasks/Active Tasks.md")
    
    # 4. Preferences starter
    preferences_content = """# User Preferences

Your Custodian will learn and store your preferences here.

## Work Hours
(Not set yet)

## Communication Style
(Not set yet)

## Focus Times
(Not set yet)
"""
    vault.create_note("Preferences", "User Preferences", preferences_content)
    print("✓ Created Preferences/User Preferences.md")
    
    # 5. README for the vault
    readme_content = """# Custodian Vault

This is an Obsidian-compatible vault managed by your Custodian AI assistant.

## Structure

- **Daily Notes/**: Daily journal entries
- **Goals/**: Your goals and aspirations
- **Tasks/**: Task lists and to-dos
- **People/**: Notes about people you interact with
- **Preferences/**: Your preferences and settings
- **Conversations/**: Conversation history with your Custodian

## Usage

You can open this vault in Obsidian to view and edit notes manually.
The Custodian will automatically update notes as you interact with it.

## Tips

- Use `[[Wiki Links]]` to link between notes
- The Custodian respects manual edits
- All notes are plain markdown - no lock-in!
"""
    vault.create_note("", "README", readme_content)
    print("✓ Created README.md")
    
    print(f"\n✅ Vault initialized successfully at: {vault_path}")
    print(f"\nYou can now:")
    print(f"  1. Open this folder in Obsidian")
    print(f"  2. Start chatting with your Custodian")
    print(f"  3. Watch your knowledge base grow!\n")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        vault_path = sys.argv[1]
    else:
        vault_path = input("Enter vault path (default: ./custodian-vault): ").strip()
        if not vault_path:
            vault_path = "./custodian-vault"
    
    initialize_vault(vault_path)
