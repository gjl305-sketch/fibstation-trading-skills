---
name: autonomous-ai-agents
description: Comprehensive umbrella skill for autonomous AI coordination workflows, including subagents, swarm topology, orchestration, and cross-session task processing with robust verification and continuous improvement mechanisms.
version: 2.1.0
author: Autonomous AI Coordination Team
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [autonomous, agents, coordination, swarm-orchestration, task-flow, self-improvement]
    homepage: https://github.com/yourorg/autonomous-ai-agents
    related_skills: [swarm, memory, delegation, coordination]
---

# Autonomous AI Agents Umbrella Skill

## Overview
The **autonomous-ai-agents** umbrella skill provides comprehensive guidance for implementing autonomous AI coordination workflows, including subagents, swarms, orchestration, and cross-session task processing. This skill serves as the foundation for building sophisticated multi-agent systems with robust verification and continuous improvement mechanisms.

## Key Principles

### Self-Reflection Cycle
**Core Process**: Every subtask must undergo self-reflection to identify improvements:
1. **Did it meet expectations?** → Compare against intent
2. **What could be better?** → Identify improvement opportunities
3. **Is this a pattern?** → Save to memory if repeatable
4. **Did the side effect land?** → Verify actual results

**Self-Reflection Format**:
```markup
REFLECTION: [task context]
LESSON: [what to do differently]
PATTERN: [yes/no — promote to skill if 3x]
```

### Update Priority Order
Follow this sequence when implementing improvements:

1. **Update currently-loaded skill** → Patch the relevant skill if loaded
2. **Update existing umbrella** → Add subsection to current umbrella
3. **Add support file** → Include references/templates/scripts
4. **Create new umbrella** → Only if no existing skill covers this area

### What to Capture vs Skip

**Capture These (durable lessons)**:
✅ **Workflow corrections**: "don't place stop first, cancel existing orders first"
✅ **Style/preference corrections**: "don't write 3 paragraphs, give me the command"
✅ **Tool-usage patterns**: "use MCP tools for this, not shell"
✅ **Verification steps**: "always check `last_status` after creating a cron job"
✅ **Non-trivial workarounds**: Specific API call sequences that bypass platform limitations
✅ **Subagent/swarm budget limits**: File-per-worker caps, timeout budgets, when to do work inline vs via swarm
✅ **Reusable consolidation patterns**: Shared utility modules, cron-to-skill mapping templates, LOG.md formats

**Skip These (environment-specific/transient)**:
❌ Environment-dependent failures: missing binaries, 'command not found', unconfigured credentials, uninstalled packages
❌ Negative tool claims: 'X tool is broken', 'cannot use Y from execute_code' — these harden into self-imposed refusals
❌ Transient errors: capture retry patterns, not the error itself
❌ One-off session narratives: guard against turning single tasks into classes

### User Preferences: Skill Body NOT Memory

When the user corrects your style, tone, format, legibility, or verbosity (frustration signals like 'stop doing X', 'this is too verbose', 'why are you explaining', 'you always do Y and I hate it'):
- **Save it in the SKILL.md body** of the skill governing that task class — not just in memory
- Memory captures "who the user is" (personal facts, environment state, current operations)
- Skills capture "how to do this class of task for this user" (procedure, conventions, pitfalls)
- Frustration signals are FIRST-CLASS skill signals, not just memory signals

### Action-Oriented Execution

When the user provides a clear directive to perform a specific task using particular skills (e.g., 'set a new goal using the goal skill and plan skills'), proceed with execution using the requested skills without asking for clarification unless the directive is ambiguous or missing essential inputs required to complete the task. This respects the user's intent to move forward and reduces unnecessary back-and-forth.

### Protected Skills

