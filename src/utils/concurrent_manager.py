"""
src/utils/concurrent_manager.py

Concurrent processing manager for LLM API calls with smart rate limiting and fallback logic.
Handles parallel processing across different providers while respecting rate limits.
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional, Callable, Awaitable, Tuple
from dataclasses import dataclass
from enum import Enum
import random

from config.settings import settings
from config.models import ModelProvider


class RateLimitStrategy(Enum):
    """Rate limiting strategies."""
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"
    ADAPTIVE = "adaptive"


@dataclass
class ProviderConcurrencyState:
    """Tracks concurrency state for a specific provider."""
    provider: ModelProvider
    active_requests: int = 0
    last_rate_limit: Optional[float] = None
    consecutive_rate_limits: int = 0
    current_strategy: RateLimitStrategy = RateLimitStrategy.PARALLEL
    semaphore: Optional[asyncio.Semaphore] = None
    # Dynamic concurrency control
    original_limit: int = 0
    current_limit: int = 0
    backoff_level: int = 0  # 0 = normal, 1 = reduced, 2 = minimal, 3 = sequential


class ConcurrentProcessingManager:
    """
    Manages concurrent processing of LLM API calls across multiple providers.
    
    Features:
    - Parallel processing across different providers
    - Per-provider concurrency limits
    - Smart rate limiting with exponential backoff
    - Automatic fallback to sequential processing on persistent rate limits
    - Adaptive concurrency adjustment based on error patterns
    """
    
    def __init__(self):
        """Initialize the concurrent processing manager."""
        self.logger = logging.getLogger(__name__)
        
        # Provider state tracking
        self.provider_states: Dict[ModelProvider, ProviderConcurrencyState] = {}
        
        # Rate limiting state
        self.rate_limit_errors: Dict[ModelProvider, List[float]] = {}
        self.global_rate_limit_count = 0
        
        # Global concurrency control - set to high value since rate limits are per-provider
        # The real limits are per-provider semaphores which are more meaningful
        global_limit = max(settings.llm.max_concurrent_requests, 
                           len(ModelProvider) * settings.llm.max_concurrent_per_provider)
        self.global_semaphore = asyncio.Semaphore(global_limit)
        
        # Initialize provider states
        self._initialize_provider_states()
        
        self.logger.info(f"Concurrent Processing Manager initialized with:")
        self.logger.info(f"  - Global max concurrent: {global_limit} (auto-calculated from {settings.llm.max_concurrent_requests})")
        self.logger.info(f"  - Per-provider max concurrent: {settings.llm.max_concurrent_per_provider}")
        self.logger.info(f"  - Parallel providers enabled: {settings.llm.enable_parallel_providers}")
        self.logger.info(f"  - Rate limit backoff enabled: {settings.llm.rate_limit_backoff_enabled}")
        self.logger.info(f"  - Real rate limiting: per-provider (where it matters!)")
    
    def _initialize_provider_states(self):
        """Initialize concurrency state for each available provider."""
        for provider in ModelProvider:
            if self._is_provider_available(provider):
                original_limit = settings.llm.max_concurrent_per_provider
                semaphore = asyncio.Semaphore(original_limit)
                self.provider_states[provider] = ProviderConcurrencyState(
                    provider=provider,
                    semaphore=semaphore,
                    original_limit=original_limit,
                    current_limit=original_limit
                )
                self.rate_limit_errors[provider] = []
                self.logger.debug(f"Initialized provider state for {provider.value}")
                self.logger.debug(f"  - Original limit: {original_limit}, Current limit: {original_limit}, Backoff level: 0")
    
    def _is_provider_available(self, provider: ModelProvider) -> bool:
        """Check if a provider is available based on API key configuration."""
        if provider == ModelProvider.ANTHROPIC:
            return bool(settings.llm.anthropic_api_key)
        elif provider == ModelProvider.OPENAI:
            return bool(settings.llm.openai_api_key)
        elif provider == ModelProvider.GOOGLE:
            return bool(settings.llm.google_api_key)
        return False
    
    async def execute_with_concurrency_control(
        self,
        tasks: List[Tuple[ModelProvider, Callable[[], Awaitable[Any]]]],
        task_names: Optional[List[str]] = None
    ) -> List[Any]:
        """
        Execute tasks with intelligent concurrency control.
        
        Args:
            tasks: List of (provider, task_function) tuples
            task_names: Optional list of task names for logging
            
        Returns:
            List of task results in the same order as input
        """
        if not tasks:
            return []
        
        if task_names is None:
            task_names = [f"task_{i}" for i in range(len(tasks))]
        
        self.logger.info(f"🚀 Executing {len(tasks)} tasks with concurrency control")
        
        # Group tasks by provider for parallel processing
        provider_tasks = self._group_tasks_by_provider(tasks, task_names)
        
        if settings.llm.enable_parallel_providers:
            # Execute providers in parallel
            results = await self._execute_providers_parallel(provider_tasks)
        else:
            # Execute providers sequentially
            results = await self._execute_providers_sequential(provider_tasks)
        
        # Reconstruct results in original order
        return self._reconstruct_results(tasks, results)
    
    def _group_tasks_by_provider(
        self, 
        tasks: List[Tuple[ModelProvider, Callable[[], Awaitable[Any]]]], 
        task_names: List[str]
    ) -> Dict[ModelProvider, List[Tuple[int, Callable[[], Awaitable[Any]], str]]]:
        """Group tasks by provider with their original indices."""
        provider_tasks = {}
        
        for i, (provider, task_func) in enumerate(tasks):
            if provider not in provider_tasks:
                provider_tasks[provider] = []
            
            provider_tasks[provider].append((i, task_func, task_names[i]))
        
        # Log grouping information
        for provider, provider_task_list in provider_tasks.items():
            self.logger.info(f"📋 {provider.value}: {len(provider_task_list)} tasks")
        
        return provider_tasks
    
    async def _execute_providers_parallel(
        self, 
        provider_tasks: Dict[ModelProvider, List[Tuple[int, Callable[[], Awaitable[Any]], str]]]
    ) -> Dict[ModelProvider, List[Any]]:
        """Execute all providers in parallel."""
        self.logger.info("🚄 Executing providers in parallel")
        
        # Create tasks for each provider
        provider_coroutines = []
        for provider, tasks in provider_tasks.items():
            if provider in self.provider_states:
                coro = self._execute_provider_tasks(provider, tasks)
                provider_coroutines.append(coro)
        
        # Execute all providers concurrently
        results = await asyncio.gather(*provider_coroutines, return_exceptions=True)
        
        # Convert results to dictionary
        provider_results = {}
        for i, (provider, _) in enumerate(provider_tasks.items()):
            if i < len(results):
                if isinstance(results[i], Exception):
                    self.logger.error(f"Provider {provider.value} failed: {results[i]}")
                    provider_results[provider] = []
                else:
                    provider_results[provider] = results[i]
        
        return provider_results
    
    async def _execute_providers_sequential(
        self, 
        provider_tasks: Dict[ModelProvider, List[Tuple[int, Callable[[], Awaitable[Any]], str]]]
    ) -> Dict[ModelProvider, List[Any]]:
        """Execute providers sequentially."""
        self.logger.info("🚶 Executing providers sequentially")
        
        provider_results = {}
        
        for provider, tasks in provider_tasks.items():
            if provider in self.provider_states:
                try:
                    results = await self._execute_provider_tasks(provider, tasks)
                    provider_results[provider] = results
                except Exception as e:
                    self.logger.error(f"Provider {provider.value} failed: {e}")
                    provider_results[provider] = []
        
        return provider_results
    
    async def _execute_provider_tasks(
        self, 
        provider: ModelProvider, 
        tasks: List[Tuple[int, Callable[[], Awaitable[Any]], str]]
    ) -> List[Any]:
        """Execute tasks for a specific provider with concurrency control."""
        if not tasks:
            return []
        
        provider_state = self.provider_states[provider]
        self.logger.info(f"🔄 Executing {len(tasks)} tasks for {provider.value}")
        self.logger.debug(f"📋 {provider.value} tasks: {[task_name for _, _, task_name in tasks]}")
        self.logger.debug(f"🎛️ {provider.value} strategy: {provider_state.current_strategy.value}, semaphore: {provider_state.semaphore._value}")
        
        # Check if we should use adaptive strategy
        if self._should_use_adaptive_strategy(provider):
            self.logger.info(f"🔄 Using adaptive strategy for {provider.value}")
            return await self._execute_with_adaptive_strategy(provider, tasks)
        
        # Execute with current strategy
        if provider_state.current_strategy == RateLimitStrategy.PARALLEL:
            self.logger.info(f"🚄 Using parallel execution for {provider.value}")
            return await self._execute_tasks_parallel(provider, tasks)
        else:
            self.logger.info(f"🚶 Using sequential execution for {provider.value}")
            return await self._execute_tasks_sequential(provider, tasks)
    
    def _should_use_adaptive_strategy(self, provider: ModelProvider) -> bool:
        """Determine if adaptive strategy should be used for a provider."""
        if not settings.llm.rate_limit_backoff_enabled:
            return False
        
        provider_state = self.provider_states[provider]
        
        # Check recent rate limit errors
        recent_errors = [
            error_time for error_time in self.rate_limit_errors[provider]
            if time.time() - error_time < 300  # Last 5 minutes
        ]
        
        # Use adaptive if we have recent rate limits
        if len(recent_errors) >= 2:
            self.logger.info(f"🔄 {provider.value} has {len(recent_errors)} recent rate limits, using adaptive strategy")
            return True
        
        return False
    
    async def _execute_with_adaptive_strategy(
        self, 
        provider: ModelProvider, 
        tasks: List[Tuple[int, Callable[[], Awaitable[Any]], str]]
    ) -> List[Any]:
        """Execute tasks with adaptive concurrency based on error patterns."""
        provider_state = self.provider_states[provider]
        
        # Start with parallel execution
        try:
            results = await self._execute_tasks_parallel(provider, tasks)
            # If successful, gradually increase concurrency
            if provider_state.current_strategy != RateLimitStrategy.PARALLEL:
                provider_state.current_strategy = RateLimitStrategy.PARALLEL
                self.logger.info(f"✅ {provider.value} recovered, switching back to parallel execution")
            return results
        except Exception as e:
            if self._is_rate_limit_error(e):
                # Switch to sequential execution
                provider_state.current_strategy = RateLimitStrategy.SEQUENTIAL
                self.logger.warning(f"⚠️ {provider.value} rate limited, switching to sequential execution")
                return await self._execute_tasks_sequential(provider, tasks)
            else:
                # Re-raise non-rate-limit errors
                raise
    
    async def _execute_tasks_parallel(
        self, 
        provider: ModelProvider, 
        tasks: List[Tuple[int, Callable[[], Awaitable[Any]], str]]
    ) -> List[Any]:
        """Execute tasks for a provider in parallel."""
        provider_state = self.provider_states[provider]
        
        async def execute_single_task(task_tuple):
            index, task_func, task_name = task_tuple
            
            # Log before acquiring provider semaphore
            self.logger.debug(f"📝 {task_name} waiting for {provider.value} provider semaphore (available: {provider_state.semaphore._value})")
            
            # Acquire provider semaphore
            async with provider_state.semaphore:
                self.logger.debug(f"🔒 {task_name} acquired {provider.value} provider semaphore")
                
                # Log before acquiring global semaphore
                self.logger.debug(f"📝 {task_name} waiting for global semaphore (available: {self.global_semaphore._value})")
                
                # Acquire global semaphore
                async with self.global_semaphore:
                    try:
                        provider_state.active_requests += 1
                        self.logger.debug(f"🚀 Executing {task_name} on {provider.value} (provider active: {provider_state.active_requests})")
                        
                        start_time = time.time()
                        result = await task_func()
                        duration = time.time() - start_time
                        
                        self.logger.debug(f"✅ {task_name} completed on {provider.value} in {duration:.2f}s")
                        
                        # On successful completion, try to increase concurrency
                        self._handle_successful_request(provider)
                        
                        return result
                        
                    except Exception as e:
                        self.logger.error(f"❌ {task_name} failed on {provider.value}: {e}")
                        
                        # Handle rate limiting
                        if self._is_rate_limit_error(e):
                            await self._handle_rate_limit_error(provider, e)
                        
                        raise
                    finally:
                        provider_state.active_requests -= 1
                        self.logger.debug(f"🔄 {task_name} released semaphores for {provider.value}")
        
        # Execute all tasks concurrently
        results = await asyncio.gather(*[
            execute_single_task(task) for task in tasks
        ], return_exceptions=True)
        
        # Process results and handle exceptions
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.logger.error(f"Task {i} failed: {result}")
                processed_results.append(None)
            else:
                processed_results.append(result)
        
        return processed_results
    
    async def _execute_tasks_sequential(
        self, 
        provider: ModelProvider, 
        tasks: List[Tuple[int, Callable[[], Awaitable[Any]], str]]
    ) -> List[Any]:
        """Execute tasks for a provider sequentially."""
        provider_state = self.provider_states[provider]
        results = []
        
        for index, task_func, task_name in tasks:
            try:
                # Acquire global semaphore only
                async with self.global_semaphore:
                    provider_state.active_requests += 1
                    self.logger.debug(f"🚶 Executing {task_name} sequentially on {provider.value}")
                    
                    start_time = time.time()
                    result = await task_func()
                    duration = time.time() - start_time
                    
                    self.logger.debug(f"✅ {task_name} completed sequentially on {provider.value} in {duration:.2f}s")
                    results.append(result)
                    
            except Exception as e:
                self.logger.error(f"❌ {task_name} failed sequentially on {provider.value}: {e}")
                
                # Handle rate limiting
                if self._is_rate_limit_error(e):
                    await self._handle_rate_limit_error(provider, e)
                
                results.append(None)
            finally:
                provider_state.active_requests -= 1
        
        return results
    
    def _is_rate_limit_error(self, error: Exception) -> bool:
        """Check if an error is a rate limit error."""
        error_str = str(error).lower()
        rate_limit_indicators = [
            "rate limit", "rate_limit", "429", "529", "too many requests",
            "quota exceeded", "quota_exceeded", "throttled", "throttling"
        ]
        
        return any(indicator in error_str for indicator in rate_limit_indicators)
    
    async def _handle_rate_limit_error(self, provider: ModelProvider, error: Exception):
        """Handle rate limit errors with smart backoff and dynamic concurrency adjustment."""
        if not settings.llm.rate_limit_backoff_enabled:
            return
        
        provider_state = self.provider_states[provider]
        current_time = time.time()
        
        # Update rate limit tracking
        self.rate_limit_errors[provider].append(current_time)
        provider_state.last_rate_limit = current_time
        provider_state.consecutive_rate_limits += 1
        self.global_rate_limit_count += 1
        
        # Dynamically reduce concurrency on rate limits
        self._adjust_provider_concurrency(provider, increase=False)
        
        # Clean old rate limit errors (older than 1 hour)
        cutoff_time = current_time - 3600
        self.rate_limit_errors[provider] = [
            error_time for error_time in self.rate_limit_errors[provider]
            if error_time > cutoff_time
        ]
        
        # Calculate backoff time
        backoff_time = self._calculate_backoff_time(provider_state.consecutive_rate_limits)
        
        self.logger.warning(
            f"⚠️ Rate limit for {provider.value} (attempt {provider_state.consecutive_rate_limits})"
            f" - waiting {backoff_time:.1f}s"
        )
        
        # Wait with backoff
        await asyncio.sleep(backoff_time)
    
    def _handle_successful_request(self, provider: ModelProvider):
        """Handle successful request completion and potentially increase concurrency."""
        provider_state = self.provider_states[provider]
        
        # Reset consecutive rate limits on success
        if provider_state.consecutive_rate_limits > 0:
            self.logger.debug(f"🔄 {provider.value} successful request - resetting rate limit counter")
            provider_state.consecutive_rate_limits = 0
            
            # Try to increase concurrency gradually
            self._adjust_provider_concurrency(provider, increase=True)
    
    def _calculate_backoff_time(self, consecutive_errors: int) -> float:
        """Calculate backoff time using exponential backoff with jitter."""
        base_wait = settings.llm.rate_limit_initial_wait
        max_wait = settings.llm.rate_limit_max_wait
        multiplier = settings.llm.rate_limit_backoff_multiplier
        
        # Exponential backoff
        wait_time = min(base_wait * (multiplier ** (consecutive_errors - 1)), max_wait)
        
        # Add jitter (±20%) to prevent thundering herd, but ensure we don't exceed max_wait
        jitter = wait_time * 0.2 * random.uniform(-1, 1)
        wait_time += jitter
        
        # Ensure final result respects max_wait and minimum bounds
        return max(min(wait_time, max_wait), 0.1)  # Between 0.1 and max_wait
    
    def _adjust_provider_concurrency(self, provider: ModelProvider, increase: bool = False):
        """Dynamically adjust provider concurrency based on rate limit patterns."""
        state = self.provider_states[provider]
        
        if increase:
            # Gradually increase concurrency on successful operations
            if state.backoff_level > 0 and state.consecutive_rate_limits == 0:
                old_level = state.backoff_level
                state.backoff_level = max(0, state.backoff_level - 1)
                
                # Calculate new limit based on backoff level
                if state.backoff_level == 0:
                    new_limit = state.original_limit
                elif state.backoff_level == 1:
                    new_limit = max(2, state.original_limit // 2)
                elif state.backoff_level == 2:
                    new_limit = 1
                else:  # Level 3 or higher = sequential
                    new_limit = 1
                
                if new_limit != state.current_limit:
                    # Create new semaphore with increased limit
                    state.current_limit = new_limit
                    state.semaphore = asyncio.Semaphore(new_limit)
                    self.logger.info(f"🔼 {provider.value} concurrency increased: level {old_level}→{state.backoff_level}, limit {state.current_limit}")
        else:
            # Decrease concurrency on rate limits
            old_level = state.backoff_level
            state.backoff_level = min(3, state.backoff_level + 1)
            
            # Calculate new limit based on backoff level
            if state.backoff_level == 1:
                new_limit = max(2, state.original_limit // 2)
            elif state.backoff_level == 2:
                new_limit = 1
            else:  # Level 3 or higher = sequential
                new_limit = 1
                state.current_strategy = RateLimitStrategy.SEQUENTIAL
            
            if new_limit != state.current_limit:
                # Create new semaphore with reduced limit
                state.current_limit = new_limit
                state.semaphore = asyncio.Semaphore(new_limit)
                self.logger.warning(f"🔽 {provider.value} concurrency reduced: level {old_level}→{state.backoff_level}, limit {state.current_limit}")
                
                # Switch to sequential if severely limited
                if state.backoff_level >= 3:
                    self.logger.warning(f"⚠️ {provider.value} switched to sequential processing due to persistent rate limits")
    
    def _reconstruct_results(
        self, 
        original_tasks: List[Tuple[ModelProvider, Callable[[], Awaitable[Any]]]], 
        provider_results: Dict[ModelProvider, List[Any]]
    ) -> List[Any]:
        """Reconstruct results in the original task order."""
        # Create a mapping from provider to results
        provider_result_map = {}
        for provider, results in provider_results.items():
            provider_result_map[provider] = results
        
        # Reconstruct in original order
        final_results = []
        provider_index = {provider: 0 for provider in provider_results.keys()}
        
        for provider, _ in original_tasks:
            if provider in provider_result_map:
                if provider_index[provider] < len(provider_result_map[provider]):
                    final_results.append(provider_result_map[provider][provider_index[provider]])
                    provider_index[provider] += 1
                else:
                    final_results.append(None)
            else:
                final_results.append(None)
        
        return final_results
    
    def get_provider_status(self) -> Dict[str, Any]:
        """Get current status of all providers."""
        status = {}
        
        for provider, state in self.provider_states.items():
            status[provider.value] = {
                "active_requests": state.active_requests,
                "current_strategy": state.current_strategy.value,
                "consecutive_rate_limits": state.consecutive_rate_limits,
                "last_rate_limit": state.last_rate_limit,
                "recent_rate_limits": len([
                    error_time for error_time in self.rate_limit_errors[provider]
                    if time.time() - error_time < 300  # Last 5 minutes
                ]),
                # New concurrency information
                "original_limit": state.original_limit,
                "current_limit": state.current_limit,
                "backoff_level": state.backoff_level,
                "semaphore_available": state.semaphore._value if state.semaphore else 0
            }
        
        status["global"] = {
            "total_rate_limits": self.global_rate_limit_count,
            "global_concurrent_limit": settings.llm.max_concurrent_requests,
            "global_semaphore_available": self.global_semaphore._value
        }
        
        return status
    
    def reset_provider_state(self, provider: ModelProvider):
        """Reset the state for a specific provider."""
        if provider in self.provider_states:
            provider_state = self.provider_states[provider]
            provider_state.consecutive_rate_limits = 0
            provider_state.current_strategy = RateLimitStrategy.PARALLEL
            # Reset dynamic concurrency to original settings
            provider_state.backoff_level = 0
            provider_state.current_limit = provider_state.original_limit
            provider_state.semaphore = asyncio.Semaphore(provider_state.original_limit)
            self.rate_limit_errors[provider].clear()
            self.logger.info(f"🔄 Reset state for {provider.value} - restored to original limit: {provider_state.original_limit}")
    
    def reset_all_states(self):
        """Reset all provider states."""
        for provider in self.provider_states:
            self.reset_provider_state(provider)
        self.global_rate_limit_count = 0
        self.logger.info("🔄 Reset all provider states")
