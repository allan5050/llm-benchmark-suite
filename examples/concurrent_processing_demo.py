"""
examples/concurrent_processing_demo.py

Demo script showcasing the intelligent concurrent processing capabilities.
Demonstrates parallel execution across providers, rate limiting, and fallback logic.
"""

import asyncio
import time
import logging
from pathlib import Path
from typing import List, Tuple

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


async def simulate_llm_request(provider: str, model: str, delay: float = 1.0) -> str:
    """
    Simulate an LLM API request with configurable delay.
    
    Args:
        provider: Provider name for logging
        model: Model name for logging
        delay: Simulated processing time
        
    Returns:
        Simulated response
    """
    logger.info(f"🚀 Starting {provider}:{model} request (simulated delay: {delay}s)")
    await asyncio.sleep(delay)
    logger.info(f"✅ Completed {provider}:{model} request")
    return f"Response from {provider}:{model}"


async def simulate_rate_limited_request(provider: str, model: str) -> str:
    """
    Simulate a rate-limited request that will trigger fallback logic.
    
    Args:
        provider: Provider name for logging
        model: Model name for logging
        
    Returns:
        Simulated response or raises rate limit error
    """
    logger.info(f"🚀 Starting {provider}:{model} request (will be rate limited)")
    await asyncio.sleep(0.1)  # Small delay to simulate API call
    
    # Simulate rate limit error
    raise Exception("Rate limit exceeded - too many requests")


async def demo_basic_concurrent_processing():
    """Demo basic concurrent processing across multiple providers."""
    logger.info("=" * 60)
    logger.info("🚀 DEMO 1: Basic Concurrent Processing")
    logger.info("=" * 60)
    
    # Create concurrent manager
    manager = ConcurrentProcessingManager()
    
    # Create tasks for different providers
    tasks = [
        (ModelProvider.ANTHROPIC, lambda: simulate_llm_request("Anthropic", "claude-3-sonnet", 2.0)),
        (ModelProvider.OPENAI, lambda: simulate_llm_request("OpenAI", "gpt-4o", 1.5)),
        (ModelProvider.GOOGLE, lambda: simulate_llm_request("Google", "gemini-2.0", 1.0)),
    ]
    
    task_names = [
        "Anthropic:claude-3-sonnet",
        "OpenAI:gpt-4o", 
        "Google:gemini-2.0"
    ]
    
    logger.info("📋 Executing 3 providers concurrently...")
    start_time = time.time()
    
    try:
        results = await manager.execute_with_concurrency_control(tasks, task_names)
        duration = time.time() - start_time
        
        logger.info(f"📊 Results received in {duration:.2f}s:")
        for i, result in enumerate(results):
            if result:
                logger.info(f"  ✅ {task_names[i]}: {result}")
            else:
                logger.info(f"  ❌ {task_names[i]}: Failed")
        
        # Show provider status
        logger.info("\n📊 Provider Status:")
        status = manager.get_provider_status()
        for provider, provider_status in status.items():
            if provider != "global":
                logger.info(f"  {provider}: {provider_status['current_strategy']} strategy, "
                          f"{provider_status['active_requests']} active requests")
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")


