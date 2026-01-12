"""
Framework Selector - Maps prompts to optimal Archetype/Plot/Structure combinations.

Uses the Narrative Frameworks database (infobase.md) to suggest framework components
based on prompt content, category, and trope pack.
"""

from typing import Dict, List, Tuple, Optional
from pathlib import Path
import json

# === FRAMEWORK DEFINITIONS ===

ARCHETYPES = {
    "The Innocent": {
        "desire": "paradise through purity and obedience",
        "fear": "doing wrong",
        "keywords": ["faith", "hope", "pure", "right thing", "moral"],
    },
    "The Everyman": {
        "desire": "belonging and connection",
        "fear": "being left out",
        "keywords": ["relatable", "ordinary", "common", "everyone", "belong"],
    },
    "The Hero": {
        "desire": "prove worth through courageous action",
        "fear": "weakness or failure",
        "keywords": ["courage", "overcome", "master", "strength", "brave"],
    },
    "The Caregiver": {
        "desire": "protect and care for others",
        "fear": "selfishness or ingratitude",
        "keywords": ["protect", "care", "help", "compassion", "family"],
    },
    "The Explorer": {
        "desire": "freedom and authenticity",
        "fear": "conformity or being trapped",
        "keywords": ["freedom", "escape", "discover", "authentic", "journey"],
    },
    "The Rebel": {
        "desire": "revolution and liberation",
        "fear": "powerlessness",
        "keywords": ["disrupt", "change", "rebel", "fight", "revolution"],
    },
    "The Lover": {
        "desire": "intimacy and sensory pleasure",
        "fear": "being alone",
        "keywords": ["passion", "intimacy", "relationship", "love", "connection"],
    },
    "The Creator": {
        "desire": "realize a vision",
        "fear": "mediocrity",
        "keywords": ["create", "innovate", "vision", "artistic", "build"],
    },
    "The Jester": {
        "desire": "live in the moment with joy",
        "fear": "being boring",
        "keywords": ["humor", "joy", "fun", "lighten", "play"],
    },
    "The Sage": {
        "desire": "truth and understanding",
        "fear": "ignorance or deception",
        "keywords": ["truth", "knowledge", "analyze", "wisdom", "understand"],
    },
    "The Magician": {
        "desire": "transformation",
        "fear": "unintended consequences",
        "keywords": ["transform", "manifest", "power", "change", "magic"],
    },
    "The Ruler": {
        "desire": "control and order",
        "fear": "chaos or being overthrown",
        "keywords": ["control", "order", "leadership", "structure", "power"],
    },
}

PLOTS = {
    "Overcoming the Monster": {
        "description": "Battle a deadly external force",
        "keywords": ["threat", "enemy", "villain", "battle", "confront", "defeat"],
    },
    "Rags to Riches": {
        "description": "Rise from humble beginnings to success",
        "keywords": ["rise", "success", "wealth", "poor", "rich", "underestimated"],
    },
    "The Quest": {
        "description": "Journey to retrieve an object or achieve a goal",
        "keywords": ["journey", "goal", "retrieve", "search", "find", "quest"],
    },
    "Voyage and Return": {
        "description": "Travel to strange land and return changed",
        "keywords": ["travel", "strange", "learn", "return", "changed", "experience"],
    },
    "Comedy": {
        "description": "Confusion resolves in clarity and connection",
        "keywords": ["confusion", "misunderstanding", "lighthearted", "resolve", "funny"],
    },
    "Tragedy": {
        "description": "Downward spiral due to fatal flaw",
        "keywords": ["downfall", "flaw", "mistake", "spiral", "pity", "loss"],
    },
    "Rebirth": {
        "description": "Fall under dark spell and redeem self",
        "keywords": ["trapped", "curse", "redemption", "break free", "transform", "escape"],
    },
}