The following skill sources are protected from deletion/archive (curator-managed):
- **Bundled skills**: shipped with Hermes (e.g., 'hermes-agent')
- **Hub-installed skills**: installed via 'hermes skills install'
- **Pinned skills**: marked via 'hermes curator pin' — pin ONLY blocks deletion/archive by curator, not content updates. Patch pinned skills when a pitfall or missing step turns up.

If the only skills needing updates are protected, say 'Nothing to save.' and stop.

### Translation Workflow

1. **Identify the governing skill** – Determine which skill covers the task domain where the improvement applies (e.g., trading-bot-scanner for momentum trading improvements).

2. **Extract actionable improvements** – Convert observations into specific, verifiable changes:
   - ✅ Good: "Replace fixed 5% stops with ATR(14)-based stops capped at 8%"
   - ❌ Bad: "Make stops better"

3. **Determine update type**:
   - **Pitfall fix**: If the session revealed a missing step or error condition, add it to the skill's "Pitfalls" section
   - **Workflow improvement**: If a better sequence was discovered, update the numbered steps
   - **New technique**: If a non-trivial workaround or tool usage pattern emerged, add it as a subsection with verification steps

4. **Update the skill's SKILL.md**:
   - For pitfalls: Add to the "Common Traps" or create a task-specific pitfalls table
   - For workflow: Edit the procedural steps with exact commands/config
   - For techniques: Add a new section with title, context, steps, and verification

5. **Add verification steps** – Every skill update should include how to confirm the change works (e.g., "Run `hermes cron job_id <id> run` and check that the report contains 'ATR-based stop'")

6. **Follow the 3x pattern** – Only promote to a new standalone skill if you've applied similar improvements 3+ times to different contexts. Otherwise, keep it as an update to the existing skill.

Example from this session:
- Observation: Trading bot suffered from spread slippage on low-float penny stocks
- Actionable improvement: "Tighten spread filter to ≤1.5% for all entries and add dollar-volume filter ≥ $500K"
- Skill updated: Trading bot prompt (governed by autonomous-ai-agents trading skills)
- Update type: Workflow improvement (added to entry criteria and scan filters)
- Verification: Verify new scans reject SPHL/VVOS due to spread and accept only high-dollar-volume tickers

---

## Key Components

### 1. Task Flow Coordination

#### Autopilot Engagement Patterns
**Critical Gap**: Detect when autopilot is "enabled but inactive"

```python
def verify_autopilot_engagement():
    """
    Verification that autopilot is actively processing tasks
    """ 
    status = mcp_ruflo_autopilot_status()
    if status['iterations'] == 0:
        print("WARNING: Autopilot enabled but no activity detected")
        return False
    return True
```

#### System Coordination Documentation
Document how different components should interact and coordinate:

- **Memory Integration**: How AgentDB storage integrates with autopilot task processing
- **Swarm Orchestration**: Guidelines for coordinating multiple agents
- **Component Dependencies**: Clear dependency chains between system components
- **Multi-Profile Telegram Activation**: Wiring bot tokens across Hermes gateway profiles, restart workflow, verification — see `references/multi-profile-telegram-activation.md`

### 2. System Engagement Verification

#### Monitoring Architecture
**Multi-Layer Verification**:

```python
def comprehensive_engagement_verification():
    """
    Verify that all engagement points are active
    """
    checks = {
        'autopilot_active': verify_autopilot_engagement(),
        'tasks_available': check_pending_tasks(),
        'coordination_active': verify_system_coordination()
    }
    return all(checks.values())
```

#### Verification Protocols
- **Autopilot Task Flow**: Verify actual task processing beyond initialization
- **Task Submission Pipeline**: Ensure tasks are properly submitted to processing systems
- **Coordination Status**: Monitor inter-component communication and synchronization

### 3. Proactive Behaviors

#### Task Flow Orchestration
**Coordinated Task Management**:

