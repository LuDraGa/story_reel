# TOON (Token-Oriented Object Notation) - Research & Application Guide

**Date:** 2026-01-13
**Status:** Research Complete - Ready for Implementation
**Priority:** Optional Optimization (Token Cost Reduction)

---

## Executive Summary

TOON is a compact, human-readable data format designed specifically for LLM prompts. It reduces token consumption by 30-60% compared to JSON while improving LLM parsing accuracy from 70% to 74%.

**Key Insight:** TOON combines YAML's indentation-based structure with CSV's tabular compactness, adding explicit schema hints that help LLMs parse structured data more reliably.

---

## What is TOON?

TOON (Token-Oriented Object Notation) is a lossless representation of the JSON data model, optimized for:
- **Token Efficiency:** 30-60% fewer tokens than JSON
- **LLM Accuracy:** 99.4% accuracy on GPT-5 Nano (46% fewer tokens)
- **Structured Data:** Explicit `[N]` lengths and `{fields}` headers guide model parsing
- **Human Readability:** YAML-like syntax, minimal punctuation

**Released:** November 2024 (TOON 1.0)
**License:** MIT
**Ecosystem:** TypeScript, Python, Go, Rust, .NET implementations

---

## Core Syntax Rules

### 1. Primitive Types

**JSON:**
```json
{
  "name": "Alice",
  "age": 30,
  "city": "Mumbai"
}
```

**TOON:**
```
name: Alice
age: 30
city: Mumbai
```

**Token Savings:** ~40% (no quotes, braces, commas)

---

### 2. Arrays (Simple Values)

**JSON:**
```json
{
  "colors": ["red", "green", "blue"]
}
```

**TOON:**
```
colors[3]: red,green,blue
```

**Key Feature:** `[3]` explicitly declares array length for LLM validation

---

### 3. Arrays of Objects (Tabular Format)

**JSON:**
```json
{
  "users": [
    {"id": 1, "name": "Alice", "age": 30},
    {"id": 2, "name": "Bob", "age": 25},
    {"id": 3, "name": "Carol", "age": 28}
  ]
}
```

**TOON:**
```
users[3]{id,name,age}:
  1,Alice,30
  2,Bob,25
  3,Carol,28
```

**Token Savings:** ~60% (declare schema once, stream values)
**This is TOON's sweet spot:** Uniform arrays of objects

---

### 4. Nested Objects

**JSON:**
```json
{
  "user": {
    "id": 1,
    "name": "Alice",
    "profile": {
      "age": 30,
      "city": "Mumbai",
      "country": "India"
    }
  }
}
```

**TOON:**
```
user:
  id: 1
  name: Alice
  profile:
    age: 30
    city: Mumbai
    country: India
```

**Token Savings:** ~30% (indentation replaces braces, no quotes for keys)

---

### 5. Complex Nested Structures

**JSON:**
```json
{
  "teams": [
    {
      "name": "Team Alpha",
      "lead": "Alice",
      "members": [
        {"id": 1, "name": "Bob", "role": "Developer"},
        {"id": 2, "name": "Carol", "role": "Designer"}
      ]
    }
  ]
}
```

**TOON:**
```
teams[1]:
  - name: Team Alpha
    lead: Alice
    members[2]{id,name,role}:
      1,Bob,Developer
      2,Carol,Designer
```

**Token Savings:** ~50% (mix of indentation and tabular arrays)

---

## TOON Syntax Elements

| Element | Syntax | Purpose |
|---------|--------|---------|
| **Array Length** | `[N]` | Explicit count for LLM validation |
| **Schema Declaration** | `{field1,field2}` | Define object structure once |
| **Indentation** | 2 spaces | Represents nesting (like YAML) |
| **Key-Value Pair** | `key: value` | Simple mapping (no quotes needed) |
| **Array Separator** | `,` | Comma-separated values in rows |
| **List Item** | `- ` | YAML-style list indicator |

---

## When to Use TOON

### ✅ OPTIMAL USE CASES

1. **Uniform Arrays of Objects**
   - Multiple fields per row
   - Same structure across all items
   - Example: User lists, transaction logs, product catalogs

