#!/usr/bin/env python3
"""
Story Narration Reels - CLI

Generate audio stories from prompts for social media reels.
"""

import sys
from typing import Optional

import structlog
import typer
from rich.console import Console
from rich.table import Table

from src import prompt_manager
from src import story_generator as story_gen
from src import voice_selector
from src import narrator
from src.framework_selector import FrameworkSelector
from src.utils import (
    format_prompt_display,
    format_story_display,
    generate_story_id,
    load_stories,
    save_stories,
)

# Initialize
app = typer.Typer(help="Story Narration Reels - Generate audio stories from prompts")
console = Console()
logger = structlog.get_logger()

# Valid tropes (Christopher Booker's 7 archetypes)
VALID_TROPES = [
    "Overcoming the Monster",
    "Rags to Riches",
    "The Quest",
    "Voyage and Return",
    "Comedy",
    "Tragedy",
    "Rebirth",
]


# ============================================================================
# PROMPT COMMANDS
# ============================================================================


@app.command()
def add_prompt(
    text: str = typer.Option(..., "--text", "-t", help="Prompt text"),
    source: str = typer.Option(
        ..., "--source", "-s", help="Source (e.g., r/ProRevenge)"
    ),
    category: str = typer.Option(
        ..., "--category", "-c", help="Category (e.g., revenge, underdog)"
    ),
    trope: str = typer.Option(..., "--trope", help="Christopher Booker archetype"),
    url: Optional[str] = typer.Option(None, "--url", "-u", help="Source URL"),
):
    """Add a new writing prompt."""
    try:
        # Validate trope
        if trope not in VALID_TROPES:
            console.print(f"[red]Error: Invalid trope. Must be one of:[/red]")
            for t in VALID_TROPES:
                console.print(f"  - {t}")
            sys.exit(1)

        # Add prompt
        prompt_id = prompt_manager.add_prompt(
            text=text,
            source=source,
            category=category,
            trope=trope,
            url=url,
        )

        console.print(f"[green]✅ Prompt added: {prompt_id}[/green]")
        console.print(f"📝 Text: {text[:100]}...")
        console.print(f"📍 Source: {source}")
        console.print(f"🎭 Trope: {trope}")

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        logger.exception("add_prompt_error")
        sys.exit(1)