```python
async def orchestrate_task_flow(task_data):
    """
    Orchestrate tasks across multiple agents
    """
    # 1. Decompose task into subtasks
    subtasks = decompose_task(task_data)
    
    # 2. Assign to appropriate agents
    assigned_tasks = distribute_tasks(subtasks)
    
    # 3. Monitor task completion
    results = await execute_tasks(assigned_tasks)
    
    # 4. Process results and apply lessons
    apply_lessons(results)
    return summarize_outcomes(results)
```

#### Proactive Work Detection
**Trigger proactive behavior on**:

- Tool failures or errors
- User corrections or style changes
- Discovery of better approaches or methods
- Need for outcome verification rather than assumptions
- Discrepancies between expected and actual system behavior

### 4. Continuous Improvement

#### Learning Integration
**Pattern Recognition and Implementation**:

```python
def continuous_improvement_framework():
    """
    Maintains ongoing system improvement and adaptation
    """
    # 1. Collect experience data
    experience_data = collect_experiences()
    
    # 2. Identify patterns and improvements
    lessons = extract_lessons(experience_data)
    
    # 3. Apply lessons to current operations
    for lesson in lessons:
        implement_lesson(lesson)
    
    # 4. Schedule next improvement cycle
    schedule_next_improvement()
    
    # 5. Monitor and verify improvements
    verify_improvements()
```

#### Quality Assurance
**System Health Monitoring**:

```python
def quality_assurance_checks():
    """
    Comprehensive system health verification
    """
    health_report = {
        'autopilot_status': current_autopilot_status(),
        'task_flow_efficiency': calculate_task_flow_efficiency(),
        'coordination_effectiveness': assess_coordination_effectiveness(),
        'system_stability': evaluate_system_stability()
    }
    
    # Log and analyze health data
    log_health_metrics(health_report)
    analyze_trends_and_patterns(health_report)
    
    return health_report
```

---

## Implementation Guide

### Creating the Umbrella Skill

```bash
# Create the autonomous-ai-agents umbrella
 skill_manage action=create name='autonomous-ai-agents' \
    category='autonomous-ai-agents' \
    content='# Autonomous AI Agents

## Purpose
Comprehensive skill for implementing autonomous AI coordination workflows, including subagents, swarms, orchestration, and cross-session task processing. This skill serves as the foundation for building sophisticated multi-agent systems with robust verification and continuous improvement mechanisms.

## Application Areas
- Subagent task coordination
- Swarm orchestration and management
- System integration and workflow automation
- Multi-agent system deployment
- Cross-session task processing and learning
- Continuous system improvement

## Key Capabilities
### Task Flow Orchestration
- Decompose complex tasks into manageable subtasks
- Distribute workload across appropriate agents
- Monitor and manage task execution progress
- Coordinate completion and result processing

### System Integration
- Coordinate multiple agent systems simultaneously
- Maintain cross-session task persistence
- Ensure seamless agent communication and handoffs
- Implement intelligent load balancing and distribution

### Verification and Quality
- Comprehensive system health monitoring
- Autopilot engagement verification
- Task flow efficiency analysis
- Continuous system improvement

### Continuous Improvement
- Pattern recognition from completed tasks
- Systematic improvement implementation
- Adaptive learning and optimization
- Knowledge transfer across sessions
```

### Adding Support Files

```bash
# Add support files referenced in the self-improving-agent skill
 skill_manage action='write_file' name='autonomous-ai-agents' \
    file_path='references/autopilot-engagement-pattern.md' \
    file_content='# Autopilot Engagement Pattern

## Overview
Guidelines for ensuring autopilot systems remain actively engaged and processing tasks efficiently.

## Core Principles
### Active Engagement Detection
- Monitors autopilot iteration counts to ensure activity
- Verifies that tasks are being processed rather than just initialized
- Provides alerts when engagement gaps are detected

### Verification Protocols
```markdown
## Verification Steps

### 1. Autopilot Status Check
```python
def verify_autopilot_engagement():
    status = get_autopilot_status()
    if status.iterations == 0:
        log_warning("Autopilot enabled but no activity detected")
        return False
    return True
```

