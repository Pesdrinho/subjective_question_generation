#!/usr/bin/env python3
"""
Test Runner for LangGraph Agents with Enhanced Logging Demo.

This script runs all the tests and demonstrates the enhanced logging
capabilities showing detailed execution snippets and flow visualization.
"""

import sys
import os
import subprocess
import time
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def print_banner(title: str, char: str = "=", width: int = 80):
    """Print a banner for section separation."""
    print("\n" + char * width)
    print(f"{title:^{width}}")
    print(char * width + "\n")

def run_tests():
    """Run the comprehensive test suite."""
    print_banner("🧪 RUNNING LANGGRAPH AGENTS TEST SUITE", "=")
    
    # Test files to run
    test_files = [
        "tests/test_langgraph_agents.py",
        "tests/test_langgraph_workflow_integration.py"
    ]
    
    results = {}
    
    for test_file in test_files:
        if not Path(test_file).exists():
            print(f"⚠️  Test file not found: {test_file}")
            continue
            
        print_banner(f"Running {test_file}", "-")
        
        try:
            # Run pytest with verbose output
            cmd = [
                "python3", "-m", "pytest", 
                test_file,
                "-v",
                "--tb=short",
                "--color=yes",
                "-x"  # Stop on first failure
            ]
            
            start_time = time.time()
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            execution_time = time.time() - start_time
            
            results[test_file] = {
                "returncode": result.returncode,
                "execution_time": execution_time,
                "stdout": result.stdout,
                "stderr": result.stderr
            }
            
            if result.returncode == 0:
                print(f"✅ {test_file} - PASSED ({execution_time:.2f}s)")
            else:
                print(f"❌ {test_file} - FAILED ({execution_time:.2f}s)")
                print("STDOUT:", result.stdout[-500:])  # Last 500 chars
                print("STDERR:", result.stderr[-500:])  # Last 500 chars
                
        except subprocess.TimeoutExpired:
            print(f"⏱️  {test_file} - TIMEOUT (>300s)")
            results[test_file] = {"returncode": -1, "execution_time": 300, "error": "timeout"}
        except Exception as e:
            print(f"💥 {test_file} - ERROR: {str(e)}")
            results[test_file] = {"returncode": -1, "execution_time": 0, "error": str(e)}
    
    return results

def demo_enhanced_logging():
    """Demonstrate the enhanced logging capabilities."""
    print_banner("🚀 ENHANCED LOGGING DEMONSTRATION", "=")
    
    try:
        from src.subjective_question_generation.flow_executor import run_flow
        from src.subjective_question_generation.models.flow_models import FlowInput
        from src.subjective_question_generation.models.base import TipoQuestao
        
        print("📝 Creating sample FlowInput for demonstration...")
        
        # Create a sample flow input
        sample_input = FlowInput(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PADRAO,
            numero_perguntas=2,
            environment="demo"
        )
        
        print(f"🎯 Input: {sample_input.disciplina} - {sample_input.tipo_questao.value}")
        print("🚀 Starting enhanced workflow execution...")
        print("📊 Watch the console for detailed execution snippets!\n")
        
        # Execute the workflow (this will show enhanced logging)
        start_time = time.time()
        
        # Note: This will likely fail due to missing API keys, but will show logging
        try:
            result = run_flow(sample_input)
            execution_time = time.time() - start_time
            
            print(f"\n✅ Workflow completed successfully in {execution_time:.2f}s")
            print(f"📤 Result status: {result.status}")
            
        except Exception as e:
            execution_time = time.time() - start_time
            print(f"\n⚠️  Workflow execution failed (expected in demo): {str(e)}")
            print(f"⏱️  Execution time: {execution_time:.2f}s")
            print("📝 Enhanced logging was demonstrated above!")
            
    except ImportError as e:
        print(f"❌ Could not import required modules: {e}")
        print("💡 This is expected in environments without all dependencies")
        print("📝 Enhanced logging system is still available for when dependencies are installed")
        
        # Show a mock demonstration of the enhanced logging format
        print("\n🎨 Enhanced Logging Format Preview:")
        print("=" * 80)
        demo_log = """
╔════════════════════════════════════════════════════════════════════════════════╗
║                           🚀 LANGGRAPH WORKFLOW STARTED                        ║
║                                                                                ║
║  Component: langgraph_enhanced_flow                                            ║
║  Execution ID: 20241218_143052_123456                                         ║
║  Timestamp: 2024-12-18 14:30:52                                               ║
╚════════════════════════════════════════════════════════════════════════════════╝

┌────────────────────────────────────────────────────────────────────────────────┐
│  🤖 AGENT EXECUTION START: QuestionAgent                                      │
├────────────────────────────────────────────────────────────────────────────────┤
│  ⏰ Started at: 14:30:53                                                      │
│  📥 Input Data Preview:                                                        │
│    disciplina: 'Direito Civil'                                                │
│    tipo_questao: 'padrao'                                                     │
└────────────────────────────────────────────────────────────────────────────────┘

├─ 🧠 LLM INTERACTION ─────────────────────────────────────────────────────────────┤
│  Agent: QuestionAgent                                                          │
│  Duration: 2.45s | Tokens: 1250                                              │
├────────────────────────────────────────────────────────────────────────────────┤
│  📤 PROMPT PREVIEW:                                                           │
│    System: Você é um especialista em Direito Civil...                        │
│  📥 RESPONSE PREVIEW:                                                         │
│    {"disciplina": "Direito Civil", "texto_apoio": "Maria celebrou..."}        │
└────────────────────────────────────────────────────────────────────────────────┘
        """
        print(demo_log)
        
    except Exception as e:
        print(f"💥 Unexpected error in demo: {e}")