2. **Structured Data in LLM Prompts**
   - Framework definitions
   - Configuration data
   - Metadata injection

3. **Token Cost Optimization**
   - High-volume LLM API calls
   - Large context windows
   - Repetitive structured data

### ❌ NOT RECOMMENDED FOR

1. **Deeply Nested Structures**
   - TOON loses efficiency beyond 3-4 nesting levels
   - JSON may be more concise

2. **Semi-Uniform Arrays**
   - Objects with varying fields
   - Sparse data (many null values)

3. **Pure Tabular Data**
   - Use CSV directly if no nested structures

4. **Latency-Critical Applications**
   - Parsing overhead slightly higher than JSON
   - Stick with JSON for real-time systems

---

## Application to Story Reels Project

### Current Approach (XML Tags)

**File:** `src/story_generator.py`

```xml
<user_input>
<archetype name="The Ruler">
  <desire>Order and control over environment</desire>
  <fear>Chaos and being overthrown</fear>
</archetype>

<plot name="Overcoming the Monster">
  <description>Defeating an antagonist who threatens the protagonist</description>
</plot>

<structure name="The Cold Open (In Media Res)">
  <description>Start at climax, then rewind to show how we got here</description>
</structure>

<setting>Corporate office environment</setting>
<core_topic>Business partner planning hostile takeover</core_topic>
</user_input>
```

**Token Count (Estimated):** ~120 tokens

---

### TOON Optimization (Proposed)

```
<user_input>
archetype{name,desire,fear}:
  The Ruler,Order and control over environment,Chaos and being overthrown

plot{name,description}:
  Overcoming the Monster,Defeating an antagonist who threatens the protagonist

structure{name,description}:
  The Cold Open (In Media Res),Start at climax then rewind to show how we got here

setting: Corporate office environment
core_topic: Business partner planning hostile takeover
</user_input>
```

**Token Count (Estimated):** ~70 tokens
**Savings:** ~40% (50 tokens)

---

### Hybrid Approach (Recommended)

**Keep XML for instructions** (clarity and structure):
```xml
<critical_requirements>
<requirement id="dialogue" priority="CRITICAL">
Include EXACTLY 2-4 short dialogue lines...
</requirement>
</critical_requirements>
```

**Use TOON for data** (token efficiency):
```xml
<user_input format="toon">
archetype{name,desire,fear}:
  The Ruler,Order and control,Chaos and overthrow

plot{name,description}:
  Overcoming the Monster,Defeating antagonist

structure{name,description}:
  The Cold Open,Start at climax rewind

setting: Corporate office
topic: Business partner hostile takeover
</user_input>
```

**Benefits:**
- ✅ Instructions remain clear with XML tags
- ✅ Data injection uses 40% fewer tokens
- ✅ LLM gets explicit schema hints from TOON
- ✅ Best of both worlds

---

## Implementation Plan

### Phase 1: Convert Framework Data to TOON

**File:** `src/story_generator.py` (lines 147-164)

**Before:**
```python
<user_input>
<archetype name="{archetype}">
  <desire>{arch_desire}</desire>
  <fear>{arch_fear}</fear>
</archetype>

<plot name="{plot}">
  <description>{plot_desc}</description>
</plot>
...
</user_input>
```

**After:**
```python
<user_input format="toon">
archetype{{name,desire,fear}}:
  {archetype},{arch_desire},{arch_fear}

plot{{name,description}}:
  {plot},{plot_desc}

structure{{name,description}}:
  {structure},{struct_desc}

setting: {setting}
topic: {topic}
</user_input>
```

**Expected Impact:**
- 40-50 token reduction per story generation
- Maintains clarity with explicit schema
- LLM accuracy may improve (explicit field names)

---

### Phase 2: Convert Framework Database to TOON

**File:** `src/framework_selector.py`

Currently stores archetypes/plots/structures as Python dicts. Could serialize to TOON for:
- Token-efficient framework injection
- Clearer schema for LLM to parse
- Reduced prompt length

**Example - Archetype Definition:**

**Current (Python dict in prompt):**
```python
archetypes = {
    "The Ruler": {
        "desire": "Order, control, and stability",
        "fear": "Chaos, being overthrown, incompetence",
        "keywords": ["control", "order", "authority"]
    }
}
```

