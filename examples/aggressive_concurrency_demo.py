"""
examples/aggressive_concurrency_demo.py

Advanced demo script showcasing aggressive concurrent processing with intelligent fallback mechanisms.
Demonstrates dynamic concurrency adjustment, rate limiting, and recovery patterns.
"""

import asyncio
import time
import logging
from pathlib import Path
from typing import List, Tuple
import random

# Add src to path for imports
import sys
sys.path.append(str(Path(__file__).parent.parent / "src"))
sys.path.append(str(Path(__file__).parent.parent))

from utils.concurrent_manager import ConcurrentProcessingManager, RateLimitStrategy
from config.models import ModelProvider

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def simulate_llm_request(provider: str, model: str, delay: float = 1.0, fail_rate: float = 0.0) -> str:
    """Simulate an LLM request with optional failure rate."""
    logger.info(f"🚀 Starting {provider}:{model} request (simulated delay: {delay}s)")
    
    # Random failure simulation
    if random.random() < fail_rate:
        await asyncio.sleep(0.1)  # Brief delay before failure
        if random.random() < 0.7:  # 70% chance of rate limit error
            raise Exception("Rate limit exceeded - too many requests")
        else:
            raise Exception("Service temporarily unavailable")
    
    await asyncio.sleep(delay)
    logger.info(f"✅ Completed {provider}:{model} request")
    return f"Response from {provider}:{model}"


async def demo_aggressive_concurrency():
    """Demo aggressive concurrency with high limits."""
    logger.info("\n" + "=" * 60)
    logger.info("🚀 DEMO 1: Aggressive Concurrency (8 global, 4 per provider)")
    logger.info("=" * 60)
    
    manager = ConcurrentProcessingManager()
    
    # Create many tasks to test aggressive concurrency
    tasks = []
    task_names = []
    
    # 3 providers × 3 tasks each = 9 total tasks
    providers = [ModelProvider.ANTHROPIC, ModelProvider.OPENAI, ModelProvider.GOOGLE]
    models = ["model-1", "model-2", "model-3"]
    
    for provider in providers:
        for model in models:
            task_name = f"{provider.value}:{model}"
            
            # Create task with random delay
            delay = random.uniform(0.5, 1.5)
            task_func = lambda p=provider.value, m=model, d=delay: simulate_llm_request(p, m, d)
            
            tasks.append((provider, task_func))
            task_names.append(task_name)
    
    logger.info(f"📋 Executing {len(tasks)} tasks with aggressive concurrency...")
    logger.info("💡 Should see multiple tasks starting simultaneously")
    
    start_time = time.time()
    results = await manager.execute_with_concurrency_control(tasks, task_names)
    execution_time = time.time() - start_time
    
    successful = len([r for r in results if r])
    failed = len([r for r in results if not r])
    
    logger.info(f"📊 Results in {execution_time:.2f}s:")
    logger.info(f"  ✅ Successful: {successful}")
    logger.info(f"  ❌ Failed: {failed}")
    
    # Show detailed status
    status = manager.get_provider_status()
    logger.info("\n📊 Provider Status:")
    for provider, info in status.items():
        if provider != "global":
            logger.info(f"  {provider}: {info['current_limit']}/{info['original_limit']} limit, "
                       f"level {info['backoff_level']}, strategy {info['current_strategy']}")


async def demo_rate_limit_fallback():
    """Demo rate limit detection and dynamic fallback."""
    logger.info("\n" + "=" * 60)
    logger.info("🚀 DEMO 2: Rate Limit Fallback & Recovery")
    logger.info("=" * 60)
    
    manager = ConcurrentProcessingManager()
    
    # Phase 1: Trigger rate limits
    logger.info("📋 Phase 1: Triggering rate limits with high failure rate...")
    
    tasks = []
    task_names = []
    
    # Create tasks with high failure rate for OpenAI
    for i in range(6):
        task_name = f"OpenAI:gpt-4o-{i}"
        task_func = lambda: simulate_llm_request("OpenAI", f"gpt-4o-{i}", 0.5, fail_rate=0.8)
        tasks.append((ModelProvider.OPENAI, task_func))
        task_names.append(task_name)
    
    start_time = time.time()
    results1 = await manager.execute_with_concurrency_control(tasks, task_names)
    
    logger.info(f"Phase 1 completed in {time.time() - start_time:.2f}s")
    
    # Show status after rate limits
    status = manager.get_provider_status()
    openai_status = status.get("openai", {})
    logger.info(f"📊 OpenAI after rate limits: {openai_status['current_limit']}/{openai_status['original_limit']} "
               f"(level {openai_status['backoff_level']}, {openai_status['consecutive_rate_limits']} consecutive)")
    
    # Phase 2: Recovery with successful requests
    logger.info("\n📋 Phase 2: Recovery with successful requests...")
    
    tasks = []
    task_names = []
    
    # Create tasks with low failure rate
    for i in range(4):
        task_name = f"OpenAI:gpt-4o-recovery-{i}"
        task_func = lambda i=i: simulate_llm_request("OpenAI", f"gpt-4o-recovery-{i}", 0.3, fail_rate=0.0)
        tasks.append((ModelProvider.OPENAI, task_func))
        task_names.append(task_name)
    
    start_time = time.time()
    results2 = await manager.execute_with_concurrency_control(tasks, task_names)
    
    logger.info(f"Phase 2 completed in {time.time() - start_time:.2f}s")
    
    # Show status after recovery
    status = manager.get_provider_status()
    openai_status = status.get("openai", {})
    logger.info(f"📊 OpenAI after recovery: {openai_status['current_limit']}/{openai_status['original_limit']} "
               f"(level {openai_status['backoff_level']}, {openai_status['consecutive_rate_limits']} consecutive)")