@app.command()
def list_prompts(
    unused: bool = typer.Option(False, "--unused", help="Show only unused prompts"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show full details"),
):
    """List all prompts."""
    try:
        prompts = prompt_manager.list_prompts(unused_only=unused)

        if not prompts:
            console.print("[yellow]No prompts found.[/yellow]")
            return

        if verbose:
            # Detailed view
            for i, prompt in enumerate(prompts):
                if i > 0:
                    console.print("\n" + "-" * 80 + "\n")
                console.print(format_prompt_display(prompt))
        else:
            # Table view
            table = Table(title=f"Prompts ({len(prompts)} total)")
            table.add_column("ID", style="cyan")
            table.add_column("Text", style="white", max_width=50)
            table.add_column("Source", style="blue")
            table.add_column("Category", style="magenta")
            table.add_column("Trope", style="green")
            table.add_column("Used", justify="center")

            for prompt in prompts:
                table.add_row(
                    prompt.get("id"),
                    (
                        prompt.get("text")[:50] + "..."
                        if len(prompt.get("text", "")) > 50
                        else prompt.get("text", "")
                    ),
                    prompt.get("source"),
                    prompt.get("category"),
                    prompt.get("trope"),
                    "✅" if prompt.get("used") else "❌",
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing prompts: {e}[/red]")
        logger.exception("list_prompts_error")
        sys.exit(1)


@app.command()
def view_prompt(prompt_id: str = typer.Argument(..., help="Prompt ID (e.g., p001)")):
    """View details of a specific prompt."""
    try:
        prompt = prompt_manager.get_prompt(prompt_id)

        if not prompt:
            console.print(f"[red]Prompt {prompt_id} not found.[/red]")
            sys.exit(1)

        console.print(format_prompt_display(prompt))

    except Exception as e:
        console.print(f"[red]Error viewing prompt: {e}[/red]")
        logger.exception("view_prompt_error")
        sys.exit(1)


@app.command()
def random_prompt():
    """Get a random unused prompt."""
    try:
        prompt = prompt_manager.get_random_unused_prompt()

        if not prompt:
            console.print("[yellow]No unused prompts available.[/yellow]")
            return

        console.print("[bold]Random Unused Prompt:[/bold]\n")
        console.print(format_prompt_display(prompt))

    except Exception as e:
        console.print(f"[red]Error getting random prompt: {e}[/red]")
        logger.exception("random_prompt_error")
        sys.exit(1)


@app.command()
def delete_prompt(
    prompt_id: str = typer.Argument(..., help="Prompt ID to delete"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
):
    """Delete a prompt (only if unused)."""
    try:
        prompt = prompt_manager.get_prompt(prompt_id)
        if not prompt:
            console.print(f"[red]Prompt {prompt_id} not found.[/red]")
            sys.exit(1)

        # Confirm
        if not force:
            console.print(format_prompt_display(prompt))
            confirm = typer.confirm(f"\nAre you sure you want to delete {prompt_id}?")
            if not confirm:
                console.print("Cancelled.")
                return

        # Delete
        prompt_manager.delete_prompt(prompt_id)
        console.print(f"[green]✅ Prompt {prompt_id} deleted.[/green]")

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        logger.exception("delete_prompt_error")
        sys.exit(1)


# ============================================================================
# FRAMEWORK COMMANDS
# ============================================================================


@app.command()
def suggest_framework(prompt_id: str = typer.Argument(..., help="Prompt ID")):
    """Suggest framework components for a prompt."""
    try:
        # Get prompt
        prompt = prompt_manager.get_prompt(prompt_id)
        if not prompt:
            console.print(f"[red]Prompt {prompt_id} not found.[/red]")
            sys.exit(1)

        prompt_text = prompt.get("text")
        category = prompt.get("category", "revenge")

        console.print(f"[bold]Framework Suggestions for {prompt_id}[/bold]\n")
        console.print(f"📝 Prompt: {prompt_text[:100]}...")
        console.print(f"📂 Category: {category}\n")

        # Get suggestions
        selector = FrameworkSelector()
        suggestion = selector.suggest_framework_components(prompt_text, category)

        # Display trope suggestions
        console.print("[bold cyan]🎭 Recommended Trope Packs:[/bold cyan]")
        for i, (trope_name, score) in enumerate(suggestion["trope_suggestions"], 1):
            confidence = "high" if score >= 0.8 else "medium" if score >= 0.6 else "low"
            console.print(
                f"  {i}. {trope_name} (confidence: {score:.1%} - {confidence})"
            )

        console.print()

        # Display recommended framework
        framework = suggestion["recommended_framework"]
        console.print("[bold green]✨ Recommended Framework:[/bold green]")
        console.print(f"  🎭 Trope Pack: {framework['trope_pack']}")
        console.print(f"  👤 Archetype: {framework['archetype']}")
        console.print(f"  📖 Plot: {framework['plot']}")
        console.print(f"  ⚡ Structure: {framework['structure']}")
        console.print(f"  📍 Required Beats: {', '.join(framework['required_beats'])}")

        console.print()

        # Display reasoning
        console.print("[bold]💡 Why This Works:[/bold]")
        reasoning_lines = suggestion["reasoning"].split("\n")
        for line in reasoning_lines:
            if line.strip():
                console.print(f"  {line}")

        console.print()
        console.print(
            "[dim]Use this framework with: generate-story --prompt-id "
            + prompt_id
            + "[/dim]"
        )

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("suggest_framework_error")
        sys.exit(1)


@app.command()
def list_frameworks():
    """List all available framework components."""
    try:
        selector = FrameworkSelector()

        # Archetypes
        console.print("[bold cyan]👤 Available Archetypes (12):[/bold cyan]")
        for archetype in selector.get_all_archetypes():
            arch_data = selector.archetypes[archetype]
            console.print(f"  • {archetype}: {arch_data['desire']}")
        console.print()

        # Plots
        console.print("[bold green]📖 Available Plots (7):[/bold green]")
        for plot in selector.get_all_plots():
            plot_data = selector.plots[plot]
            console.print(f"  • {plot}: {plot_data['description']}")
        console.print()

        # Structures
        console.print("[bold magenta]⚡ Available Structures (4):[/bold magenta]")
        for structure in selector.get_all_structures():
            struct_data = selector.structures[structure]
            console.print(f"  • {structure}: {struct_data['description']}")
        console.print()

        # Trope Packs
        console.print(
            f"[bold yellow]🎭 Available Trope Packs ({len(selector.get_all_trope_packs())}):[/bold yellow]"
        )
        for trope_pack in selector.get_all_trope_packs():
            console.print(f"  • {trope_pack}")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("list_frameworks_error")
        sys.exit(1)


# ============================================================================
# STORY COMMANDS
# ============================================================================


@app.command()
def generate_story(
    # Mutually exclusive prompt selection modes
    prompt_id: Optional[str] = typer.Option(
        None, "--prompt-id", help="Specific prompt ID (e.g., p001)"
    ),
    random: bool = typer.Option(False, "--random", "-r", help="Random unused prompt"),
    manual: bool = typer.Option(
        False, "--manual", "-m", help="Manual prompt entry (interactive)"
    ),
    generate_prompt: bool = typer.Option(
        False, "--generate-prompt", "-g", help="AI-generate prompt"
    ),
    # Other options
    max_retries: Optional[int] = typer.Option(
        None, "--max-retries", help="Override max retries (default 5)"
    ),
    skip_validation: bool = typer.Option(
        False, "--skip-validation", help="Skip auto-validation loop (old behavior)"
    ),
    regenerate: bool = typer.Option(
        False, "--regenerate", help="Regenerate if story exists"
    ),
    # Quality thresholds (optional overrides)
    min_quality: Optional[float] = typer.Option(
        None, "--min-quality", help="Minimum overall quality (default 0.90)"
    ),
    min_compliance: Optional[float] = typer.Option(
        None, "--min-compliance", help="Minimum compliance score (default 0.75)"
    ),
    min_tone: Optional[float] = typer.Option(
        None, "--min-tone", help="Minimum tone preservation (default 0.70)"
    ),
    min_punch: Optional[float] = typer.Option(
        None, "--min-punch", help="Minimum narrative punch (default 0.85)"
    ),
):
    """Generate a story with flexible prompt selection."""
    try:
        # ========================================================================
        # MODE SELECTION AND VALIDATION
        # ========================================================================

        # Import prompt helpers
        from src.prompt_helpers import (
            get_manual_prompt,
            create_transient_prompt,
            display_prompt_summary,
        )
        from src.prompt_generator import generate_ai_prompt
        import random as rand

        # Validate mutually exclusive modes
        modes = [prompt_id is not None, random, manual, generate_prompt]
        if sum(modes) > 1:
            console.print("[red]✗ Error: Only one prompt selection mode allowed[/red]")
            console.print("\nChoose ONE of:")
            console.print("  --prompt-id p001        Use specific prompt")
            console.print("  --random / -r           Random unused prompt")
            console.print("  --manual / -m           Enter prompt interactively")
            console.print("  --generate-prompt / -g  AI-generate prompt")
            sys.exit(1)

        if sum(modes) == 0:
            console.print("[red]✗ Error: Must specify a prompt selection mode[/red]")
            console.print("\nOptions:")
            console.print("  --prompt-id p001        Use specific prompt")
            console.print("  --random / -r           Random unused prompt")
            console.print("  --manual / -m           Enter prompt interactively")
            console.print("  --generate-prompt / -g  AI-generate prompt")
            sys.exit(1)

        # ========================================================================
        # QUALITY THRESHOLD OVERRIDES (if provided)
        # ========================================================================
        from src.config import settings

        # Apply CLI overrides to settings (temporary for this run)
        if min_quality is not None:
            settings.min_overall_quality = min_quality
            logger.info(
                "quality_threshold_override",
                metric="overall_quality",
                value=min_quality,
            )

        if min_compliance is not None:
            settings.min_compliance_score = min_compliance
            logger.info(
                "quality_threshold_override",
                metric="compliance_score",
                value=min_compliance,
            )

        if min_tone is not None:
            settings.min_tone_preservation = min_tone
            logger.info(
                "quality_threshold_override", metric="tone_preservation", value=min_tone
            )

        if min_punch is not None:
            settings.min_narrative_punch = min_punch
            logger.info(
                "quality_threshold_override", metric="narrative_punch", value=min_punch
            )

        # ========================================================================
        # MODE 1: RANDOM SELECTION
        # ========================================================================

        if random:
            console.print("[cyan]🎲 Selecting random prompt...[/cyan]")

            # Try to get unused prompt first
            unused_prompts = prompt_manager.list_prompts(unused_only=True)

            if unused_prompts:
                prompt = rand.choice(unused_prompts)
                console.print(
                    f"[green]✓ Selected unused prompt: {prompt['id']}[/green]"
                )
            else:
                # No unused prompts, select from all
                console.print(
                    "[yellow]⚠ No unused prompts available. Selecting from all prompts...[/yellow]"
                )
                all_prompts = prompt_manager.list_prompts(unused_only=False)

                if not all_prompts:
                    console.print(
                        "[red]✗ No prompts available! Add prompts first.[/red]"
                    )
                    sys.exit(1)

                prompt = rand.choice(all_prompts)
                console.print(f"[green]✓ Selected: {prompt['id']}[/green]")

            console.print(f"📝 {prompt['text'][:100]}...\n")

        # ========================================================================
        # MODE 2: MANUAL ENTRY
        # ========================================================================

        elif manual:
            prompt_data = get_manual_prompt()

            if not prompt_data:
                console.print("[red]✗ Prompt entry cancelled[/red]")
                sys.exit(1)

            # Create transient prompt
            prompt = create_transient_prompt(prompt_data, "manual")
            console.print(f"[green]✓ Transient prompt created: {prompt['id']}[/green]")

            # Display summary
            display_prompt_summary(prompt)

        # ========================================================================
        # MODE 3: AI-GENERATED
        # ========================================================================

        elif generate_prompt:
            console.print("[cyan]🤖 Generating prompt with AI...[/cyan]\n")

            try:
                prompt_data = generate_ai_prompt()
                prompt = create_transient_prompt(prompt_data, "generated")

                console.print(f"[green]✓ AI prompt generated: {prompt['id']}[/green]")
                console.print(f"📝 {prompt['text']}\n")

                # Display summary
                display_prompt_summary(prompt)

            except Exception as e:
                console.print(f"[red]✗ AI prompt generation failed: {e}[/red]")
                console.print(
                    "[yellow]Make sure OPENAI_API_KEY is set in .env file[/yellow]"
                )
                sys.exit(1)

        # ========================================================================
        # MODE 4: EXPLICIT ID (existing behavior)
        # ========================================================================

        else:
            # Get prompt by ID
            prompt = prompt_manager.get_prompt(prompt_id)
            if not prompt:
                console.print(f"[red]Prompt {prompt_id} not found.[/red]")
                sys.exit(1)

        # Use framework from prompt if available
        framework = prompt.get("framework")
        is_transient = prompt.get("transient", False)

        # Display info
        if skip_validation:
            console.print(
                f"[cyan]🎬 Generating story from prompt {prompt['id']} (no auto-validation)...[/cyan]"
            )
        else:
            console.print(
                f"[cyan]🔄 Generating story from prompt {prompt['id']} with auto-validation...[/cyan]"
            )

        if is_transient:
            console.print(
                f"[dim]Prompt source: {prompt.get('source', 'transient')} (transient - not saved to prompts.json)[/dim]"
            )

        console.print(f"📝 Prompt: {prompt.get('text')[:100]}...")
        console.print(f"🎭 Trope: {prompt.get('trope')}")

        if framework:
            console.print(f"\n[dim]Using framework:[/dim]")
            console.print(f"[dim]  Trope Pack: {framework.get('trope_pack')}[/dim]")
            console.print(f"[dim]  Archetype: {framework.get('archetype')}[/dim]")
            console.print(f"[dim]  Plot: {framework.get('plot')}[/dim]")
            console.print(f"[dim]  Structure: {framework.get('structure')}[/dim]")

        # Generate story
        if skip_validation:
            # Old behavior: direct generation without retry loop
            console.print(
                "\n[dim]Using direct generation (backward compatibility mode)[/dim]\n"
            )
            story_data = story_gen.generate_story(prompt, framework=framework)
        else:
            # New behavior: use LangGraph workflow with retry loop
            from src.story_graph import generate_story_with_graph

            console.print(
                "\n[bold green]Running self-correcting generation workflow...[/bold green]\n"
            )

            with console.status("[bold cyan]Generating story...") as status:
                story_data = generate_story_with_graph(
                    prompt_data=prompt,
                    framework=framework,
                    max_retries=max_retries,
                )

            # Show retry summary if retries were used
            retry_count = story_data.get("retry_count", 0)
            if retry_count > 0:
                total_versions = story_data.get("total_versions", retry_count + 1)
                best_version = story_data.get("best_version_used", total_versions - 1)
                console.print(
                    f"\n[yellow]ℹ️ Story required {retry_count} regeneration(s)[/yellow]"
                )
                console.print(
                    f"[dim]Generated {total_versions} versions, using version {best_version + 1} (best quality)[/dim]\n"
                )

        # Load existing stories
        data = load_stories()
        stories = data.get("stories", [])

        # Generate story ID
        story_id = generate_story_id(stories)
        story_data["id"] = story_id

        # For transient prompts, store full prompt data in story metadata
        if is_transient:
            story_data["prompt_source"] = prompt.get(
                "source", "transient"
            )  # "manual_entry" or "ai_generated"
            story_data["prompt_data"] = {
                "text": prompt.get("text"),
                "category": prompt.get("category"),
                "source": prompt.get("source"),
                "added_date": prompt.get("added_date"),
                "framework": prompt.get("framework"),
            }
            logger.info(
                "transient_prompt_stored_in_story",
                story_id=story_id,
                prompt_id=prompt["id"],
                source=prompt.get("source"),
            )
        else:
            story_data["prompt_source"] = "file"  # From prompts.json

        # Add to list
        stories.append(story_data)
        data["stories"] = stories

        # Save
        save_stories(data)

        # Mark prompt as used (only for non-transient prompts)
        if not is_transient:
            prompt_manager.mark_prompt_used(prompt["id"], story_id)
        else:
            logger.info(
                "transient_prompt_not_marked_used",
                prompt_id=prompt["id"],
                reason="transient prompts not saved to prompts.json",
            )

        # Display summary
        console.print(f"\n[green]✅ Story generated: {story_id}[/green]")
        console.print(f"📖 Title: {story_data.get('title')}")
        console.print(f"📊 Word count: {story_data.get('word_count')}")
        console.print(
            f"🎭 Trope Pack: {story_data.get('framework', {}).get('trope_pack', 'N/A')}"
        )
        console.print(f"🗣️ Perspective: {story_data.get('perspective')}")

        # Quality metrics (from graph workflow)
        quality_metrics = story_data.get("quality_metrics")
        if quality_metrics and not skip_validation:
            console.print("\n[bold cyan]Quality Metrics:[/bold cyan]")
            console.print(
                f"  Overall Quality: {quality_metrics['overall_quality']:.1%}"
            )
            console.print(f"  Compliance: {quality_metrics['compliance_score']:.1%}")
            console.print(
                f"  Tone Preservation: {quality_metrics['tone_preservation_score']:.1%}"
            )
            console.print(
                f"  Narrative Punch: {quality_metrics['narrative_punch_score']:.1%}"
            )

        # Compliance score (backward compatibility)
        compliance = story_data.get("compliance")
        if compliance:
            score = compliance.get("compliance_score", 0.0)
            passed = compliance.get("passed", False)
            status = "✅ PASSED" if passed else "⚠️ NEEDS REVIEW"
            score_color = "green" if passed else "yellow"

            if skip_validation:
                # Show compliance score prominently in skip mode
                console.print(
                    f"📋 Compliance: [{score_color}]{score:.1%} {status}[/{score_color}]"
                )

            if not passed and compliance.get("issues"):
                console.print(f"\n[yellow]⚠️ Issues found:[/yellow]")
                for issue in compliance["issues"][:3]:  # Show first 3 issues
                    console.print(f"  • {issue}")

        # Preview
        preview = (
            story_data.get("text")[:200] + "..."
            if len(story_data.get("text", "")) > 200
            else story_data.get("text", "")
        )
        console.print(f"\n[bold]Preview:[/bold]\n{preview}")

        console.print(f"\n[dim]Story saved to: data/stories.json[/dim]")

        if compliance and not passed:
            console.print(
                f"\n[dim]Tip: Run 'validate-story {story_id}' for detailed compliance report[/dim]"
            )

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        console.print("[yellow]Make sure OPENAI_API_KEY is set in .env file[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        logger.exception("generate_story_error")
        sys.exit(1)


@app.command()
def list_stories(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show full details"),
):
    """List all generated stories."""
    try:
        data = load_stories()
        stories = data.get("stories", [])

        if not stories:
            console.print("[yellow]No stories generated yet.[/yellow]")
            console.print(
                "Use: [cyan]python main.py generate-story --prompt-id p001[/cyan]"
            )
            return

        if verbose:
            # Detailed view
            for i, story in enumerate(stories):
                if i > 0:
                    console.print("\n" + "-" * 80 + "\n")
                console.print(format_story_display(story))
        else:
            # Table view
            table = Table(title=f"Stories ({len(stories)} total)")
            table.add_column("ID", style="cyan")
            table.add_column("Title", style="white")
            table.add_column("Prompt", style="blue")
            table.add_column("Words", justify="right", style="magenta")
            table.add_column("Audio", justify="center")

            for story in stories:
                table.add_row(
                    story.get("id"),
                    (
                        story.get("title")[:30] + "..."
                        if len(story.get("title", "")) > 30
                        else story.get("title", "")
                    ),
                    story.get("prompt_id"),
                    str(story.get("word_count")),
                    "✅" if story.get("audio_file") else "❌",
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing stories: {e}[/red]")
        logger.exception("list_stories_error")
        sys.exit(1)


@app.command()
def view_story(story_id: str = typer.Argument(..., help="Story ID")):
    """View a generated story."""
    try:
        data = load_stories()
        stories = data.get("stories", [])

        # Find story
        story = None
        for s in stories:
            if s.get("id") == story_id:
                story = s
                break

        if not story:
            console.print(f"[red]Story {story_id} not found.[/red]")
            sys.exit(1)

        console.print(format_story_display(story))

    except Exception as e:
        console.print(f"[red]Error viewing story: {e}[/red]")
        logger.exception("view_story_error")
        sys.exit(1)


@app.command()
def validate_story(story_id: str = typer.Argument(..., help="Story ID")):
    """Validate story compliance with framework requirements."""
    try:
        data = load_stories()
        stories = data.get("stories", [])

        # Find story
        story = None
        for s in stories:
            if s.get("id") == story_id:
                story = s
                break

        if not story:
            console.print(f"[red]Story {story_id} not found.[/red]")
            sys.exit(1)

        console.print(f"[bold]Compliance Report for {story_id}[/bold]\n")
        console.print(f"📖 Title: {story.get('title')}")
        console.print(f"📊 Word count: {story.get('word_count')}")

        # Framework info
        framework = story.get("framework", {})
        if framework:
            console.print(f"\n[bold cyan]Framework Used:[/bold cyan]")
            console.print(f"  🎭 Trope Pack: {framework.get('trope_pack', 'N/A')}")
            console.print(f"  👤 Archetype: {framework.get('archetype', 'N/A')}")
            console.print(f"  📖 Plot: {framework.get('plot', 'N/A')}")
            console.print(f"  ⚡ Structure: {framework.get('structure', 'N/A')}")

        # Compliance data
        compliance = story.get("compliance")
        if not compliance:
            console.print(
                f"\n[yellow]No compliance data available for this story.[/yellow]"
            )
            console.print("[dim]Regenerate the story to get compliance metrics.[/dim]")
            sys.exit(0)

        score = compliance.get("compliance_score", 0.0)
        passed = compliance.get("passed", False)
        checks = compliance.get("checks", {})
        issues = compliance.get("issues", [])

        # Overall score
        console.print(f"\n[bold]📋 Overall Compliance Score:[/bold]")
        status_color = "green" if passed else "yellow" if score >= 0.6 else "red"
        status_text = (
            "✅ PASSED" if passed else "⚠️ NEEDS REVIEW" if score >= 0.6 else "❌ FAILED"
        )
        console.print(f"  [{status_color}]{score:.1%} {status_text}[/{status_color}]")

        # Individual checks
        console.print(f"\n[bold]✓ Individual Checks:[/bold]")
        for check_name, check_passed in checks.items():
            check_icon = "✅" if check_passed else "❌"
            check_color = "green" if check_passed else "red"
            check_label = check_name.replace("_", " ").title()
            console.print(
                f"  [{check_color}]{check_icon} {check_label}[/{check_color}]"
            )

        # Issues
        if issues:
            console.print(
                f"\n[bold yellow]⚠️ Issues Found ({len(issues)}):[/bold yellow]"
            )
            for i, issue in enumerate(issues, 1):
                console.print(f"  {i}. {issue}")
        else:
            console.print(
                f"\n[green]✨ No issues found! Story meets all requirements.[/green]"
            )

        # Recommendations
        if not passed:
            console.print(f"\n[bold]💡 Recommendations:[/bold]")
            if not checks.get("word_count_range"):
                console.print(
                    "  • Tighten story length to 360-500 words to keep audio under 3 minutes"
                )
            if not checks.get("dialogue_present"):
                console.print(
                    "  • Add more dialogue (2-4 short lines) to make story more engaging"
                )
            if not checks.get("archetype_presence"):
                console.print(
                    "  • Strengthen archetype representation with internal monologue"
                )
            if not checks.get("first_person"):
                console.print(
                    "  • Convert to first-person perspective for better relatability"
                )
            if not checks.get("no_banned_phrases"):
                console.print(
                    "  • Remove phrases like 'Let's call her X' - use roles instead"
                )

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("validate_story_error")
        sys.exit(1)


# ============================================================================
# AUDIO COMMANDS
# ============================================================================


@app.command()
def preview_ssml(
    story_id: str = typer.Argument(..., help="Story ID to preview"),
):
    """Preview SSML markup for a story (without generating audio)."""
    try:
        # Load stories
        data = load_stories()
        stories = data.get("stories", [])

        # Find story
        story = None
        for s in stories:
            if s.get("id") == story_id:
                story = s
                break

        if not story:
            console.print(f"[red]Story {story_id} not found.[/red]")
            sys.exit(1)

        console.print(f"[cyan]📄 SSML Preview for {story_id}[/cyan]")
        console.print(f"[dim]Title: {story.get('title')}[/dim]\n")

        # Process to SSML
        from src.ssml_processor import SSMLProcessor
        from rich.syntax import Syntax

        processor = SSMLProcessor()
        story_text = story.get("text", "")
        framework = story.get("framework")

        # Get voice_id (use stored voice or auto-select)
        voice_id = story.get("voice_id")
        if not voice_id:
            # Auto-select voice for preview
            voice_profile, voice_id = voice_selector.select_voice_profile(story_text)
            console.print(
                f"[dim]Using voice for preview: {voice_profile} ({voice_id})[/dim]\n"
            )

        console.print("[yellow]Processing story to SSML...[/yellow]\n")

        ssml = processor.process_story_to_ssml(
            story_text, voice_id, framework=framework
        )

        # Validate
        is_valid, error_msg = processor.validate_ssml(ssml)
        if is_valid:
            console.print("[green]✓ SSML validation passed[/green]\n")
        else:
            console.print(f"[red]✗ SSML validation failed: {error_msg}[/red]\n")

        # Display SSML with syntax highlighting
        console.print("[bold]SSML Markup:[/bold]")
        console.print(Syntax(ssml, "xml", theme="monokai", line_numbers=True))

        console.print(f"\n[dim]Length: {len(ssml)} characters[/dim]")
        console.print(
            f"[dim]Use 'narrate --story-id {story_id}' to generate audio with this SSML[/dim]"
        )

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.exception("preview_ssml_error")
        sys.exit(1)


@app.command()
def narrate(
    story_id: str = typer.Option(..., "--story-id", help="Story ID to narrate"),
    voice: Optional[str] = typer.Option(
        None, "--voice", help="Manual voice override (e.g., american_male_young)"
    ),
    no_ssml: bool = typer.Option(
        False, "--no-ssml", help="Disable SSML markup (use plain text)"
    ),
):
    """Generate audio narration from a story."""
    try:
        # Load stories
        data = load_stories()
        stories = data.get("stories", [])

        # Find story
        story = None
        story_index = None
        for i, s in enumerate(stories):
            if s.get("id") == story_id:
                story = s
                story_index = i
                break

        if not story:
            console.print(f"[red]Story {story_id} not found.[/red]")
            sys.exit(1)

        # Check if already has audio
        if story.get("audio_file") and not voice:
            console.print(
                f"[yellow]Story {story_id} already has audio: {story.get('audio_file')}[/yellow]"
            )
            regenerate = typer.confirm("Regenerate audio?")
            if not regenerate:
                console.print("Cancelled.")
                return

        console.print(f"[cyan]🎙️ Generating audio for story {story_id}...[/cyan]")
        console.print(f"📖 Title: {story.get('title')}")

        # Select voice
        story_text = story.get("text")
        if voice:
            # Manual override
            voice_profile, voice_id = voice_selector.select_voice_profile(
                story_text, manual_override=voice
            )
            console.print(f"🗣️ Voice (manual): {voice_profile} ({voice_id})")
        else:
            # Auto-select
            voice_profile, voice_id = voice_selector.select_voice_profile(story_text)
            console.print(f"🗣️ Voice (auto-selected): {voice_profile} ({voice_id})")

            # Show suggestions
            suggestions = voice_selector.get_voice_suggestions(story_text, top_n=3)
            console.print("\n[dim]Other voice options:[/dim]")
            for i, suggestion in enumerate(suggestions, 1):
                console.print(
                    f"  {i}. {suggestion['profile']}: {suggestion['description']} "
                    f"(score: {suggestion['score']}) - {suggestion['reasoning']}"
                )
            console.print()

        # Generate audio (with or without SSML)
        use_ssml = not no_ssml
        console.print("⏳ Connecting to Azure TTS...")
        if use_ssml:
            console.print(
                "[dim]Using SSML markup for expressiveness (1.10x pace, emphasis)[/dim]"
            )
        else:
            console.print("[dim]Using plain text (no SSML)[/dim]")

        audio_result = narrator.generate_audio(
            story_id=story_id,
            story_text=story_text,
            voice_id=voice_id,
            use_ssml=use_ssml,
            framework=story.get("framework"),
        )

        # Update story metadata
        story["voice_profile"] = voice_profile
        story["voice_id"] = voice_id
        story["audio_file"] = audio_result["audio_file"]
        story["audio_duration_sec"] = audio_result["duration_sec"]
        story["used_ssml"] = audio_result.get("used_ssml", False)

        # Save updated data
        stories[story_index] = story
        data["stories"] = stories
        save_stories(data)

        # Display success
        console.print(f"\n[green]✅ Audio generated successfully![/green]")
        console.print(f"💾 File: {audio_result['audio_file']}")
        console.print(
            f"⏱️ Duration: {audio_result['duration_sec']} seconds (~{audio_result['duration_sec']//60}:{audio_result['duration_sec']%60:02d})"
        )
        console.print(f"🎭 Voice: {voice_profile}")

        # Show SSML status
        if audio_result.get("used_ssml"):
            console.print(
                "[dim]✓ Generated with SSML (1.10x pace, emphasis, pauses)[/dim]"
            )
        else:
            console.print("[dim]Generated with plain text (no SSML)[/dim]")

        console.print(f"\n[dim]Story metadata updated in data/stories.json[/dim]")

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        console.print(
            "[yellow]Make sure VOICE_LIVE_ENDPOINT and VOICE_LIVE_API_KEY are set in .env file[/yellow]"
        )
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        logger.exception("narrate_error")
        sys.exit(1)


@app.command()
def list_audio():
    """List all generated audio files."""
    try:
        data = load_stories()
        stories = data.get("stories", [])

        # Filter stories with audio
        stories_with_audio = [s for s in stories if s.get("audio_file")]

        if not stories_with_audio:
            console.print("[yellow]No audio files generated yet.[/yellow]")
            console.print("Use: [cyan]python main.py narrate --story-id s001[/cyan]")
            return

        # Table view
        table = Table(title=f"Generated Audio Files ({len(stories_with_audio)} total)")
        table.add_column("Story ID", style="cyan")
        table.add_column("Title", style="white")
        table.add_column("Voice", style="magenta")
        table.add_column("Duration", justify="right", style="green")
        table.add_column("File", style="dim")

        for story in stories_with_audio:
            duration = story.get("audio_duration_sec", 0)
            duration_str = f"{duration//60}:{duration%60:02d}"

            table.add_row(
                story.get("id"),
                (
                    story.get("title")[:30] + "..."
                    if len(story.get("title", "")) > 30
                    else story.get("title", "")
                ),
                story.get("voice_profile", "unknown"),
                duration_str,
                story.get("audio_file", "").split("/")[-1],  # Just filename
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing audio: {e}[/red]")
        logger.exception("list_audio_error")
        sys.exit(1)


# ============================================================================
# UTILITY COMMANDS
# ============================================================================


@app.command()
def info():
    """Show project information."""
    console.print("[bold]Story Narration Reels - MVP[/bold]")
    console.print("Version: 0.2.0")
    console.print("\nPhase 1: ✅ Prompt Management")
    console.print("Phase 2: ✅ Story Generation (Enhanced)")
    console.print("  • Framework synthesis (12 Archetypes, 7 Plots, 4 Structures)")
    console.print("  • 30 pre-configured Trope Packs")
    console.print("  • Master Story Prompt with compliance validation")
    console.print("Phase 3: ✅ Audio Generation")
    console.print("\n[green]✨ Phase A Enhancement Complete![/green]")
    console.print("[dim]Next: Phase B (SSML Audio Enhancement)[/dim]")


if __name__ == "__main__":
    app()