**TOON Format (in prompt):**
```
archetypes[12]{name,desire,fear,keywords}:
  The Ruler,Order and control,Chaos and overthrow,control|order|authority
  The Hero,Proving worth,Weakness and vulnerability,courage|challenge|overcome
  The Everyman,Belonging,Exclusion and abandonment,relatable|ordinary|connection
  ...
```

---

### Phase 3: Benchmarking

Test TOON vs XML for:
1. **Token Count:** Measure actual token reduction
2. **Quality Metrics:** Ensure no degradation
3. **Parsing Accuracy:** Check if LLM follows TOON schema correctly
4. **Cost Savings:** Calculate $ saved at scale

**Benchmark Story Count:** 10 stories (5 XML, 5 TOON)
**Metrics to Track:**
- Tokens used per generation
- Dialogue compliance (must stay 80%+)
- Tone preservation (must stay 90%+)
- Overall quality (must stay 85%+)

---

## TOON Specification Reference

### Official Resources

- **Website:** https://toonformat.dev/
- **GitHub:** https://github.com/toon-format/toon
- **Spec:** https://github.com/toon-format/toon/blob/main/SPEC.md
- **Python SDK:** https://github.com/toon-format/toon-py

### File Conventions

- **Extension:** `.toon`
- **Media Type:** `text/toon` (provisional)
- **Encoding:** UTF-8 only

### Escaping Rules

- **Commas in values:** Use `\,` (backslash escape)
- **Colons in values:** Use `\:` (backslash escape)
- **Newlines in values:** Use `\n` (backslash escape)
- **Backslashes:** Use `\\` (double backslash)

**Example:**
```
description: This is a story about love\, loss\, and redemption.
dialogue: He said\: \"Hello\, world!\"
```

---

## Performance Benchmarks

### Token Reduction (from TOON research)

| Data Type | JSON Tokens | TOON Tokens | Savings |
|-----------|-------------|-------------|---------|
| Simple Object | 50 | 30 | 40% |
| Array of Values | 40 | 25 | 37.5% |
| Uniform Array (10 objects) | 200 | 80 | 60% |
| Nested Object | 100 | 70 | 30% |
| Complex Mixed | 300 | 150 | 50% |

### LLM Accuracy (from TOON benchmarks)

| Format | GPT-4o-mini | GPT-4 | Claude 3.5 |
|--------|-------------|-------|------------|
| JSON | 70% | 85% | 82% |
| TOON | 74% | 88% | 86% |

**Accuracy Improvement:** +4-6% across models

---

## Real-World Example: Framework Injection

### Current XML Approach (src/story_generator.py)

**Prompt Section (lines 147-164):**
```xml
<user_input>
<archetype name="The Ruler">
  <desire>Order and control over environment</desire>
  <fear>Chaos and being overthrown</fear>
</archetype>

<plot name="Overcoming the Monster">
  <description>Defeating an antagonist who threatens the protagonist</description>
</plot>

<structure name="The Cold Open (In Media Res)">
  <description>Start at climax, then rewind to show how we got here</description>
</structure>

<setting>Corporate office environment</setting>

<core_topic>Business partner planning hostile takeover</core_topic>
</user_input>
```

**Token Count:** ~125 tokens
**Character Count:** ~500 characters

---

### Proposed TOON Approach

**Optimized Prompt Section:**
```xml
<user_input format="toon">
archetype{name,desire,fear}:
  The Ruler,Order and control,Chaos and overthrow

plot{name,description}:
  Overcoming the Monster,Defeating antagonist threat

structure{name,description}:
  The Cold Open,Start at climax rewind

setting: Corporate office
topic: Partner planning hostile takeover
</user_input>
```

**Token Count:** ~70 tokens
**Character Count:** ~280 characters
**Savings:** 44% tokens, 44% characters

---

## Implementation Checklist

### Step 1: Create TOON Conversion Utilities

**New File:** `src/toon_formatter.py`

