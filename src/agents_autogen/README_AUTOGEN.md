# AutoGen-Based Agentic-Healer System

This directory contains the AutoGen-based implementation of the Agentic-Healer orchestrator, replacing the legacy LangChain system with a more robust feedback-driven architecture.

## Architecture Overview

The system implements a four-agent workflow with iterative refinement:

```
OBSERVER → ARCHITECT → SURGEON → CRITIC
    ↑                                 ↓
    └────── Feedback Loop ────────────┘
```

### Agent Roles

1. **Observer** 
   - Analyzes CI/CD logs and error messages
   - Extracts error type, location, and context
   - Outputs: Structured failure summary

2. **Architect**
   - Performs Root Cause Analysis (RCA)
   - Generates ranked hypotheses
   - Creates step-by-step repair plans
   - Outputs: Hypothesis + repair strategy

3. **Surgeon**
   - Generates minimal, targeted code patches
   - Follows the Architect's plan strictly
   - Outputs: Complete fixed source code

4. **Critic**
   - Evaluates patch quality and safety
   - Assesses correctness and completeness
   - Provides improvement suggestions
   - Outputs: Approval decision + reasoning

### Feedback Loop Mechanism

The orchestrator implements iterative refinement:

1. **Attempt Tracking**: Each healing attempt is fully logged with all agent outputs
2. **Constraint Extraction**: Failed attempts generate specific constraints (e.g., "don't modify X", "focus on Y")
3. **Adaptive Prompting**: Constraints are passed to agents on subsequent attempts
4. **Bounded Iteration**: Maximum 3 attempts before generating a failure report

## File Structure

```
agents_autogen/
├── __init__.py              # Package exports
├── data_structures.py       # AttemptState, HealingResult data classes
├── config.py                # System messages and LLM configuration
├── agents.py                # Agent factory and ConversableAgent instances
├── orchestrator.py          # Core orchestration logic
└── README_AUTOGEN.md        # This file
```

## Configuration

### Environment Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Set OpenAI API key**:
   ```bash
   export OPENAI_API_KEY="sk-..."
   ```
   Or add to `.env` file:
   ```
   OPENAI_API_KEY=sk-...
   ```

### Model Selection

Edit `config.py` to change the model:

```python
DEFAULT_MODEL = "gpt-4"  # or "gpt-3.5-turbo"
```

### Max Attempts

Adjust in `config.py`:

```python
MAX_ATTEMPTS = 3  # or any integer
```

## Usage

### Basic Usage

```python
from agents_autogen import HealingOrchestrator

# Initialize
orchestrator = HealingOrchestrator(max_attempts=3, verbose=True)

# Run healing cycle
result = orchestrator.run_healing_cycle(
    logs="<CI/CD error logs>",
    source_code="<current buggy code>",
    file_path="path/to/file.py"
)

# Check result
if result.success:
    print(f"✅ Healed in {result.total_attempts} attempts")
    print(result.final_patch)
else:
    print(f"❌ Failed after {result.total_attempts} attempts")
    print(result.get_summary_report())
```

### Campaign Runner

Run fault injection experiments:

```bash
python src/experiment/autogen_campaign_runner.py
```

Configure iterations in the script:

```python
runner = AutoGenCampaignRunner(
    target_dir="path/to/target",
    iterations=10,
    max_healing_attempts=3
)
runner.run_campaign()
```

## Data Structures

### AttemptState

Captures a single healing attempt:

```python
@dataclass
class AttemptState:
    attempt_number: int
    observer_summary: str
    architect_hypothesis: str
    architect_plan: str
    surgeon_patch: str
    critic_verdict: dict
    ci_outcome: dict
    constraints: List[str]
    timestamp: float
```

### HealingResult

Complete healing cycle result:

```python
@dataclass
class HealingResult:
    success: bool
    total_attempts: int
    final_patch: Optional[str]
    failure_summary: str
    attempt_history: List[AttemptState]
    recommendations: List[str]
    total_duration: float
    total_tokens: int
    total_cost: float
```

## Feedback Loop Details

### Constraint Extraction

After each failed attempt, the orchestrator extracts constraints:

1. **Critic Suggestions**: Direct improvement recommendations become constraints
2. **Failed Hypotheses**: Hypotheses that didn't work are explicitly marked to avoid repetition
3. **Context Limiting**: Only the last 5 constraints are kept to prevent context explosion

### Adaptive Prompting

Constraints are injected into agent prompts:

- **Observer**: Receives count of previous attempts to focus on missed details
- **Architect**: Gets explicit list of failed hypotheses and constraints
- **Surgeon**: Receives modification constraints (e.g., "don't touch file X")
- **Critic**: Gets full attempt history for deep evaluation

## Example Output

```
================================================================================
  STARTING HEALING CYCLE
================================================================================
Target: complex_target/models.py
Max attempts: 3

================================================================================
  ATTEMPT 1/3
================================================================================
│
├─ [1/4] OBSERVER analyzing logs...
│   → ERROR_TYPE: AssertionError...
│
├─ [2/4] ARCHITECT planning repair...
│   → Hypothesis: Incorrect return value in calculate_total()...
│
├─ [3/4] SURGEON generating patch...
│   → Patch size: 1245 chars
│
└─ [4/4] CRITIC evaluating patch...
    → ✓ APPROVED: Patch correctly addresses the assertion error...

✅ Healing SUCCESSFUL after 1 attempt(s) (4.23s)
```

## Troubleshooting

### Issue: "OPENAI_API_KEY not found"

**Solution**: Set the environment variable or add to `.env` file:
```bash
export OPENAI_API_KEY="sk-..."
```

### Issue: Agents produce malformed output

**Solution**: 
- Check `config.py` system messages for clarity
- Increase temperature slightly if responses are too rigid
- Verify model supports the requested output format

### Issue: Infinite loop or repeated failures

**Solution**:
- Check constraint extraction in `orchestrator._extract_constraints_from_history()`
- Verify constraints are being passed to agents
- Reduce `MAX_ATTEMPTS` to fail faster

### Issue: High token usage / cost

**Solution**:
- Use `gpt-3.5-turbo` instead of `gpt-4`
- Reduce verbosity in system messages
- Limit context size in feedback loops

## Comparison to LangChain System

| Feature | LangChain (Legacy) | AutoGen (New) |
|---------|-------------------|---------------|
| Framework | LangChain | Microsoft AutoGen |
| Feedback Loops | Manual, limited | Automated, sophisticated |
| Attempt Tracking | Basic | Comprehensive |
| Constraint Learning | None | Explicit extraction |
| Multi-attempt Logic | Simple retry | Adaptive refinement |
| Reporting | Minimal | Structured + recommendations |
| Agent Communication | Sequential calls | ConversableAgent framework |

## Future Enhancements

Potential improvements:

1. **Multi-file Healing**: Support patches spanning multiple files
2. **Test-Driven Refinement**: Use test results directly in feedback loop
3. **Hypothesis Ranking**: ML-based ranking of root cause theories
4. **Cost Optimization**: Cache frequently accessed code/error patterns
5. **Human-in-the-Loop**: Optional manual review before applying patches

## Contributing

When modifying the orchestrator:

1. Keep system messages clear and structured
2. Maintain attempt tracking integrity
3. Test feedback loops with multiple failure scenarios
4. Update data structures if adding new fields
5. Document breaking changes

## References

- [Microsoft AutoGen Documentation](https://microsoft.github.io/autogen/)
- [ConversableAgent API](https://microsoft.github.io/autogen/docs/reference/agentchat/conversable_agent)
