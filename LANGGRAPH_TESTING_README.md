# LangGraph Agents Testing & Enhanced Logging

## 🎯 Overview

This project includes comprehensive testing and enhanced logging for LangGraph agents that handle legal question generation. The testing suite validates agent functionality, workflow integration, and provides detailed execution monitoring.

## 🏗️ Architecture

### LangGraph Agents

1. **QuestionAgent** (`src/subjective_question_generation/langgraph_agents/question_agent.py`)
   - Generates legal questions and supporting content
   - Uses Gemini Flash LLM
   - Outputs: `QuestionCrewOutput` with questions, supporting text, and evaluation topics

2. **AnswerAgent** (`src/subjective_question_generation/langgraph_agents/answer_agent.py`)
   - Generates standardized answer patterns
   - Uses GPT-4o Mini LLM
   - Outputs: `AnswerCrewOutput` with detailed response patterns

3. **AgentFactory** (`src/subjective_question_generation/langgraph_agents/agent_factory.py`)
   - Creates and orchestrates LangGraph workflows
   - Manages state transitions between agents
   - Provides initial state creation utilities

## 🧪 Testing Suite

### Test Files

#### 1. Unit Tests (`tests/test_langgraph_agents.py`)

**QuestionAgent Tests:**
- ✅ Initialization validation
- ✅ Node creation and execution
- ✅ LLM interaction handling
- ✅ JSON parsing and cleanup
- ✅ Error handling and fallbacks
- ✅ Invalid JSON recovery

**AnswerAgent Tests:**
- ✅ Initialization validation
- ✅ Node creation and execution
- ✅ Question output dependency handling
- ✅ Response generation validation
- ✅ Error scenarios and recovery

**AgentFactory Tests:**
- ✅ Workflow creation
- ✅ Initial state generation
- ✅ Parameter validation
- ✅ Type conversion handling

#### 2. Integration Tests (`tests/test_langgraph_workflow_integration.py`)

**Workflow Integration:**
- ✅ Complete flow execution (FlowInput → FlowOutput)
- ✅ State transitions validation
- ✅ Data persistence through workflow
- ✅ Error propagation and handling
- ✅ Performance benchmarking
- ✅ Input validation and conversion

**Specialized Tests:**
- ✅ Legal document (peça) generation
- ✅ Dictionary input conversion
- ✅ LLM failure scenarios
- ✅ Logging validation
- ✅ Output structure verification

### Test Categories

- **Unit Tests** (`@pytest.mark.unit`) - Individual component testing
- **Integration Tests** (`@pytest.mark.integration`) - End-to-end workflow testing
- **Performance Tests** (`@pytest.mark.slow`) - Performance and timing validation
- **Error Handling** - Failure scenarios and recovery

## 📊 Enhanced Logging System

### Enhanced Flow Logger (`src/subjective_question_generation/logging/enhanced_flow_logger.py`)

The enhanced logging system provides rich, structured logging with visual execution flow tracking.

#### Features

**🚀 Workflow Visualization:**
```
╔════════════════════════════════════════════════════════════════════════════════╗
║                           🚀 LANGGRAPH WORKFLOW STARTED                        ║
║                                                                                ║
║  Component: langgraph_enhanced_flow                                            ║
║  Execution ID: 20241218_143052_123456                                         ║
║  Timestamp: 2024-12-18 14:30:52                                               ║
╚════════════════════════════════════════════════════════════════════════════════╝
```

**🤖 Agent Execution Tracking:**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│  🤖 AGENT EXECUTION START: QuestionAgent                                      │
├────────────────────────────────────────────────────────────────────────────────┤
│  ⏰ Started at: 14:30:53                                                      │
│  📥 Input Data Preview:                                                        │
│    disciplina: 'Direito Civil'                                                │
│    tipo_questao: 'padrao'                                                     │
│  🗂️  State Preview:                                                            │
│    current_step: 'initialized'                                                │
│    step_count: 0                                                              │
└────────────────────────────────────────────────────────────────────────────────┘
```

**🧠 LLM Interaction Monitoring:**
```
├─ 🧠 LLM INTERACTION ─────────────────────────────────────────────────────────────┤
│  Agent: QuestionAgent                                                          │
│  Duration: 2.45s | Tokens: 1250                                              │
├────────────────────────────────────────────────────────────────────────────────┤
│  📤 PROMPT PREVIEW:                                                           │
│    System: Você é um especialista em Direito Civil...                        │
│    Human: CONTEXTO: Disciplina: Direito Civil...                             │
├────────────────────────────────────────────────────────────────────────────────┤
│  📥 RESPONSE PREVIEW:                                                         │
│    ```json                                                                    │
│    {                                                                          │
│      "disciplina": "Direito Civil",                                          │
│      "texto_apoio": "Maria celebrou contrato..."                             │
└────────────────────────────────────────────────────────────────────────────────┘
```

**📈 Performance Summary:**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│  📈 AGENT PERFORMANCE SUMMARY                                                  │
├────────────────────────────────────────────────────────────────────────────────┤
│  ✅ QuestionAgent    | Time: 3.45s | Calls:  1 | Tokens: 1250                │
│  ✅ AnswerAgent      | Time: 2.12s | Calls:  1 | Tokens: 890                 │
└────────────────────────────────────────────────────────────────────────────────┘
```

#### Logging Methods

```python
# Enhanced logger usage
logger = EnhancedFlowLogger("component_name")