async def demo_mixed_stability():
    """Demo mixed provider stability - some stable, some unstable."""
    logger.info("\n" + "=" * 60)
    logger.info("🚀 DEMO 3: Mixed Provider Stability")
    logger.info("=" * 60)
    
    manager = ConcurrentProcessingManager()
    
    tasks = []
    task_names = []
    
    # Anthropic: Very stable (0% failure)
    for i in range(4):
        task_name = f"Anthropic:claude-stable-{i}"
        task_func = lambda i=i: simulate_llm_request("Anthropic", f"claude-stable-{i}", 0.8, fail_rate=0.0)
        tasks.append((ModelProvider.ANTHROPIC, task_func))
        task_names.append(task_name)
    
    # OpenAI: Moderately unstable (30% failure)
    for i in range(4):
        task_name = f"OpenAI:gpt-unstable-{i}"
        task_func = lambda i=i: simulate_llm_request("OpenAI", f"gpt-unstable-{i}", 0.6, fail_rate=0.3)
        tasks.append((ModelProvider.OPENAI, task_func))
        task_names.append(task_name)
    
    # Google: Very unstable (60% failure)
    for i in range(4):
        task_name = f"Google:gemini-unstable-{i}"
        task_func = lambda i=i: simulate_llm_request("Google", f"gemini-unstable-{i}", 0.7, fail_rate=0.6)
        tasks.append((ModelProvider.GOOGLE, task_func))
        task_names.append(task_name)
    
    logger.info(f"📋 Executing {len(tasks)} tasks with mixed stability...")
    logger.info("💡 Anthropic: stable, OpenAI: moderate, Google: unstable")
    
    start_time = time.time()
    results = await manager.execute_with_concurrency_control(tasks, task_names)
    execution_time = time.time() - start_time
    
    successful = len([r for r in results if r])
    failed = len([r for r in results if not r])
    
    logger.info(f"📊 Results in {execution_time:.2f}s:")
    logger.info(f"  ✅ Successful: {successful}")
    logger.info(f"  ❌ Failed: {failed}")
    
    # Show comparative status
    status = manager.get_provider_status()
    logger.info("\n📊 Provider Comparison:")
    for provider, info in status.items():
        if provider != "global":
            logger.info(f"  {provider}: {info['current_limit']}/{info['original_limit']} limit, "
                       f"level {info['backoff_level']}, {info['consecutive_rate_limits']} rate limits")


async def demo_performance_comparison():
    """Demo performance comparison: aggressive vs conservative."""
    logger.info("\n" + "=" * 60)
    logger.info("🚀 DEMO 4: Performance Comparison")
    logger.info("=" * 60)
    
    # Test with current aggressive settings
    logger.info("📋 Testing with aggressive concurrency (8 global, 4 per provider)...")
    
    manager_aggressive = ConcurrentProcessingManager()
    
    # Create identical tasks for both tests
    def create_test_tasks():
        tasks = []
        task_names = []
        providers = [ModelProvider.ANTHROPIC, ModelProvider.OPENAI, ModelProvider.GOOGLE]
        
        for provider in providers:
            for i in range(3):
                task_name = f"{provider.value}:test-{i}"
                delay = random.uniform(1.0, 2.0)
                task_func = lambda p=provider.value, i=i, d=delay: simulate_llm_request(p, f"test-{i}", d, fail_rate=0.1)
                tasks.append((provider, task_func))
                task_names.append(task_name)
        
        return tasks, task_names
    
    # Aggressive test
    tasks, task_names = create_test_tasks()
    start_time = time.time()
    results_aggressive = await manager_aggressive.execute_with_concurrency_control(tasks, task_names)
    time_aggressive = time.time() - start_time
    
    successful_aggressive = len([r for r in results_aggressive if r])
    
    logger.info(f"📊 Aggressive Results:")
    logger.info(f"  ⏱️  Time: {time_aggressive:.2f}s")
    logger.info(f"  ✅ Successful: {successful_aggressive}/{len(tasks)}")
    
    # Show final status
    status = manager_aggressive.get_provider_status()
    logger.info("\n📊 Final Provider Status:")
    for provider, info in status.items():
        if provider != "global":
            logger.info(f"  {provider}: {info['current_limit']}/{info['original_limit']} limit, "
                       f"strategy {info['current_strategy']}, level {info['backoff_level']}")
    
    logger.info(f"\n🎯 Performance with aggressive concurrency and smart fallback:")
    logger.info(f"  - High initial concurrency for speed")
    logger.info(f"  - Dynamic reduction on rate limits")
    logger.info(f"  - Gradual recovery when stable")
    logger.info(f"  - Per-provider adaptation")


async def main():
    """Run all demos."""
    logger.info("🚀 Starting Aggressive Concurrency Demos with Fallback")
    logger.info("=" * 60)
    
    try:
        # Run all demos
        await demo_aggressive_concurrency()
        await demo_rate_limit_fallback()
        await demo_mixed_stability()
        await demo_performance_comparison()
        
        logger.info("\n" + "=" * 60)
        logger.info("🎉 All aggressive concurrency demos completed successfully!")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"❌ Demo execution failed: {e}")
        raise


if __name__ == "__main__":
    # Run the demos
    asyncio.run(main())
