"""
Helper functions for prompt handling.

Handles manual prompt entry, transient prompt ID management, and prompt object creation.
"""

from typing import Dict, Optional
from datetime import datetime
import structlog
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.table import Table

from src.framework_selector import FrameworkSelector
from src.utils import load_stories

console = Console()
logger = structlog.get_logger()


def get_next_transient_id(prefix: str) -> str:
    """
    Get next available transient prompt ID.

    Scans existing stories to find the highest transient ID number
    for the given prefix and returns the next sequential number.

    Args:
        prefix: "p_manual" or "p_gen"

    Returns:
        Next ID like "p_manual_001" or "p_gen_001"

    Example:
        >>> get_next_transient_id("p_manual")
        "p_manual_001"  # If no manual prompts exist
        >>> get_next_transient_id("p_manual")
        "p_manual_003"  # If p_manual_001 and p_manual_002 exist
    """
    logger.debug("finding_next_transient_id", prefix=prefix)

    # Load stories to check existing transient IDs
    try:
        data = load_stories()
        stories = data.get("stories", [])
    except Exception as e:
        logger.warning(
            "failed_to_load_stories_for_id_check",
            error=str(e),
            fallback="001",
        )
        return f"{prefix}_001"

    # Find existing IDs with this prefix
    existing_nums = []
    for story in stories:
        prompt_id = story.get("prompt_id", "")
        if prompt_id.startswith(prefix):
            # Extract number from p_manual_001 or p_gen_001
            try:
                num_str = prompt_id.split("_")[-1]
                existing_nums.append(int(num_str))
            except (ValueError, IndexError):
                logger.warning(
                    "failed_to_parse_transient_id",
                    prompt_id=prompt_id,
                )
                pass

    # Get next number
    next_num = max(existing_nums, default=0) + 1

    new_id = f"{prefix}_{next_num:03d}"
    logger.info(
        "transient_id_generated",
        prefix=prefix,
        new_id=new_id,
        existing_count=len(existing_nums),
    )

    return new_id


def get_manual_prompt() -> Optional[Dict]:
    """
    Interactive prompt entry from user.

    Guides user through entering a custom story prompt with optional
    category and framework selection. Auto-suggests framework based
    on prompt text.

    Returns:
        Prompt dict with text, category, framework, or None if cancelled

    Example:
        >>> prompt_data = get_manual_prompt()
        Enter your story prompt (2-3 sentences):
        Prompt: My boss took credit for my work...
        >>> print(prompt_data["text"])
        "My boss took credit for my work..."
    """
    console.print("\n[bold cyan]═══════════════════════════════════════[/bold cyan]")
    console.print("[bold cyan]      Manual Prompt Entry[/bold cyan]")
    console.print("[bold cyan]═══════════════════════════════════════[/bold cyan]\n")

    # Get prompt text
    console.print("[yellow]Enter your story prompt:[/yellow]")
    console.print("[dim]  • 2-3 sentences describing the situation[/dim]")
    console.print("[dim]  • Include setup, hint at leverage, tease payoff[/dim]")
    console.print("[dim]  • Example: 'My manager took credit for my project. I've been documenting everything. Today is her review.'[/dim]\n")

    prompt_text = Prompt.ask("[bold]Prompt[/bold]")

    # Validate length
    if not prompt_text or len(prompt_text) < 20:
        console.print("\n[red]✗ Prompt too short. Please enter at least 20 characters.[/red]")
        logger.warning("manual_prompt_too_short", length=len(prompt_text))
        return None

    # Get category (optional)
    console.print("\n[yellow]Category (optional):[/yellow]")
    console.print("[dim]Examples: revenge, workplace_revenge, underdog, betrayal_revenge, comeback[/dim]")
    category = Prompt.ask("[bold]Category[/bold]", default="revenge")

    logger.info(
        "manual_prompt_entered",
        text_length=len(prompt_text),
        category=category,
    )

    # Auto-suggest framework
    console.print("\n[cyan]Analyzing prompt and suggesting framework...[/cyan]")

    selector = FrameworkSelector()
    suggestion = selector.suggest_framework_components(prompt_text, category)

    # Display suggested framework
    console.print("\n[bold green]✓ Framework Auto-Suggested:[/bold green]\n")

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Component", style="yellow")
    table.add_column("Value", style="white")

    framework = suggestion["recommended_framework"]
    table.add_row("Trope Pack", framework["trope_pack"])
    table.add_row("Archetype", framework["archetype"])
    table.add_row("Plot", framework["plot"])
    table.add_row("Structure", framework["structure"])

    console.print(table)

    # Show reasoning
    console.print(f"\n[dim]Reasoning: {suggestion['reasoning']}[/dim]\n")

    # Ask if user wants to use suggested framework
    use_suggested = Confirm.ask(
        "[bold]Use this framework?[/bold]",
        default=True,
    )

    if use_suggested:
        final_framework = framework
        logger.info("manual_prompt_framework_accepted", framework=framework)
    else:
        # Let user pick trope pack manually
        console.print("\n[yellow]Available trope packs:[/yellow]\n")

        all_trope_packs = selector.get_all_trope_packs()
        trope_packs_to_show = all_trope_packs[:15]  # Show first 15

        for i, tp in enumerate(trope_packs_to_show, 1):
            console.print(f"  [cyan]{i:2d}.[/cyan] {tp}")

        if len(all_trope_packs) > 15:
            console.print(f"\n[dim]... and {len(all_trope_packs) - 15} more[/dim]")

        trope_choice = Prompt.ask(
            "\n[bold]Select trope pack number[/bold]",
            default="1",
        )

        try:
            choice_idx = int(trope_choice) - 1
            if 0 <= choice_idx < len(trope_packs_to_show):
                selected_trope = trope_packs_to_show[choice_idx]
                final_framework = selector.get_framework_for_trope(selected_trope)
                logger.info(
                    "manual_prompt_framework_custom",
                    trope_pack=selected_trope,
                )
            else:
                console.print("\n[yellow]⚠ Invalid choice, using auto-suggested framework[/yellow]")
                final_framework = framework
        except (ValueError, IndexError):
            console.print("\n[yellow]⚠ Invalid choice, using auto-suggested framework[/yellow]")
            final_framework = framework

    console.print("\n[bold green]✓ Prompt created successfully![/bold green]\n")

    return {
        "text": prompt_text,
        "category": category,
        "source": "manual_entry",
        "framework": final_framework,
    }