async def demo_mixed_provider_tasks():
    """Demo processing multiple tasks per provider concurrently."""
    logger.info("\n" + "=" * 60)
    logger.info("🚀 DEMO 2: Mixed Provider Tasks (Multiple per Provider)")
    logger.info("=" * 60)
    
    manager = ConcurrentProcessingManager()
    
    # Create multiple tasks per provider to test per-provider concurrency
    tasks = [
        # Anthropic tasks
        (ModelProvider.ANTHROPIC, lambda: simulate_llm_request("Anthropic", "claude-3-sonnet", 1.0)),
        (ModelProvider.ANTHROPIC, lambda: simulate_llm_request("Anthropic", "claude-3-haiku", 0.8)),
        
        # OpenAI tasks  
        (ModelProvider.OPENAI, lambda: simulate_llm_request("OpenAI", "gpt-4o", 1.2)),
        (ModelProvider.OPENAI, lambda: simulate_llm_request("OpenAI", "gpt-4o-mini", 0.6)),
        
        # Google tasks
        (ModelProvider.GOOGLE, lambda: simulate_llm_request("Google", "gemini-2.0", 1.1)),
        (ModelProvider.GOOGLE, lambda: simulate_llm_request("Google", "gemini-1.5", 0.9)),
    ]
    
    task_names = [
        "Anthropic:claude-3-sonnet",
        "Anthropic:claude-3-haiku",
        "OpenAI:gpt-4o",
        "OpenAI:gpt-4o-mini", 
        "Google:gemini-2.0",
        "Google:gemini-1.5"
    ]
    
    logger.info("📋 Executing 6 tasks across 3 providers...")
    logger.info("💡 Each provider can handle up to 2 concurrent requests")
    
    start_time = time.time()
    
    try:
        results = await manager.execute_with_concurrency_control(tasks, task_names)
        duration = time.time() - start_time
        
        logger.info(f"📊 Results received in {duration:.2f}s:")
        for i, result in enumerate(results):
            if result:
                logger.info(f"  ✅ {task_names[i]}: {result}")
            else:
                logger.info(f"  ❌ {task_names[i]}: Failed")
        
        # Show detailed provider status
        logger.info("\n📊 Detailed Provider Status:")
        status = manager.get_provider_status()
        for provider, provider_status in status.items():
            if provider != "global":
                logger.info(f"  {provider}:")
                logger.info(f"    - Strategy: {provider_status['current_strategy']}")
                logger.info(f"    - Active Requests: {provider_status['active_requests']}")
                logger.info(f"    - Consecutive Rate Limits: {provider_status['consecutive_rate_limits']}")
                logger.info(f"    - Recent Rate Limits: {provider_status['recent_rate_limits']}")
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")


async def demo_rate_limit_handling():
    """Demo rate limit handling and fallback logic."""
    logger.info("\n" + "=" * 60)
    logger.info("🚀 DEMO 3: Rate Limit Handling & Fallback")
    logger.info("=" * 60)
    
    manager = ConcurrentProcessingManager()
    
    # Create tasks where some will be rate limited
    tasks = [
        (ModelProvider.ANTHROPIC, lambda: simulate_llm_request("Anthropic", "claude-3-sonnet", 1.0)),
        (ModelProvider.OPENAI, lambda: simulate_rate_limited_request("OpenAI", "gpt-4o")),
        (ModelProvider.GOOGLE, lambda: simulate_llm_request("Google", "gemini-2.0", 1.0)),
    ]
    
    task_names = [
        "Anthropic:claude-3-sonnet",
        "OpenAI:gpt-4o (Rate Limited)",
        "Google:gemini-2.0"
    ]
    
    logger.info("📋 Executing tasks with one rate-limited request...")
    logger.info("💡 OpenAI request will trigger rate limit handling")
    
    start_time = time.time()
    
    try:
        results = await manager.execute_with_concurrency_control(tasks, task_names)
        duration = time.time() - start_time
        
        logger.info(f"📊 Results received in {duration:.2f}s:")
        for i, result in enumerate(results):
            if result:
                logger.info(f"  ✅ {task_names[i]}: {result}")
            else:
                logger.info(f"  ❌ {task_names[i]}: Failed (Rate Limited)")
        
        # Show rate limit status
        logger.info("\n📊 Rate Limit Status:")
        status = manager.get_provider_status()
        for provider, provider_status in status.items():
            if provider != "global":
                if provider_status['consecutive_rate_limits'] > 0:
                    logger.info(f"  ⚠️ {provider}: {provider_status['consecutive_rate_limits']} consecutive rate limits")
                    logger.info(f"     Strategy: {provider_status['current_strategy']}")
                else:
                    logger.info(f"  ✅ {provider}: No rate limit issues")
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")


