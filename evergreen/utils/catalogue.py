"""The bot's real commands, read from the running code."""
from discord import app_commands


def command_catalogue(tree: app_commands.CommandTree) -> str:
    lines = []
    for command in tree.walk_commands():
        if isinstance(command, app_commands.Group):
            continue
        options = " ".join(f"<{p.display_name}>" for p in command.parameters)
        lines.append(f"/{command.qualified_name} {options}: {command.description}")
    return "\n".join(lines)