def create_transient_prompt(
    prompt_data: Dict,
    prompt_type: str,  # "manual" or "generated"
) -> Dict:
    """
    Create a transient prompt dict (not saved to prompts.json).

    Generates a transient prompt ID and builds a complete prompt object
    with all necessary fields. Transient prompts are stored in story
    metadata but not in prompts.json.

    Args:
        prompt_data: Dict with text, category, framework
        prompt_type: "manual" or "generated"

    Returns:
        Complete prompt dict with transient ID

    Example:
        >>> prompt_data = {"text": "...", "category": "revenge", "framework": {...}}
        >>> prompt = create_transient_prompt(prompt_data, "manual")
        >>> print(prompt["id"])
        "p_manual_001"
        >>> print(prompt["transient"])
        True
    """
    logger.info(
        "creating_transient_prompt",
        prompt_type=prompt_type,
        category=prompt_data.get("category"),
    )

    # Generate transient ID
    prefix = "p_manual" if prompt_type == "manual" else "p_gen"
    prompt_id = get_next_transient_id(prefix)

    # Build prompt dict (matches prompts.json schema)
    prompt = {
        "id": prompt_id,
        "text": prompt_data["text"],
        "source": prompt_data.get("source", f"{prompt_type}_entry"),
        "url": "",  # No URL for transient prompts
        "category": prompt_data.get("category", "revenge"),
        "trope": prompt_data.get("trope_pack", "Generated"),  # Placeholder or from data
        "framework": prompt_data.get("framework", {}),
        "added_date": datetime.now().isoformat()[:10],  # YYYY-MM-DD
        "used": False,  # Will be set to True after story generation
        "story_ids": [],
        "transient": True,  # Mark as transient (not in prompts.json)
    }

    logger.info(
        "transient_prompt_created",
        prompt_id=prompt_id,
        prompt_type=prompt_type,
        category=prompt["category"],
        transient=True,
    )

    return prompt


def display_prompt_summary(prompt: Dict):
    """
    Display a formatted summary of a prompt.

    Args:
        prompt: Prompt dict to display
    """
    console.print("\n[bold cyan]Prompt Summary:[/bold cyan]\n")

    # Display prompt ID and text
    prompt_id = prompt.get("id", "Unknown")
    is_transient = prompt.get("transient", False)

    if is_transient:
        console.print(f"[yellow]ID:[/yellow] {prompt_id} [dim](transient)[/dim]")
    else:
        console.print(f"[yellow]ID:[/yellow] {prompt_id}")

    console.print(f"[yellow]Category:[/yellow] {prompt.get('category', 'N/A')}")
    console.print(f"[yellow]Source:[/yellow] {prompt.get('source', 'N/A')}\n")

    # Display prompt text
    console.print("[bold]Prompt Text:[/bold]")
    console.print(f"[white]{prompt.get('text', '')}[/white]\n")

    # Display framework if present
    framework = prompt.get("framework")
    if framework:
        console.print("[bold]Framework:[/bold]")
        table = Table(show_header=False, box=None)
        table.add_column("Key", style="dim")
        table.add_column("Value", style="white")

        table.add_row("Trope Pack", framework.get("trope_pack", "N/A"))
        table.add_row("Archetype", framework.get("archetype", "N/A"))
        table.add_row("Plot", framework.get("plot", "N/A"))
        table.add_row("Structure", framework.get("structure", "N/A"))

        console.print(table)
        console.print()
