"""
Enhanced Flow Logger for LangGraph agents with detailed execution snippets.

Provides rich logging with LLM output previews, state transitions,
and execution flow visualization for debugging and monitoring.
"""

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
import textwrap
import re

from .json_logger import JSONFlowLogger, LogEntry

@dataclass
class ExecutionSnippet:
    """Snippet of execution for detailed logging."""
    agent_name: str
    step_name: str
    input_preview: str
    output_preview: str
    execution_time: float
    token_count: Optional[int] = None
    error: Optional[str] = None

class EnhancedFlowLogger(JSONFlowLogger):
    """
    Enhanced logger for LangGraph workflows with detailed execution snippets.
    
    Extends JSONFlowLogger to provide:
    - LLM output previews
    - State transition tracking
    - Execution flow visualization
    - Performance metrics
    - Error context
    """
    
    def __init__(self, component_name: str = "langgraph_enhanced_flow"):
        super().__init__(component_name)
        self.execution_snippets: List[ExecutionSnippet] = []
        self.state_history: List[Dict[str, Any]] = []
        self.agent_metrics: Dict[str, Dict[str, Any]] = {}
        
        # Enhanced console formatting
        self._setup_enhanced_console_logging()
        
        # Log enhanced initialization
        self.log_workflow_start()
    
    def _setup_enhanced_console_logging(self):
        """Setup enhanced console formatting with colors and structure."""
        # Clear existing handlers
        for handler in self.console_logger.handlers[:]:
            self.console_logger.removeHandler(handler)
        
        # Create new enhanced formatter
        handler = logging.StreamHandler()
        
        # Enhanced formatter with better structure
        formatter = logging.Formatter(
            '\n' + '='*80 + '\n'
            '🚀 %(asctime)s | %(levelname)-8s | %(name)s\n'
            '%(message)s\n'
            + '='*80
        )
        handler.setFormatter(formatter)
        self.console_logger.addHandler(handler)
        self.console_logger.setLevel(logging.INFO)
    
    def log_workflow_start(self):
        """Log the start of a workflow with banner."""
        banner = f"""
╔════════════════════════════════════════════════════════════════════════════════╗
║                           🚀 LANGGRAPH WORKFLOW STARTED                        ║
║                                                                                ║
║  Component: {self.component:<50}                        ║
║  Execution ID: {self.execution_id:<40}                        ║
║  Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S'):<50}                        ║
╚════════════════════════════════════════════════════════════════════════════════╝
        """
        
        self.console_logger.info(banner)
        self.log_step("workflow_start", "🚀 Enhanced LangGraph workflow started", {
            "component": self.component,
            "execution_id": self.execution_id,
            "enhanced_logging": True
        })
    
    def log_agent_start(self, agent_name: str, input_data: Dict[str, Any], state_preview: Dict[str, Any]):
        """
        Log the start of an agent execution with input preview.
        
        Args:
            agent_name: Name of the agent (e.g., 'QuestionAgent', 'AnswerAgent')
            input_data: Input data being passed to the agent
            state_preview: Preview of current state
        """
        start_time = time.time()
        
        # Create readable input preview
        input_preview = self._create_data_preview(input_data, "INPUT")
        state_preview_str = self._create_data_preview(state_preview, "STATE")
        
        banner = f"""
┌────────────────────────────────────────────────────────────────────────────────┐
│  🤖 AGENT EXECUTION START: {agent_name:<45}                 │
├────────────────────────────────────────────────────────────────────────────────┤
│  ⏰ Started at: {datetime.now().strftime('%H:%M:%S'):<50}                     │
│  📥 Input Data Preview:                                                        │
{self._format_preview_for_box(input_preview)}
│  🗂️  State Preview:                                                            │
{self._format_preview_for_box(state_preview_str)}
└────────────────────────────────────────────────────────────────────────────────┘
        """
        
        self.console_logger.info(banner)
        
        # Store start time for metrics
        if agent_name not in self.agent_metrics:
            self.agent_metrics[agent_name] = {}
        self.agent_metrics[agent_name]['start_time'] = start_time
        
        self.log_step(f"{agent_name}_start", f"🤖 {agent_name} execution started", {
            "agent": agent_name,
            "input_keys": list(input_data.keys()) if input_data else [],
            "state_keys": list(state_preview.keys()) if state_preview else [],
            "start_time": start_time
        })
    
    def log_llm_interaction(self, agent_name: str, prompt_preview: str, response_preview: str, 
                           execution_time: float, token_count: Optional[int] = None):
        """
        Log LLM interaction with previews of prompt and response.
        
        Args:
            agent_name: Name of the agent making the LLM call
            prompt_preview: Preview of the prompt sent to LLM
            response_preview: Preview of the LLM response
            execution_time: Time taken for LLM call
            token_count: Number of tokens used (if available)
        """
        llm_banner = f"""
├─ 🧠 LLM INTERACTION ─────────────────────────────────────────────────────────────┤
│  Agent: {agent_name:<65}                      │
│  Duration: {execution_time:.2f}s{f' | Tokens: {token_count}' if token_count else '':<50}                      │
├────────────────────────────────────────────────────────────────────────────────┤
│  📤 PROMPT PREVIEW:                                                           │
{self._format_preview_for_box(prompt_preview[:300] + '...' if len(prompt_preview) > 300 else prompt_preview)}
├────────────────────────────────────────────────────────────────────────────────┤
│  📥 RESPONSE PREVIEW:                                                         │
{self._format_preview_for_box(response_preview[:400] + '...' if len(response_preview) > 400 else response_preview)}
└────────────────────────────────────────────────────────────────────────────────┘
        """
        
        self.console_logger.info(llm_banner)
        
        # Store LLM metrics
        if agent_name not in self.agent_metrics:
            self.agent_metrics[agent_name] = {}
        if 'llm_calls' not in self.agent_metrics[agent_name]:
            self.agent_metrics[agent_name]['llm_calls'] = []
        
        self.agent_metrics[agent_name]['llm_calls'].append({
            'execution_time': execution_time,
            'token_count': token_count,
            'timestamp': datetime.now().isoformat()
        })
        
        self.log_step(f"{agent_name}_llm", f"🧠 LLM interaction for {agent_name}", {
            "agent": agent_name,
            "execution_time": execution_time,
            "token_count": token_count,
            "prompt_length": len(prompt_preview),
            "response_length": len(response_preview)
        })
    
    def log_agent_completion(self, agent_name: str, output_data: Dict[str, Any], 
                           success: bool = True, error: Optional[str] = None):
        """
        Log agent completion with output preview and metrics.
        
        Args:
            agent_name: Name of the completed agent
            output_data: Output data from the agent
            success: Whether the agent executed successfully
            error: Error message if failed
        """
        end_time = time.time()
        start_time = self.agent_metrics.get(agent_name, {}).get('start_time', end_time)
        total_time = end_time - start_time
        
        # Update metrics
        self.agent_metrics[agent_name]['end_time'] = end_time
        self.agent_metrics[agent_name]['total_time'] = total_time
        self.agent_metrics[agent_name]['success'] = success
        self.agent_metrics[agent_name]['error'] = error
        
        status_emoji = "✅" if success else "❌"
        status_text = "SUCCESS" if success else "FAILED"
        
        output_preview = self._create_data_preview(output_data, "OUTPUT") if success else f"ERROR: {error}"
        
        completion_banner = f"""
┌────────────────────────────────────────────────────────────────────────────────┐
│  {status_emoji} AGENT EXECUTION {status_text}: {agent_name:<40}                  │
├────────────────────────────────────────────────────────────────────────────────┤
│  ⏱️  Total Duration: {total_time:.2f}s{' '*50}                                   │
│  📤 Output Preview:                                                           │
{self._format_preview_for_box(output_preview)}
└────────────────────────────────────────────────────────────────────────────────┘
        """
        
        self.console_logger.info(completion_banner)
        
        # Create execution snippet
        snippet = ExecutionSnippet(
            agent_name=agent_name,
            step_name="execution",
            input_preview="See agent start log",
            output_preview=output_preview[:200],
            execution_time=total_time,
            token_count=self._calculate_total_tokens(agent_name),
            error=error
        )
        self.execution_snippets.append(snippet)
        
        self.log_step(f"{agent_name}_complete", f"{status_emoji} {agent_name} execution {status_text.lower()}", {
            "agent": agent_name,
            "success": success,
            "total_time": total_time,
            "error": error,
            "output_keys": list(output_data.keys()) if output_data else []
        })
    
    def log_state_transition(self, from_step: str, to_step: str, state_changes: Dict[str, Any]):
        """
        Log state transitions during workflow execution.
        
        Args:
            from_step: Previous step name
            to_step: New step name
            state_changes: Changes made to the state
        """
        transition_banner = f"""
├─ 🔄 STATE TRANSITION ────────────────────────────────────────────────────────────┤
│  From: {from_step:<30} ➜ To: {to_step:<30}                      │
├────────────────────────────────────────────────────────────────────────────────┤
│  📋 State Changes:                                                            │
{self._format_preview_for_box(self._create_data_preview(state_changes, "CHANGES"))}
└────────────────────────────────────────────────────────────────────────────────┘
        """
        
        self.console_logger.info(transition_banner)
        
        # Track state history
        self.state_history.append({
            'timestamp': datetime.now().isoformat(),
            'from_step': from_step,
            'to_step': to_step,
            'changes': state_changes
        })
        
        self.log_step("state_transition", f"🔄 State transition: {from_step} → {to_step}", {
            "from_step": from_step,
            "to_step": to_step,
            "changes": state_changes
        })
    
    def log_workflow_completion(self, final_output: Dict[str, Any], total_time: float, success: bool = True):
        """
        Log workflow completion with summary and metrics.
        
        Args:
            final_output: Final workflow output
            total_time: Total execution time
            success: Whether workflow completed successfully
        """
        status_emoji = "🎉" if success else "💥"
        status_text = "COMPLETED SUCCESSFULLY" if success else "FAILED"
        
        # Calculate summary metrics
        total_agents = len(self.agent_metrics)
        total_llm_calls = sum(len(metrics.get('llm_calls', [])) for metrics in self.agent_metrics.values())
        total_tokens = sum(self._calculate_total_tokens(agent) for agent in self.agent_metrics.keys())
        
        output_preview = self._create_data_preview(final_output, "FINAL OUTPUT")
        
        summary_banner = f"""
╔════════════════════════════════════════════════════════════════════════════════╗
║  {status_emoji} WORKFLOW {status_text:<50}                        ║
║                                                                                ║
║  📊 EXECUTION SUMMARY:                                                         ║
║  ├─ Total Duration: {total_time:.2f}s{' '*53}                                ║
║  ├─ Agents Executed: {total_agents}{' '*60}                                   ║
║  ├─ LLM Calls: {total_llm_calls}{' '*64}                                      ║
║  └─ Total Tokens: {total_tokens or 'N/A'}{' '*58}                             ║
║                                                                                ║
║  📤 FINAL OUTPUT PREVIEW:                                                      ║
{self._format_summary_for_box(output_preview)}
╚════════════════════════════════════════════════════════════════════════════════╝
        """
        
        self.console_logger.info(summary_banner)
        
        # Log detailed metrics
        self._log_agent_performance_summary()
        
        self.log_step("workflow_complete", f"{status_emoji} Workflow {status_text.lower()}", {
            "success": success,
            "total_time": total_time,
            "total_agents": total_agents,
            "total_llm_calls": total_llm_calls,
            "total_tokens": total_tokens,
            "final_output_keys": list(final_output.keys()) if final_output else []
        })
    
    def _create_data_preview(self, data: Any, label: str) -> str:
        """Create a readable preview of data."""
        if data is None:
            return f"{label}: None"
        
        if isinstance(data, dict):
            preview_items = []
            for key, value in list(data.items())[:5]:  # Show first 5 items
                if isinstance(value, str):
                    value_preview = value[:50] + "..." if len(value) > 50 else value
                    preview_items.append(f"  {key}: '{value_preview}'")
                else:
                    preview_items.append(f"  {key}: {type(value).__name__}")
            
            if len(data) > 5:
                preview_items.append(f"  ... and {len(data) - 5} more items")
            
            return f"{label}:\n" + "\n".join(preview_items)
        
        elif isinstance(data, str):
            preview = data[:200] + "..." if len(data) > 200 else data
            return f"{label}: {preview}"
        
        else:
            return f"{label}: {type(data).__name__} - {str(data)[:100]}"
    
    def _format_preview_for_box(self, preview: str) -> str:
        """Format preview text to fit within box borders."""
        lines = preview.split('\n')
        formatted_lines = []
        
        for line in lines:
            if len(line) <= 74:  # Fit within box
                formatted_lines.append(f"│  {line:<74}│")
            else:
                # Wrap long lines
                wrapped = textwrap.fill(line, width=70)
                for wrapped_line in wrapped.split('\n'):
                    formatted_lines.append(f"│  {wrapped_line:<74}│")
        
        return "\n".join(formatted_lines)
    
    def _format_summary_for_box(self, preview: str) -> str:
        """Format summary text for the final box."""
        lines = preview.split('\n')
        formatted_lines = []
        
        for line in lines:
            if len(line) <= 74:
                formatted_lines.append(f"║  {line:<74}║")
            else:
                wrapped = textwrap.fill(line, width=70)
                for wrapped_line in wrapped.split('\n'):
                    formatted_lines.append(f"║  {wrapped_line:<74}║")
        
        return "\n".join(formatted_lines)
    
    def _calculate_total_tokens(self, agent_name: str) -> int:
        """Calculate total tokens used by an agent."""
        llm_calls = self.agent_metrics.get(agent_name, {}).get('llm_calls', [])
        return sum(call.get('token_count', 0) for call in llm_calls if call.get('token_count'))
    
    def _log_agent_performance_summary(self):
        """Log detailed performance summary for each agent."""
        if not self.agent_metrics:
            return
        
        performance_summary = """
┌────────────────────────────────────────────────────────────────────────────────┐
│  📈 AGENT PERFORMANCE SUMMARY                                                  │
├────────────────────────────────────────────────────────────────────────────────┤
"""
        
        for agent_name, metrics in self.agent_metrics.items():
            total_time = metrics.get('total_time', 0)
            llm_calls = len(metrics.get('llm_calls', []))
            total_tokens = self._calculate_total_tokens(agent_name)
            success = metrics.get('success', False)
            
            status_icon = "✅" if success else "❌"
            
            agent_line = f"│  {status_icon} {agent_name:<20} | Time: {total_time:.2f}s | Calls: {llm_calls:>2} | Tokens: {total_tokens or 'N/A':<5} │"
            performance_summary += f"\n{agent_line}"
        
        performance_summary += "\n└────────────────────────────────────────────────────────────────────────────────┘"
        
        self.console_logger.info(performance_summary)
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get complete execution summary for analysis."""
        return {
            "execution_id": self.execution_id,
            "component": self.component,
            "execution_snippets": [asdict(snippet) for snippet in self.execution_snippets],
            "state_history": self.state_history,
            "agent_metrics": self.agent_metrics,
            "total_agents": len(self.agent_metrics),
            "total_llm_calls": sum(len(metrics.get('llm_calls', [])) for metrics in self.agent_metrics.values()),
            "total_tokens": sum(self._calculate_total_tokens(agent) for agent in self.agent_metrics.keys())
        }
    
    def save_execution_report(self, output_dir: Optional[Path] = None) -> Path:
        """
        Save detailed execution report to file.
        
        Args:
            output_dir: Directory to save report (defaults to debug_logs)
            
        Returns:
            Path to saved report file
        """
        if output_dir is None:
            output_dir = Path("debug_logs")
        
        output_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = output_dir / f"execution_report_{timestamp}.json"
        
        report_data = {
            "report_metadata": {
                "generated_at": datetime.now().isoformat(),
                "execution_id": self.execution_id,
                "component": self.component
            },
            "execution_summary": self.get_execution_summary(),
            "detailed_logs": {
                "log_file": str(self.log_file),
                "total_log_entries": self.step_counter
            }
        }
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False, default=str)
        
        self.log_step("report_saved", f"📊 Execution report saved to {report_file}", {
            "report_file": str(report_file),
            "report_size": report_file.stat().st_size if report_file.exists() else 0
        })
        
        return report_file