STRUCTURES = {
    "The Snowball (Escalation)": {
        "description": "Minor annoyance escalates rapidly into crisis",
        "keywords": ["escalate", "chain reaction", "small", "big", "rapid"],
    },
    "The Anecdote (Reflection)": {
        "description": "Action beats followed by universal truth",
        "keywords": ["then", "realize", "truth", "reflection", "lesson"],
    },
    "The Cold Open (In Media Res)": {
        "description": "Start at climax, rewind to explain, conclude with fallout",
        "keywords": ["climax", "hook", "flashback", "rewind", "dramatic"],
    },
    "Kishōtenketsu (The Twist)": {
        "description": "Setting → Expansion → Twist → Reaction",
        "keywords": ["twist", "unexpected", "recontextualize", "surprise"],
    },
}

# === TROPE PACK MAPPINGS ===
# Pre-configured optimal combinations for specific scenarios

TROPE_PACKS = {
    "Dignified Karma": {
        "archetypes": ["The Everyman", "The Ruler", "The Hero", "The Sage"],
        "plots": ["Overcoming the Monster", "Rebirth", "Rags to Riches"],
        "structures": ["The Cold Open (In Media Res)", "The Snowball (Escalation)"],
        "required_beats": ["Wrong", "Restraint", "Leverage", "Flip", "Clean Finish"],
        "wounds": ["cheating", "scapegoating", "classist disrespect", "sabotage", "fraud"],
    },
    "Receipt Drop": {
        "archetypes": ["The Sage", "The Ruler"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Anecdote (Reflection)", "The Cold Open (In Media Res)"],
        "required_beats": ["Claim/accusation", "silent collection", "clean reveal", "consequence"],
        "wounds": ["fake blame", "rumor", "misattribution", "edited chat"],
    },
    "Credit Thief Reversal": {
        "archetypes": ["The Ruler", "The Sage", "The Hero"],
        "plots": ["Overcoming the Monster", "Rags to Riches"],
        "structures": ["The Cold Open (In Media Res)"],
        "required_beats": ["Theft", "restraint", "stakeholder alignment", "attribution moment", "exit stronger"],
        "wounds": ["manager/peer takes credit"],
    },
    "Scapegoat Flip": {
        "archetypes": ["The Sage", "The Hero"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Cold Open (In Media Res)"],
        "required_beats": ["Crisis", "blame", "calm investigation", "timeline reveal", "consequence"],
        "wounds": ["prod incident", "project failure blame"],
    },
    "Gaslight Exit": {
        "archetypes": ["The Lover", "The Ruler"],
        "plots": ["Rebirth"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["Doubt planted", "pattern recognition", "boundary plan", "decisive exit"],
        "wounds": ["emotional cheating", "gaslighting", "control"],
    },
    "Quiet Breakup With Receipts": {
        "archetypes": ["The Ruler", "The Caregiver"],
        "plots": ["Rebirth"],
        "structures": ["The Cold Open (In Media Res)", "The Anecdote (Reflection)"],
        "required_beats": ["discovery", "restraint", "secure self", "clean confrontation", "new normal"],
        "wounds": ["infidelity", "hidden online life"],
    },
    "Secret Come-Up": {
        "archetypes": ["The Everyman", "The Hero"],
        "plots": ["Rags to Riches"],
        "structures": ["The Snowball (Escalation)"],
        "required_beats": ["disrespect", "silent grind", "reveal via reality", "dignified response"],
        "wounds": ["classism", "you'll never make it"],
    },
    "Secret Rich / Hidden Power": {
        "archetypes": ["The Ruler", "The Everyman"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Snowball (Escalation)"],
        "required_beats": ["dismissal", "polite persistence", "system-level reveal", "policy consequence"],
        "wounds": ["store/club/hotel disrespect"],
    },
    "Public Mask Slip": {
        "archetypes": ["The Jester", "The Sage", "The Ruler"],
        "plots": ["Overcoming the Monster"],
        "structures": ["Kishōtenketsu (The Twist)", "The Cold Open (In Media Res)"],
        "required_beats": ["provocation", "restraint", "small nudge", "their overreaction", "fallout"],
        "wounds": ["bully", "manipulator", "loud colleague"],
    },
    "The Calm No": {
        "archetypes": ["The Ruler", "The Innocent"],
        "plots": ["Rebirth"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["demand/pressure", "pause", "clear boundary", "consequence", "self-respect"],
        "wounds": ["family pressure", "manipulative friend", "coercion"],
    },
    "Rumor Vacuum": {
        "archetypes": ["The Everyman", "The Sage"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["rumor hit", "restraint", "relationship building", "proof emerges", "perpetrator isolated"],
        "wounds": ["office gossip", "social circle drama"],
    },
    "Edited Chat Cleanup": {
        "archetypes": ["The Sage", "The Ruler"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Cold Open (In Media Res)"],
        "required_beats": ["viral accusation", "calm", "full context reveal", "social reversal", "peace"],
        "wounds": ["misquote", "fake screenshot"],
    },
    "Idea Timestamp Win": {
        "archetypes": ["The Creator", "The Sage"],
        "plots": ["Overcoming the Monster", "Rags to Riches"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["theft", "calm documentation", "timestamp reveal", "consequence"],
        "wounds": ["startup/college idea theft"],
    },
    "Vendor Scam Reversal": {
        "archetypes": ["The Ruler", "The Sage"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Snowball (Escalation)"],
        "required_beats": ["scam", "calm review", "structured escalation", "refund/repair", "closure"],
        "wounds": ["wedding vendor", "service fraud"],
    },
    "Deposit Defense": {
        "archetypes": ["The Everyman", "The Sage"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["claim", "evidence file", "formal reply", "settlement", "relief"],
        "wounds": ["security deposit dispute"],
    },
    "Loan Dodge Consequence": {
        "archetypes": ["The Ruler", "The Everyman"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["dodge + disrespect", "final calm message", "formal action", "repayment/impact", "closure"],
        "wounds": ["borrowed money", "unpaid dues"],
    },
    "HR/Legal Chess": {
        "archetypes": ["The Ruler", "The Sage"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Cold Open (In Media Res)"],
        "required_beats": ["violation", "restraint", "documentation", "official process", "consequence"],
        "wounds": ["harassment", "favoritism", "intimidation"],
    },
    "Performance Review Ambush": {
        "archetypes": ["The Sage", "The Hero"],
        "plots": ["Overcoming the Monster", "Rags to Riches"],
        "structures": ["The Cold Open (In Media Res)"],
        "required_beats": ["vague expectations", "personal tracking", "review confrontation", "proof", "reversal"],
        "wounds": ["unfair review", "goalpost shift"],
    },
    "Layoff Betrayal": {
        "archetypes": ["The Explorer", "The Ruler"],
        "plots": ["Voyage and Return", "Rags to Riches"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["broken promise", "quiet interviewing", "offer secured", "calm resignation", "aftershock"],
        "wounds": ["career betrayal"],
    },
    "The Quiet Expert": {
        "archetypes": ["The Hero", "The Sage"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Cold Open (In Media Res)"],
        "required_beats": ["dismissal", "rising stakes", "decisive skill moment", "changed dynamics"],
        "wounds": ["team doubts you"],
    },
    "Hidden Preparation": {
        "archetypes": ["The Ruler", "The Magician"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Cold Open (In Media Res)", "Kishōtenketsu (The Twist)"],
        "required_beats": ["foreshadow", "betrayal attempt", "reveal of preparation", "consequence", "clean exit"],
        "wounds": ["sabotage attempt"],
    },
    "Neighbor Rulebook Victory": {
        "archetypes": ["The Caregiver", "The Ruler"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["nuisance", "evidence", "formal complaint", "enforcement", "peace restored"],
        "wounds": ["noise", "encroachment", "intimidation"],
    },
    "Traffic Calm Consequence": {
        "archetypes": ["The Everyman", "The Ruler"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Cold Open (In Media Res)"],
        "required_beats": ["incident", "restraint", "documentation", "report", "consequence"],
        "wounds": ["threats", "hit-and-run"],
    },
    "Public Humiliation Recovery": {
        "archetypes": ["The Everyman", "The Ruler", "The Jester"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Snowball (Escalation)"],
        "required_beats": ["humiliation", "pause", "graceful response", "later consequence", "closure"],
        "wounds": ["party insult", "office mockery"],
    },
    "Family Manipulation Shutdown": {
        "archetypes": ["The Ruler", "The Caregiver"],
        "plots": ["Rebirth"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["pressure", "calm boundary", "proof/legal clarity", "enforcement", "peace"],
        "wounds": ["inheritance", "property", "obligations"],
    },
    "Customer Service Boss Fight": {
        "archetypes": ["The Everyman", "The Ruler"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Snowball (Escalation)"],
        "required_beats": ["disrespect", "calm ask", "escalation", "policy reversal", "clean exit"],
        "wounds": ["store/hotel/airline mistreatment"],
    },
    "Clean Break": {
        "archetypes": ["The Explorer", "The Rebel"],
        "plots": ["Voyage and Return", "Rebirth"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["wrong", "realization", "planning", "exit", "new ordinary world"],
        "wounds": ["toxic relationship/friend/job"],
    },
    "Reputational Reversal": {
        "archetypes": ["The Innocent", "The Sage"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["accusation", "restraint", "consistent integrity", "third-party validation", "accuser collapses"],
        "wounds": ["false allegations"],
    },
    "The Polite Confrontation": {
        "archetypes": ["The Ruler", "The Caregiver"],
        "plots": ["Rebirth"],
        "structures": ["The Anecdote (Reflection)"],
        "required_beats": ["tension", "preparation", "direct calm talk", "boundary set", "aftermath"],
        "wounds": ["disrespectful friend/colleague"],
    },
    "Karma Through Timing": {
        "archetypes": ["The Ruler", "The Sage"],
        "plots": ["Overcoming the Monster"],
        "structures": ["The Cold Open (In Media Res)"],
        "required_beats": ["wrong", "patience", "leverage building", "timed action", "consequence"],
        "wounds": ["workplace politics", "betrayal"],
    },
}

# Category to Trope Pack mapping
CATEGORY_TROPE_MAP = {
    "revenge": ["Dignified Karma", "Receipt Drop", "Karma Through Timing"],
    "workplace_revenge": ["Credit Thief Reversal", "Scapegoat Flip", "Performance Review Ambush", "HR/Legal Chess"],
    "underdog": ["Secret Come-Up", "Secret Rich / Hidden Power", "The Quiet Expert"],
    "betrayal_revenge": ["Quiet Breakup With Receipts", "Layoff Betrayal", "Hidden Preparation"],
    "family_betrayal": ["Family Manipulation Shutdown", "The Calm No"],
    "comeback": ["Secret Come-Up", "Reputational Reversal"],
}


class FrameworkSelector:
    """Selects optimal narrative framework components based on prompt analysis."""

    def __init__(self):
        self.archetypes = ARCHETYPES
        self.plots = PLOTS
        self.structures = STRUCTURES
        self.trope_packs = TROPE_PACKS

    def suggest_trope_pack(self, prompt_text: str, category: str) -> List[Tuple[str, float]]:
        """
        Suggest trope packs based on prompt text and category.

        Returns:
            List of (trope_pack_name, confidence_score) sorted by relevance
        """
        suggestions = []
        prompt_lower = prompt_text.lower()

        # Start with category-based suggestions
        if category in CATEGORY_TROPE_MAP:
            for trope_name in CATEGORY_TROPE_MAP[category]:
                score = 0.7  # Base score for category match

                # Check wound keywords
                trope = self.trope_packs[trope_name]
                for wound in trope["wounds"]:
                    if wound.lower() in prompt_lower:
                        score += 0.2
                        break

                suggestions.append((trope_name, min(score, 1.0)))

        # Check all trope packs for wound keyword matches
        for trope_name, trope in self.trope_packs.items():
            if trope_name in [s[0] for s in suggestions]:
                continue  # Already added via category

            for wound in trope["wounds"]:
                if wound.lower() in prompt_lower:
                    suggestions.append((trope_name, 0.6))
                    break

        # Sort by confidence score
        suggestions.sort(key=lambda x: x[1], reverse=True)

        # Return top 3
        return suggestions[:3] if suggestions else [("Dignified Karma", 0.5)]

    def get_framework_for_trope(
        self, trope_pack_name: str, preference: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Get optimal framework components for a trope pack.

        Args:
            trope_pack_name: Name of the trope pack
            preference: Optional preference ('first_person', 'third_person', etc.)

        Returns:
            Dict with archetype, plot, structure selections
        """
        if trope_pack_name not in self.trope_packs:
            raise ValueError(f"Unknown trope pack: {trope_pack_name}")

        trope = self.trope_packs[trope_pack_name]

        # Select first recommended option from each category
        # (Can be enhanced with smarter selection logic)
        return {
            "archetype": trope["archetypes"][0],
            "plot": trope["plots"][0],
            "structure": trope["structures"][0],
            "trope_pack": trope_pack_name,
            "required_beats": trope["required_beats"],
        }

    def suggest_framework_components(
        self, prompt_text: str, category: str
    ) -> Dict:
        """
        Suggest complete framework setup for a prompt.

        Returns:
            Dict with:
                - trope_suggestions: List of (name, score)
                - recommended_framework: Default framework to use
                - reasoning: Explanation of selections
        """
        # Get trope suggestions
        trope_suggestions = self.suggest_trope_pack(prompt_text, category)

        # Get framework for top trope
        top_trope = trope_suggestions[0][0]
        recommended_framework = self.get_framework_for_trope(top_trope)

        # Build reasoning
        reasoning = self._build_reasoning(prompt_text, category, top_trope, recommended_framework)

        return {
            "trope_suggestions": trope_suggestions,
            "recommended_framework": recommended_framework,
            "reasoning": reasoning,
        }

    def _build_reasoning(
        self, prompt_text: str, category: str, trope_name: str, framework: Dict
    ) -> str:
        """Build human-readable reasoning for framework selection."""
        lines = [
            f"**Trope Pack:** {trope_name}",
            f"**Category:** {category}",
            "",
            "**Framework Selection:**",
            f"- **Archetype:** {framework['archetype']} (Internal emotional lens)",
            f"- **Plot:** {framework['plot']} (External conflict spine)",
            f"- **Structure:** {framework['structure']} (Pacing and beat order)",
            "",
            f"**Required Story Beats:** {', '.join(framework['required_beats'])}",
            "",
            "**Why This Works:**",
        ]

        # Add archetype reasoning
        arch_data = self.archetypes[framework['archetype']]
        lines.append(f"- Protagonist driven by **{arch_data['desire']}**, fears **{arch_data['fear']}**")

        # Add plot reasoning
        plot_data = self.plots[framework['plot']]
        lines.append(f"- External arc: {plot_data['description']}")

        # Add structure reasoning
        struct_data = self.structures[framework['structure']]
        lines.append(f"- Pacing: {struct_data['description']}")

        return "\n".join(lines)

    def validate_framework_compatibility(
        self, archetype: str, plot: str, structure: str
    ) -> Tuple[bool, str]:
        """
        Validate if a custom framework combination is compatible.

        Returns:
            (is_valid, message)
        """
        if archetype not in self.archetypes:
            return False, f"Unknown archetype: {archetype}"

        if plot not in self.plots:
            return False, f"Unknown plot: {plot}"

        if structure not in self.structures:
            return False, f"Unknown structure: {structure}"

        # All valid - check for known good combinations
        # (This is a simplified check - could be more sophisticated)
        return True, "Framework combination is valid. Results may vary."

    def get_all_archetypes(self) -> List[str]:
        """Return list of all available archetypes."""
        return list(self.archetypes.keys())

    def get_all_plots(self) -> List[str]:
        """Return list of all available plots."""
        return list(self.plots.keys())

    def get_all_structures(self) -> List[str]:
        """Return list of all available structures."""
        return list(self.structures.keys())

    def get_all_trope_packs(self) -> List[str]:
        """Return list of all available trope packs."""
        return list(self.trope_packs.keys())