async def demo_adaptive_strategy():
    """Demo adaptive strategy switching based on error patterns."""
    logger.info("\n" + "=" * 60)
    logger.info("🚀 DEMO 4: Adaptive Strategy Switching")
    logger.info("=" * 60)
    
    manager = ConcurrentProcessingManager()
    
    # First, trigger multiple rate limits to switch to adaptive strategy
    logger.info("🔄 Triggering multiple rate limits to activate adaptive strategy...")
    
    rate_limit_tasks = [
        (ModelProvider.ANTHROPIC, lambda: simulate_rate_limited_request("Anthropic", "claude-3-sonnet")),
        (ModelProvider.ANTHROPIC, lambda: simulate_rate_limited_request("Anthropic", "claude-3-haiku")),
    ]
    
    rate_limit_names = [
        "Anthropic:claude-3-sonnet (Rate Limited)",
        "Anthropic:claude-3-haiku (Rate Limited)"
    ]
    
    try:
        # Execute rate-limited tasks to build up error history
        await manager.execute_with_concurrency_control(rate_limit_tasks, rate_limit_names)
        
        # Now show the adaptive strategy in action
        logger.info("📊 Adaptive Strategy Status:")
        status = manager.get_provider_status()
        anthropic_status = status.get("anthropic", {})
        
        if anthropic_status.get("consecutive_rate_limits", 0) >= 2:
            logger.info("  🔄 Anthropic switched to adaptive strategy due to rate limits")
            logger.info(f"     Current Strategy: {anthropic_status.get('current_strategy', 'unknown')}")
            logger.info(f"     Consecutive Rate Limits: {anthropic_status.get('consecutive_rate_limits', 0)}")
        else:
            logger.info("  ✅ Anthropic still using parallel strategy")
        
        # Test recovery with successful requests
        logger.info("\n🔄 Testing recovery with successful requests...")
        recovery_tasks = [
            (ModelProvider.ANTHROPIC, lambda: simulate_llm_request("Anthropic", "claude-3-sonnet", 0.5)),
        ]
        
        recovery_names = ["Anthropic:claude-3-sonnet (Recovery)"]
        
        results = await manager.execute_with_concurrency_control(recovery_tasks, recovery_names)
        
        # Check if strategy switched back
        updated_status = manager.get_provider_status()
        updated_anthropic = updated_status.get("anthropic", {})
        
        logger.info(f"📊 Post-Recovery Status:")
        logger.info(f"  Strategy: {updated_anthropic.get('current_strategy', 'unknown')}")
        logger.info(f"  Consecutive Rate Limits: {updated_anthropic.get('consecutive_rate_limits', 0)}")
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")


async def demo_concurrency_limits():
    """Demo that concurrency limits are properly enforced."""
    logger.info("\n" + "=" * 60)
    logger.info("🚀 DEMO 5: Concurrency Limit Enforcement")
    logger.info("=" * 60)
    
    manager = ConcurrentProcessingManager()
    
    # Create many tasks to test concurrency limits
    logger.info("📋 Creating 8 tasks to test concurrency limits...")
    logger.info("💡 Global limit: 3, Per-provider limit: 2")
    
    tasks = []
    task_names = []
    
    # Create tasks for each provider
    for i in range(3):  # 3 tasks per provider
        for provider in [ModelProvider.ANTHROPIC, ModelProvider.OPENAI, ModelProvider.GOOGLE]:
            # Create a closure to properly capture the loop variables
            def create_task(provider_val, task_id):
                return lambda: simulate_llm_request(
                    provider_val.value, f"model-{task_id}", 0.5
                )
            
            tasks.append((provider, create_task(provider, i)))
            task_names.append(f"{provider.value}:model-{i}")
    
    start_time = time.time()
    
    try:
        results = await manager.execute_with_concurrency_control(tasks, task_names)
        duration = time.time() - start_time
        
        logger.info(f"📊 Results received in {duration:.2f}s:")
        successful = sum(1 for r in results if r is not None)
        failed = sum(1 for r in results if r is None)
        
        logger.info(f"  ✅ Successful: {successful}")
        logger.info(f"  ❌ Failed: {failed}")
        
        # Show final provider status
        logger.info("\n📊 Final Provider Status:")
        status = manager.get_provider_status()
        for provider, provider_status in status.items():
            if provider != "global":
                logger.info(f"  {provider}: {provider_status['active_requests']} active requests")
        
        global_status = status.get("global", {})
        logger.info(f"  Global: {global_status.get('total_rate_limits', 0)} total rate limits")
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")


async def main():
    """Run all demos."""
    logger.info("🚀 Starting Concurrent Processing Demos")
    logger.info("=" * 60)
    
    try:
        # Run all demos
        await demo_basic_concurrent_processing()
        await demo_mixed_provider_tasks()
        await demo_rate_limit_handling()
        await demo_adaptive_strategy()
        await demo_concurrency_limits()
        
        logger.info("\n" + "=" * 60)
        logger.info("🎉 All demos completed successfully!")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"❌ Demo execution failed: {e}")
        raise


if __name__ == "__main__":
    # Run the demos
    asyncio.run(main())