# Agent execution tracking
logger.log_agent_start("AgentName", input_data, state_preview)
logger.log_llm_interaction("AgentName", prompt_preview, response_preview, execution_time, token_count)
logger.log_agent_completion("AgentName", output_data, success=True)

# State transitions
logger.log_state_transition("from_step", "to_step", state_changes)

# Workflow completion
logger.log_workflow_completion(final_output, total_time, success=True)
```

#### Log File Structure

**JSON Log Files** (`debug_logs/langgraph_execution_*.json`):
```json
{
  "execution_start": "2024-12-18T14:30:52.123456",
  "component": "langgraph_enhanced_flow",
  "execution_id": "20241218_143052_123456",
  "entries": [
    {
      "timestamp": "2024-12-18T14:30:52.234567",
      "level": "INFO",
      "component": "langgraph_enhanced_flow",
      "function": "workflow_start",
      "message": "🚀 Enhanced LangGraph workflow started",
      "data": {...},
      "execution_id": "20241218_143052_123456",
      "step_id": "workflow_start_1"
    }
  ]
}
```

**Execution Reports** (`debug_logs/execution_report_*.json`):
```json
{
  "report_metadata": {
    "generated_at": "2024-12-18T14:35:52.123456",
    "execution_id": "20241218_143052_123456",
    "component": "langgraph_enhanced_flow"
  },
  "execution_summary": {
    "total_agents": 2,
    "total_llm_calls": 2,
    "total_tokens": 2140,
    "execution_snippets": [...],
    "state_history": [...],
    "agent_metrics": {...}
  }
}
```

## 🚀 Running Tests

### Quick Start

```bash
# Run the comprehensive test suite with enhanced logging demo
python test_runner.py
```

### Individual Test Commands

```bash
# Run unit tests only
pytest tests/test_langgraph_agents.py -v

# Run integration tests only
pytest tests/test_langgraph_workflow_integration.py -v

# Run performance tests
pytest tests/ -v -m slow

# Run specific test categories
pytest tests/ -v -m unit
pytest tests/ -v -m integration
```

### Test Configuration

Tests are configured via `pytest.ini`:
```ini
[tool:pytest]
testpaths = tests
addopts = -v --tb=short --color=yes
markers =
    unit: Unit tests
    integration: Integration tests
    slow: Performance tests
```

## 📁 Output Files

### Generated During Testing

1. **Log Files** (`debug_logs/`)
   - `langgraph_execution_*.json` - Detailed execution logs
   - `execution_report_*.json` - Performance and metrics reports

2. **Test Outputs** (`tests/outputs/`)
   - Test result artifacts
   - Mock response samples
   - Performance benchmarks

## 🔍 Key Test Scenarios

### 1. Successful Workflow Execution
- Valid input processing
- Proper state transitions
- Expected output generation
- Performance within thresholds

### 2. Error Handling
- LLM API failures
- Invalid JSON responses
- Missing dependencies
- Network timeouts

### 3. Edge Cases
- Empty or malformed inputs
- Large response handling
- Rate limiting scenarios
- Memory constraints

### 4. Integration Points
- State persistence across agents
- Data transformation validation
- Error propagation
- Logging consistency

## 🛠️ Development Guidelines

### Adding New Tests

1. **Unit Tests**: Test individual agent methods
```python
def test_new_agent_feature(self):
    agent = MyAgent()
    result = agent.new_feature(input_data)
    assert result.is_valid()
```

2. **Integration Tests**: Test complete workflows
```python
@pytest.mark.integration
def test_new_workflow_scenario(self):
    workflow = create_workflow()
    result = workflow.invoke(initial_state)
    assert result["success"] == True
```

3. **Enhanced Logging**: Add detailed logging
```python
logger = EnhancedFlowLogger("test_component")
logger.log_agent_start("TestAgent", input_data, state_preview)
# ... test execution ...
logger.log_agent_completion("TestAgent", output_data, success=True)
```

### Mock Strategies

- **LLM Responses**: Mock with realistic JSON structures
- **External APIs**: Use fixtures for consistent testing
- **Time-based Tests**: Mock time.time() for deterministic results
- **File Operations**: Use temporary directories

## 📈 Performance Metrics

### Benchmarks

- **Agent Initialization**: < 1.0s
- **Workflow Creation**: < 2.0s
- **Complete Execution**: < 10.0s (with mocks)
- **Memory Usage**: < 500MB peak

### Monitoring

- Token usage tracking
- Execution time measurement
- Memory consumption profiling
- Error rate monitoring

## 🔧 Troubleshooting

### Common Issues

1. **Missing Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Import Errors**
   - Verify PYTHONPATH includes src/
   - Check module structure

3. **API Key Issues**
   - Tests use mocks by default
   - Real API keys only needed for integration testing

4. **Performance Issues**
   - Use `-m "not slow"` to skip performance tests
   - Check system resources

### Debug Mode

Enable debug logging:
```python
import logging
logging.getLogger().setLevel(logging.DEBUG)
```

## 📚 References

- [LangGraph Documentation](https://python.langchain.com/docs/langgraph)
- [Pytest Documentation](https://docs.pytest.org/)
- [Python Logging Best Practices](https://docs.python.org/3/howto/logging.html)

## 🤝 Contributing

1. Add tests for all new features
2. Ensure logging coverage for new agents
3. Update documentation for new functionality
4. Run full test suite before committing
5. Follow existing patterns and conventions

---

**🎉 Happy Testing!** 

This comprehensive testing and logging system ensures robust, maintainable, and observable LangGraph agent workflows.