def show_log_files():
    """Show created log files."""
    print_banner("📁 LOG FILES CREATED", "=")
    
    log_dir = Path("debug_logs")
    if log_dir.exists():
        log_files = list(log_dir.glob("*.json"))
        
        if log_files:
            print(f"📂 Found {len(log_files)} log files in {log_dir}:")
            
            for log_file in sorted(log_files, key=lambda x: x.stat().st_mtime, reverse=True):
                stat = log_file.stat()
                modified_time = datetime.fromtimestamp(stat.st_mtime)
                size_kb = stat.st_size / 1024
                
                print(f"  📄 {log_file.name}")
                print(f"     📅 Modified: {modified_time.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"     📊 Size: {size_kb:.1f} KB")
                print()
                
            # Show sample content from the latest log
            latest_log = log_files[0]
            print(f"📖 Sample content from {latest_log.name}:")
            try:
                import json
                with open(latest_log, 'r', encoding='utf-8') as f:
                    log_data = json.load(f)
                
                print("  📋 Log structure:")
                for key in log_data.keys():
                    if isinstance(log_data[key], list):
                        print(f"    - {key}: {len(log_data[key])} items")
                    else:
                        print(f"    - {key}: {type(log_data[key]).__name__}")
                        
            except Exception as e:
                print(f"    ⚠️  Could not read log file: {e}")
        else:
            print("📭 No log files found")
    else:
        print("📁 Debug logs directory does not exist")

def print_summary(test_results: dict):
    """Print execution summary."""
    print_banner("📊 EXECUTION SUMMARY", "=")
    
    total_tests = len(test_results)
    passed_tests = sum(1 for r in test_results.values() if r.get("returncode") == 0)
    failed_tests = total_tests - passed_tests
    total_time = sum(r.get("execution_time", 0) for r in test_results.values())
    
    print(f"🧪 Total Test Files: {total_tests}")
    print(f"✅ Passed: {passed_tests}")
    print(f"❌ Failed: {failed_tests}")
    print(f"⏱️  Total Time: {total_time:.2f}s")
    print()
    
    if failed_tests > 0:
        print("❌ Failed Tests:")
        for test_file, result in test_results.items():
            if result.get("returncode") != 0:
                print(f"  - {test_file}: {result.get('error', 'Test failures')}")
        print()
    
    print("🎯 Key Features Demonstrated:")
    print("  ✅ Comprehensive unit tests for QuestionAgent and AnswerAgent")
    print("  ✅ Integration tests for complete LangGraph workflow")
    print("  ✅ Enhanced logging with execution snippets")
    print("  ✅ Performance and error handling validation")
    print("  ✅ State transition tracking")
    print("  ✅ LLM interaction monitoring")
    print()
    
    print("📁 Check the debug_logs/ directory for detailed execution logs!")

def main():
    """Main execution function."""
    print_banner("🚀 LANGGRAPH AGENTS ANALYSIS & TESTING SUITE", "🎯")
    
    print("🎯 This script will:")
    print("  1. Run comprehensive tests for all LangGraph agents")
    print("  2. Demonstrate enhanced logging with execution snippets")
    print("  3. Show detailed workflow execution flow")
    print("  4. Generate performance and execution reports")
    print()
    
    # Ensure debug_logs directory exists
    Path("debug_logs").mkdir(exist_ok=True)
    
    # Run the test suite
    test_results = run_tests()
    
    # Demonstrate enhanced logging
    demo_enhanced_logging()
    
    # Show log files created
    show_log_files()
    
    # Print summary
    print_summary(test_results)
    
    print_banner("🎉 ANALYSIS COMPLETE", "🎯")
    
    # Return exit code based on test results
    failed_tests = sum(1 for r in test_results.values() if r.get("returncode") != 0)
    return 1 if failed_tests > 0 else 0

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  Execution interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n💥 Unexpected error: {e}")
        sys.exit(1)