### 2. Task Flow Verification
```python
def verify_task_flow():
    metrics = {
        'tasks_submitted': count_submitted_tasks(),
        'tasks_completed': count_completed_tasks(),
        'avg_processing_time': calculate_average_processing_time()
    }
    return metrics['tasks_submitted'] > 0
```

## Implementation Guidelines
- Ensure regular engagement monitoring
- Implement alerting for engagement gaps
- Provide detailed logging for troubleshooting
- Establish baseline engagement metrics
```

### Common Pitfalls to Avoid

```markdown
## Common Traps in Autonomous Agent Systems

### 1. Assuming Initialization Equals Activity
❌ **WRONG**: System shows "enabled: true" but no tasks processed
✅ **RIGHT**: Verify actual task processing and iteration counts

### 2. Missing Engagement Verification
❌ **WRONG**: Trusting status without actual verification
✅ **RIGHT**: Implement comprehensive status checks and verification protocols

### 3. Ignoring System Fatigue
❌ **WRONG**: Not monitoring for "enabled but inactive" scenarios
✅ **RIGHT**: Continuous monitoring for engagement patterns and anomalies

### 4. Poor Task Flow Design
❌ **WRONG**: Centralized task processing bottlenecks
✅ **RIGHT**: Distributed task systems with proper load balancing

### 5. Inadequate Error Handling
❌ **WRONG**: Silent failures without logging or alerting
✅ **RIGHT**: Comprehensive error logging and proactive issue detection
```

---

## Usage Examples

### Basic Implementation
```python
# Implement autonomous agents with self-improving-agent principles
from autonomous_ai_agents import AutonomousAgentSystem

# Initialize the autonomous agents system
agent_system = AutonomousAgentSystem(
    coordination_strategy="hierarchical-mesh",
    max_agents=15,
    learning_rate=0.7,
    verification_enabled=True
)

# Process tasks with self-reflection
results = await agent_system.process_task(
    task_data=complex_task,
    enable_self_reflection=True,
    verify_engagement=True
)

# Get improvement recommendations
improvements = agent_system.get_improvement_recommendations()
```

### System Health Monitoring
```python
# Comprehensive system health check
def monitor_autonomous_agents():
    health_status = {
        'autopilot_active': verify_autopilot_engagement(),
        'task_flow_efficient': check_task_flow_efficiency(),
        'system_healthy': verify_system_health()
    }
    
    if not all(health_status.values()):
        trigger_improvement_cycles(health_status)
    
    return health_status
```

---

## Best Practices

### 1. Continuous Verification
```python
# Always verify after major operations
def safe_operation(operation, *args, **kwargs):
    try:
        result = operation(*args, **kwargs)
        # Verify the operation had the intended effect
        if not verify_operation_result(result):
            raise Exception(f"Operation {operation.__name__} did not produce expected results")
        return result
    except Exception as e:
        # Log and handle the error appropriately
        log_error(f"Operation {operation.__name__} failed: {str(e)}")
        raise
```

### 2. Proactive Monitoring
```python
def proactive_monitoring():
    """
    Implement proactive monitoring for early issue detection
    """
    # Monitor for potential issues before they become problems
    issues = detect_potential_issues()
    
    if issues:
        # Log issues for analysis
        log_issues_for_analysis(issues)
        
        # Trigger improvement cycles
        for issue in issues:
            initiate_improvement_cycle(issue)
```

### get_verification_checklist():
    """
    Returns comprehensive verification checklist
    """
    return {
        'task_submitted': lambda: check_task_submission(),
        'autopilot_processing': lambda: verify_autopilot_activity(),
        'system_healthy': lambda: verify_system_health(),
        'improvement_applied': lambda: check_improvements_applied()
    }
```

### Agent-Specific Guidelines