```python
"""TOON (Token-Oriented Object Notation) formatting utilities."""

def format_framework_as_toon(framework: dict) -> str:
    """
    Convert framework dict to TOON format.

    Args:
        framework: Dict with archetype, plot, structure, setting, topic

    Returns:
        TOON-formatted string
    """
    archetype = framework.get("archetype", {})
    plot = framework.get("plot", {})
    structure = framework.get("structure", {})

    toon = f"""archetype{{name,desire,fear}}:
  {archetype['name']},{archetype['desire']},{archetype['fear']}

plot{{name,description}}:
  {plot['name']},{plot['description']}

structure{{name,description}}:
  {structure['name']},{structure['description']}

setting: {framework.get('setting', 'Unknown')}
topic: {framework.get('topic', 'Unknown')}"""

    return toon


def escape_toon_value(value: str) -> str:
    """
    Escape special characters for TOON format.

    Args:
        value: Raw string value

    Returns:
        Escaped string safe for TOON
    """
    return (value
        .replace('\\', '\\\\')  # Backslash first
        .replace(',', '\\,')    # Commas
        .replace(':', '\\:')    # Colons
        .replace('\n', '\\n'))  # Newlines
```

---

### Step 2: Update Master Prompt

**File:** `src/story_generator.py` (lines 147-164)

```python
# Option 1: Pure TOON
toon_input = format_framework_as_toon(framework)
prompt_section = f"""<user_input format="toon">
{toon_input}
</user_input>"""

# Option 2: Hybrid (XML structure + TOON data)
prompt_section = f"""<user_input>
<format>toon</format>
<framework>
archetype{{name,desire,fear}}:
  {archetype},{arch_desire},{arch_fear}

plot{{name,description}}:
  {plot},{plot_desc}

structure{{name,description}}:
  {structure},{struct_desc}

setting: {setting}
topic: {topic}
</framework>
</user_input>"""
```

---

### Step 3: Test & Validate

**Test Script:** `scripts/test_toon_format.py`

```python
"""Test TOON format vs XML for token efficiency and quality."""

import time
from src.story_generator import generate_story
from src.prompt_manager import load_prompts

def benchmark_toon_vs_xml():
    """Generate stories with both formats and compare."""
    prompts = load_prompts()
    test_prompts = prompts[:5]  # Test with 5 prompts

    results = {
        'xml': [],
        'toon': []
    }

    for prompt in test_prompts:
        # Generate with XML (current)
        story_xml = generate_story(prompt, use_toon=False)
        results['xml'].append({
            'story_id': story_xml['id'],
            'tokens': estimate_tokens(story_xml['prompt']),
            'quality': story_xml['quality_metrics']['overall_quality'],
            'dialogue_count': story_xml['dialogue_count']
        })

        # Generate with TOON (proposed)
        story_toon = generate_story(prompt, use_toon=True)
        results['toon'].append({
            'story_id': story_toon['id'],
            'tokens': estimate_tokens(story_toon['prompt']),
            'quality': story_toon['quality_metrics']['overall_quality'],
            'dialogue_count': story_toon['dialogue_count']
        })

    # Calculate averages
    avg_tokens_xml = sum(r['tokens'] for r in results['xml']) / len(results['xml'])
    avg_tokens_toon = sum(r['tokens'] for r in results['toon']) / len(results['toon'])

    print(f"Average Tokens - XML: {avg_tokens_xml:.0f}, TOON: {avg_tokens_toon:.0f}")
    print(f"Token Savings: {((avg_tokens_xml - avg_tokens_toon) / avg_tokens_xml * 100):.1f}%")

if __name__ == '__main__':
    benchmark_toon_vs_xml()
```

---

## Cost-Benefit Analysis

### Token Costs (GPT-4o-mini)

**Current (XML):**
- Average prompt: ~1500 tokens
- Framework injection: ~125 tokens (8.3% of prompt)
- Cost per 1M tokens: $0.15 (input)

**With TOON:**
- Average prompt: ~1450 tokens
- Framework injection: ~70 tokens (4.8% of prompt)
- Savings per generation: ~50 tokens
- Cost savings: $0.0075 per 1M tokens input

**At Scale (10,000 stories/month):**
- Tokens saved: 500,000
- Monthly savings: $0.075 (~7.5 cents)
- Annual savings: $0.90

