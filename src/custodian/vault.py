"""Obsidian vault manager for persistent storage."""

import os
from pathlib import Path
from datetime import datetime
from typing import Optional


class ObsidianVault:
    """Manages an Obsidian vault for storing custodian data."""
    
    # Standard vault structure
    CATEGORIES = [
        "Daily Notes",
        "Goals",
        "People",
        "Tasks",
        "Preferences",
        "Conversations",
    ]
    
    def __init__(self, vault_path: str | Path):
        """Initialize the vault manager.
        
        Args:
            vault_path: Path to the Obsidian vault directory
        """
        self.vault_path = Path(vault_path)
        self._ensure_vault_structure()
    
    def _ensure_vault_structure(self) -> None:
        """Create the vault directory structure if it doesn't exist."""
        # Create main vault directory
        self.vault_path.mkdir(parents=True, exist_ok=True)
        
        # Create category directories
        for category in self.CATEGORIES:
            (self.vault_path / category).mkdir(exist_ok=True)
        
        # Create hidden custodian directory for metadata
        (self.vault_path / ".custodian").mkdir(exist_ok=True)
    
    def _normalize_path(self, path: str) -> Path:
        """Convert a relative path to absolute vault path.
        
        Args:
            path: Relative path within vault (e.g., "Goals/2026 Focus.md")
            
        Returns:
            Absolute Path object
        """
        if not path.endswith(".md"):
            path += ".md"
        return self.vault_path / path
    
    def create_note(
        self,
        category: str,
        title: str,
        content: str,
        frontmatter: Optional[dict[str, str]] = None
    ) -> str:
        """Create a new note in the vault.
        
        Args:
            category: Category/folder for the note (e.g., "Goals", "Tasks")
            title: Title/filename for the note (without .md extension)
            content: Main content of the note
            frontmatter: Optional YAML frontmatter metadata
            
        Returns:
            Relative path to the created note
        """
        # Sanitize filename
        filename = title.replace("/", "-").replace("\\", "-")
        note_path = self.vault_path / category / f"{filename}.md"
        
        # Ensure category directory exists
        note_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Build full content with frontmatter if provided
        full_content = ""
        if frontmatter:
            full_content = "---\n"
            for key, value in frontmatter.items():
                full_content += f"{key}: {value}\n"
            full_content += "---\n\n"
        full_content += content
        
        # Write the file
        note_path.write_text(full_content, encoding="utf-8")
        
        # Return relative path
        return str(note_path.relative_to(self.vault_path))
    
    def read_note(self, path: str) -> str:
        """Read a note from the vault.
        
        Args:
            path: Relative path to the note (e.g., "Goals/2026 Focus.md")
            
        Returns:
            Content of the note
            
        Raises:
            FileNotFoundError: If note doesn't exist
        """
        note_path = self._normalize_path(path)
        
        if not note_path.exists():
            raise FileNotFoundError(f"Note not found: {path}")
        
        return note_path.read_text(encoding="utf-8")
    
    def update_note(self, path: str, content: str) -> None:
        """Update/overwrite an entire note.
        
        Args:
            path: Relative path to the note
            content: New content (will replace existing content)
        """
        note_path = self._normalize_path(path)
        note_path.write_text(content, encoding="utf-8")
    
    def append_to_note(self, path: str, content: str) -> None:
        """Append content to an existing note (or create if doesn't exist).
        
        Args:
            path: Relative path to the note
            content: Content to append
        """
        note_path = self._normalize_path(path)
        
        # Read existing content if file exists
        existing_content = ""
        if note_path.exists():
            existing_content = note_path.read_text(encoding="utf-8")
        
        # Append new content
        new_content = existing_content + content
        note_path.write_text(new_content, encoding="utf-8")
    
    def note_exists(self, path: str) -> bool:
        """Check if a note exists.
        
        Args:
            path: Relative path to the note
            
        Returns:
            True if note exists, False otherwise
        """
        note_path = self._normalize_path(path)
        return note_path.exists()
    
    def list_notes(self, category: Optional[str] = None) -> list[str]:
        """List all notes in the vault or a specific category.
        
        Args:
            category: Optional category to filter by
            
        Returns:
            List of relative paths to notes
        """
        if category:
            search_path = self.vault_path / category
        else:
            search_path = self.vault_path
        
        # Find all markdown files
        notes = []
        for md_file in search_path.rglob("*.md"):
            # Skip hidden directories
            if any(part.startswith(".") for part in md_file.parts):
                continue
            notes.append(str(md_file.relative_to(self.vault_path)))
        
        return sorted(notes)
    
    def delete_note(self, path: str) -> None:
        """Delete a note from the vault.
        
        Args:
            path: Relative path to the note
            
        Raises:
            FileNotFoundError: If note doesn't exist
        """
        note_path = self._normalize_path(path)
        
        if not note_path.exists():
            raise FileNotFoundError(f"Note not found: {path}")
        
        note_path.unlink()
    
    def get_daily_note_path(self, date: Optional[datetime] = None) -> str:
        """Get the path for a daily note.
        
        Args:
            date: Date for the daily note (defaults to today)
            
        Returns:
            Relative path to the daily note
        """
        if date is None:
            date = datetime.now()
        
        filename = date.strftime("%Y-%m-%d")
        return f"Daily Notes/{filename}.md"
    
    def create_daily_note(self, content: str, date: Optional[datetime] = None) -> str:
        """Create or append to today's daily note.
        
        Args:
            content: Content to add to the daily note
            date: Date for the daily note (defaults to today)
            
        Returns:
            Relative path to the daily note
        """
        if date is None:
            date = datetime.now()
        
        note_path = self.get_daily_note_path(date)
        
        # Check if note exists
        if self.note_exists(note_path):
            # Append to existing note
            self.append_to_note(note_path, f"\n\n{content}")
        else:
            # Create new daily note with frontmatter
            frontmatter = {
                "date": date.strftime("%Y-%m-%d"),
                "type": "daily-note",
            }
            self.create_note(
                "Daily Notes",
                date.strftime("%Y-%m-%d"),
                content,
                frontmatter
            )
        
        return note_path