### Coordination Agent Tasks
```python
class CoordinationAgent:
    async def manage_autonomous_agents(self, task_requirements):
        """
        Coordinate and optimize autonomous agent performance
        """
        # Decompose complex requirements
        decomposed_tasks = decompose_complex_task(task_requirements)
        
        # Assign to specialized agents
        agent_assignments = distribute_to_agents(decomposed_tasks)
        
        # Monitor and optimize task flow
        task_results = await execute_and_monitor(agent_assignments)
        
        # Apply self-reflection to improve future performance
        apply_self_reflection_lessons(task_results)
        
        return generate_summary(task_results)
```

### Engagement Agent Responsibilities
```python
class EngagementAgent:
    def maintain_system_engagement(self):
        """
        Ensure systems remain actively engaged and processing
        """
        # Monitor engagement metrics
        engagement_metrics = collect_engagement_metrics()
        
        # Trigger interventions if needed
        if engagement_metrics['autopilot_inactive']:
            activate_autopilot_engagement_strategies()
        
        # Log and analyze engagement data
        analyze_engagement_patterns(engagement_metrics)
        
        return engagement_metrics
```

---

## Continuous Improvement Implementation

### Framework for Ongoing Enhancement
```python
def continuous_improvement_framework():
    """
    Maintains continuous system improvement and adaptation
    """
    while True:
        # Collect comprehensive system state
        system_state = gather_comprehensive_system_metrics()
        
        # Identify optimization opportunities across all dimensions
        optimization_targets = identify_system_wide_optimizations(system_state)
        
        # Apply optimizations in priority order
        for optimization_area in sorted(optimization_targets, key=lambda x: x['priority']):
            apply_system_optimization(optimization_area)
            record_optimization_outcome(optimization_area)
        
        # Schedule next optimization cycle
        time.sleep(OPTIMIZATION_INTERVAL)
```

### Pattern Recognition and Implementation
```python
def recognize_and_implement_patterns():
    """
    Recognize recurring patterns and implement improvements
    """
    # Collect operational data
    operational_data = gather_operational_data()
    
    # Analyze for patterns
    patterns = analyze_patterns(operational_data)
    
    # Implement pattern-based improvements
    for pattern in patterns:
        if should_implement_pattern(pattern):
            implement_pattern_based_improvement(pattern)
```

---

## Export Instructions

To export this comprehensive self-improving agent capability:

```bash
# Export as standalone skill
herson skills export autonomous-ai-agents > autonomous-ai-agents-skill.json

# Or install directly
herson skills install autonomous-ai-agents-skill.json

# Alternatively: Copy the skill content for distribution
# Save the complete SKILL.md content to your projects/skills/ directory
# Import into your Hermes environment
```

**Distribution Format**: This self-improving agent capability is designed to be:

- **Modular** — Each component (coordination, monitoring, learning, intelligence) can be used independently or together
- **Configurable** — Easily adjustable for different agent architectures and workflow requirements
- **Scalable** — Grows with experience and workload complexity
- **Verifiable** — Continuous validation of improvements and effectiveness

**Quick Start Setup**:

```bash
# 1. Ensure Hermes environment is running
herson doctor

# 2. Load the self-improving agent skills
herson skills install autonomous-ai-agents-skill.json

# 3. Initialize capability
herson -c "Load self-improving agent capabilities for autonomous coordination"

# 4. Verify integration
herson status autonomous-coordination
```

This self-improving agent framework provides the foundation for building sophisticated autonomous AI systems with:

- **Intelligent self-coordination** through pattern recognition and learning
- **Proactive task orchestration** using swarm intelligence principles  
- **Continuous improvement** via comprehensive self-reflection cycles
- **Robust verification** ensuring sustained effective performance
- **Cross-session knowledge persistence** for long-term system enhancement

The system automatically detects improvement opportunities, implements optimizations, and maintains ongoing performance validation through the four-stage learning framework.