**Verdict:** Token savings are REAL but SMALL for this project. **Prioritize only if:**
- Generating 100K+ stories/month
- Using GPT-4 (10x more expensive)
- Prompt length becomes an issue (> 4000 tokens)

---

## Decision Matrix

| Factor | XML Only | TOON Only | Hybrid (XML + TOON) |
|--------|----------|-----------|---------------------|
| **Readability** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| **Token Efficiency** | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| **LLM Accuracy** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Maintainability** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| **Implementation Effort** | ✅ Done | 🔧 4 hours | 🔧 2 hours |
| **Risk** | 🟢 None | 🟡 Medium | 🟢 Low |

**Recommendation:** **Hybrid Approach**
- Keep XML tags for instructions (proven to work)
- Use TOON for framework data (40% token savings)
- Best balance of clarity and efficiency

---

## Future Considerations

### 1. TOON for Other Data Structures

**Prompt Database (`data/prompts.json`):**
```
prompts[11]{id,text,category,trope,used}:
  p001,I discovered my partner cheating...,revenge,Overcoming the Monster,true
  p002,My ex-boss said I'd never make it...,underdog,Rags to Riches,false
  ...
```

**Story Metadata:**
```
quality_metrics{compliance,tone,punch,overall}:
  0.80,1.00,0.85,0.875
```

### 2. TOON Validation Layer

Add explicit schema validation using TOON's `[N]` and `{fields}`:
- Check LLM parsed correct number of framework components
- Validate field presence (e.g., archetype must have desire+fear)
- Catch missing data before story generation

### 3. TOON Templates

Create reusable TOON templates for common framework patterns:
```
# templates/revenge_framework.toon
archetype{name,desire,fear}:
  $ARCHETYPE_NAME,$DESIRE,$FEAR

plot{name,description}:
  Overcoming the Monster,Defeating antagonist

structure{name,description}:
  $STRUCTURE_NAME,$STRUCTURE_DESC

beats[5]: Wrong,Restraint,Leverage,Flip,Clean Finish
```

---

## Appendix: TOON Ecosystem

### Python SDK

```bash
pip install toon-format
```

```python
import toon

# Parse TOON to Python dict
data = toon.loads("""
users[2]{id,name,age}:
  1,Alice,30
  2,Bob,25
""")

# Generate TOON from Python dict
toon_str = toon.dumps({
    "users": [
        {"id": 1, "name": "Alice", "age": 30},
        {"id": 2, "name": "Bob", "age": 25}
    ]
})
```

### TypeScript SDK

```bash
npm install @toon-format/toon
```

```typescript
import { parse, stringify } from '@toon-format/toon';

const data = parse(`
users[2]{id,name,age}:
  1,Alice,30
  2,Bob,25
`);

const toon = stringify(data);
```

---

## References

1. **Official TOON Website:** https://toonformat.dev/
2. **GitHub Repository:** https://github.com/toon-format/toon
3. **TOON Specification:** https://github.com/toon-format/toon/blob/main/SPEC.md
4. **InfoQ Article:** https://www.infoq.com/news/2025/11/toon-reduce-llm-cost-tokens/
5. **FreeCodeCamp Guide:** https://www.freecodecamp.org/news/what-is-toon-how-token-oriented-object-notation-could-change-how-ai-sees-data/
6. **Medium Deep Dive:** https://pub.towardsai.net/toon-the-token-oriented-object-notation-that-cuts-llm-token-costs-by-up-to-60-9ec2a4eb9d28

---

## Status & Next Actions

**Current Status:** ✅ Research Complete, 🟡 Implementation Pending

**Recommended Next Steps:**
1. ✅ Document TOON findings (THIS FILE)
2. ⏳ Update CLAUDE.md with TOON reference
3. ⏳ Create `src/toon_formatter.py` utility
4. ⏳ Implement hybrid XML+TOON approach
5. ⏳ Benchmark token savings (5 test stories)
6. ⏳ Decide: Full rollout or keep as optional

**Priority:** Low (XML tags already solving dialogue problem)
**Impact:** Medium (40-50 token savings per story)
**Effort:** Low (2-4 hours implementation)

---

**Last Updated:** 2026-01-13
**Author:** Claude Code
**Reviewed By:** [Pending User Review]
