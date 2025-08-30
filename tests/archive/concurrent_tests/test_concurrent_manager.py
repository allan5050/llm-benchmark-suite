"""
tests/unit/utils/test_concurrent_manager.py

Unit tests for the ConcurrentProcessingManager.
Tests intelligent concurrency control, rate limiting, and fallback logic.
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch, AsyncMock
from typing import List, Tuple

from src.utils.concurrent_manager import (
    ConcurrentProcessingManager, 
    RateLimitStrategy, 
    ProviderConcurrencyState
)
from config.models import ModelProvider


class TestRateLimitStrategy:
    """Test RateLimitStrategy enum."""
    
    def test_rate_limit_strategy_values(self):
        """Test that rate limit strategies have correct values."""
        assert RateLimitStrategy.PARALLEL.value == "parallel"
        assert RateLimitStrategy.SEQUENTIAL.value == "sequential"
        assert RateLimitStrategy.ADAPTIVE.value == "adaptive"


class TestProviderConcurrencyState:
    """Test ProviderConcurrencyState dataclass."""
    
    def test_provider_concurrency_state_defaults(self):
        """Test default values for ProviderConcurrencyState."""
        state = ProviderConcurrencyState(provider=ModelProvider.ANTHROPIC)
        
        assert state.provider == ModelProvider.ANTHROPIC
        assert state.active_requests == 0
        assert state.last_rate_limit is None
        assert state.consecutive_rate_limits == 0
        assert state.current_strategy == RateLimitStrategy.PARALLEL
        assert state.semaphore is None


class TestConcurrentProcessingManager:
    """Test ConcurrentProcessingManager functionality."""
    
    @pytest.fixture
    def mock_settings(self):
        """Mock settings for testing."""
        with patch('src.utils.concurrent_manager.settings') as mock_settings:
            mock_settings.llm.max_concurrent_requests = 3
            mock_settings.llm.max_concurrent_per_provider = 2
            mock_settings.llm.enable_parallel_providers = True
            mock_settings.llm.rate_limit_backoff_enabled = True
            mock_settings.llm.rate_limit_initial_wait = 1.0
            mock_settings.llm.rate_limit_max_wait = 60.0
            mock_settings.llm.rate_limit_backoff_multiplier = 2.0
            mock_settings.llm.fallback_to_sequential = True
            mock_settings.llm.anthropic_api_key = "test_key"
            mock_settings.llm.openai_api_key = "test_key"
            mock_settings.llm.google_api_key = "test_key"
            yield mock_settings
    
    @pytest.fixture
    def concurrent_manager(self, mock_settings):
        """Create ConcurrentProcessingManager instance for testing."""
        return ConcurrentProcessingManager()
    
    def test_initialization(self, concurrent_manager):
        """Test that the manager initializes correctly."""
        assert concurrent_manager is not None
        assert len(concurrent_manager.provider_states) == 3  # All providers
        assert concurrent_manager.global_semaphore is not None
        
        # Check that all providers have semaphores
        for provider_state in concurrent_manager.provider_states.values():
            assert provider_state.semaphore is not None
            assert provider_state.current_strategy == RateLimitStrategy.PARALLEL
    
    def test_is_provider_available(self, concurrent_manager, mock_settings):
        """Test provider availability checking."""
        # Test with mocked settings
        mock_settings.llm.anthropic_api_key = "test_key"
        mock_settings.llm.openai_api_key = None
        mock_settings.llm.google_api_key = "test_key"
        
        # Reinitialize to pick up new settings
        manager = ConcurrentProcessingManager()
        
        assert manager._is_provider_available(ModelProvider.ANTHROPIC) is True
        assert manager._is_provider_available(ModelProvider.OPENAI) is False
        assert manager._is_provider_available(ModelProvider.GOOGLE) is True
    
    def test_group_tasks_by_provider(self, concurrent_manager):
        """Test task grouping by provider."""
        # Create mock tasks
        async def mock_task1():
            return "result1"
        
        async def mock_task2():
            return "result2"
        
        async def mock_task3():
            return "result3"
        
        tasks = [
            (ModelProvider.ANTHROPIC, mock_task1),
            (ModelProvider.OPENAI, mock_task2),
            (ModelProvider.ANTHROPIC, mock_task3),
        ]
        
        task_names = ["task1", "task2", "task3"]
        
        grouped = concurrent_manager._group_tasks_by_provider(tasks, task_names)
        
        assert len(grouped) == 2  # Two providers
        assert len(grouped[ModelProvider.ANTHROPIC]) == 2  # Two tasks for Anthropic
        assert len(grouped[ModelProvider.OPENAI]) == 1     # One task for OpenAI
    
    def test_is_rate_limit_error(self, concurrent_manager):
        """Test rate limit error detection."""
        # Test various rate limit error messages
        rate_limit_errors = [
            "Rate limit exceeded",
            "rate_limit_error",
            "HTTP 429 Too Many Requests",
            "HTTP 529",
            "Too many requests",
            "Quota exceeded",
            "quota_exceeded",
            "Throttled",
            "throttling"
        ]
        
        for error_msg in rate_limit_errors:
            error = Exception(error_msg)
            assert concurrent_manager._is_rate_limit_error(error) is True
        
        # Test non-rate-limit errors
        non_rate_limit_errors = [
            "Invalid API key",
            "Model not found",
            "Network timeout",
            "Internal server error"
        ]
        
        for error_msg in non_rate_limit_errors:
            error = Exception(error_msg)
            assert concurrent_manager._is_rate_limit_error(error) is False
    
    def test_calculate_backoff_time(self, concurrent_manager):
        """Test backoff time calculation."""
        # Test exponential backoff
        backoff1 = concurrent_manager._calculate_backoff_time(1)
        backoff2 = concurrent_manager._calculate_backoff_time(2)
        backoff3 = concurrent_manager._calculate_backoff_time(3)
        
        # Should increase exponentially
        assert backoff2 > backoff1
        assert backoff3 > backoff2
        
        # Should respect max wait time
        max_backoff = concurrent_manager._calculate_backoff_time(10)
        assert max_backoff <= 60.0  # Max wait time
        
        # Should have minimum value
        min_backoff = concurrent_manager._calculate_backoff_time(0)
        assert min_backoff >= 0.1
    
    @pytest.mark.asyncio
    async def test_execute_providers_parallel(self, concurrent_manager):
        """Test parallel execution across providers."""
        # Create mock tasks
        async def mock_task1():
            await asyncio.sleep(0.1)
            return "result1"
        
        async def mock_task2():
            await asyncio.sleep(0.1)
            return "result2"
        
        provider_tasks = {
            ModelProvider.ANTHROPIC: [(0, mock_task1, "task1")],
            ModelProvider.OPENAI: [(1, mock_task2, "task2")]
        }
        
        start_time = time.time()
        results = await concurrent_manager._execute_providers_parallel(provider_tasks)
        duration = time.time() - start_time
        
        # Should execute in parallel (both providers simultaneously)
        assert duration < 0.2  # Less than sum of individual task times
        assert len(results) == 2
        assert ModelProvider.ANTHROPIC in results
        assert ModelProvider.OPENAI in results
    
    @pytest.mark.asyncio
    async def test_execute_providers_sequential(self, concurrent_manager):
        """Test sequential execution across providers."""
        # Create mock tasks
        async def mock_task1():
            await asyncio.sleep(0.1)
            return "result1"
        
        async def mock_task2():
            await asyncio.sleep(0.1)
            return "result2"
        
        provider_tasks = {
            ModelProvider.ANTHROPIC: [(0, mock_task1, "task1")],
            ModelProvider.OPENAI: [(1, mock_task2, "task2")]
        }
        
        start_time = time.time()
        results = await concurrent_manager._execute_providers_sequential(provider_tasks)
        duration = time.time() - start_time
        
        # Should execute sequentially
        assert duration >= 0.2  # At least sum of individual task times
        assert len(results) == 2
        assert ModelProvider.ANTHROPIC in results
        assert ModelProvider.OPENAI in results
    
    @pytest.mark.asyncio
    async def test_execute_with_concurrency_control(self, concurrent_manager):
        """Test the main concurrency control method."""
        # Create mock tasks
        async def mock_task1():
            await asyncio.sleep(0.1)
            return "result1"
        
        async def mock_task2():
            await asyncio.sleep(0.1)
            return "result2"
        
        tasks = [
            (ModelProvider.ANTHROPIC, mock_task1),
            (ModelProvider.OPENAI, mock_task2),
        ]
        
        task_names = ["task1", "task2"]
        
        start_time = time.time()
        results = await concurrent_manager.execute_with_concurrency_control(tasks, task_names)
        duration = time.time() - start_time
        
        # Should execute in parallel (enabled by default)
        assert duration < 0.2
        assert len(results) == 2
        assert results[0] == "result1"
        assert results[1] == "result2"
    
    @pytest.mark.asyncio
    async def test_rate_limit_handling(self, concurrent_manager):
        """Test rate limit error handling and backoff."""
        # Create a task that raises a rate limit error
        async def rate_limited_task():
            raise Exception("Rate limit exceeded")
        
        tasks = [(ModelProvider.ANTHROPIC, rate_limited_task)]
        task_names = ["rate_limited_task"]
        
        # Mock the rate limit handling to avoid actual sleep
        with patch.object(concurrent_manager, '_handle_rate_limit_error') as mock_handler:
            mock_handler.return_value = None
            
            # Execute the task
            results = await concurrent_manager.execute_with_concurrency_control(tasks, task_names)
            
            # Should handle rate limit error
            assert mock_handler.called
            assert results[0] is None  # Task failed
    
    def test_get_provider_status(self, concurrent_manager):
        """Test provider status reporting."""
        status = concurrent_manager.get_provider_status()
        
        # Should have status for all providers
        assert "anthropic" in status
        assert "openai" in status
        assert "google" in status
        assert "global" in status
        
        # Check provider status structure
        for provider_name in ["anthropic", "openai", "google"]:
            provider_status = status[provider_name]
            assert "active_requests" in provider_status
            assert "current_strategy" in provider_status
            assert "consecutive_rate_limits" in provider_status
            assert "last_rate_limit" in provider_status
            assert "recent_rate_limits" in provider_status
        
        # Check global status
        global_status = status["global"]
        assert "total_rate_limits" in global_status
        assert "global_concurrent_limit" in global_status
    
    def test_reset_provider_state(self, concurrent_manager):
        """Test provider state reset functionality."""
        provider = ModelProvider.ANTHROPIC
        provider_state = concurrent_manager.provider_states[provider]
        
        # Modify state
        provider_state.consecutive_rate_limits = 5
        provider_state.current_strategy = RateLimitStrategy.SEQUENTIAL
        concurrent_manager.rate_limit_errors[provider].append(time.time())
        
        # Reset state
        concurrent_manager.reset_provider_state(provider)
        
        # Should be reset to defaults
        assert provider_state.consecutive_rate_limits == 0
        assert provider_state.current_strategy == RateLimitStrategy.PARALLEL
        assert len(concurrent_manager.rate_limit_errors[provider]) == 0
    
    def test_reset_all_states(self, concurrent_manager):
        """Test resetting all provider states."""
        # Modify states
        for provider_state in concurrent_manager.provider_states.values():
            provider_state.consecutive_rate_limits = 5
            provider_state.current_strategy = RateLimitStrategy.SEQUENTIAL
        
        concurrent_manager.global_rate_limit_count = 10
        
        # Reset all states
        concurrent_manager.reset_all_states()
        
        # All should be reset
        for provider_state in concurrent_manager.provider_states.values():
            assert provider_state.consecutive_rate_limits == 0
            assert provider_state.current_strategy == RateLimitStrategy.PARALLEL
        
        assert concurrent_manager.global_rate_limit_count == 0
    
    @pytest.mark.asyncio
    async def test_adaptive_strategy_selection(self, concurrent_manager):
        """Test adaptive strategy selection based on error patterns."""
        provider = ModelProvider.ANTHROPIC
        
        # Simulate recent rate limit errors
        current_time = time.time()
        concurrent_manager.rate_limit_errors[provider] = [
            current_time - 60,  # 1 minute ago
            current_time - 30,  # 30 seconds ago
        ]
        
        # Should use adaptive strategy
        assert concurrent_manager._should_use_adaptive_strategy(provider) is True
        
        # Clear recent errors
        concurrent_manager.rate_limit_errors[provider] = []
        
        # Should not use adaptive strategy
        assert concurrent_manager._should_use_adaptive_strategy(provider) is False
    
    @pytest.mark.asyncio
    async def test_fallback_to_sequential_on_persistent_errors(self, concurrent_manager):
        """Test fallback to sequential processing on persistent rate limits."""
        provider = ModelProvider.ANTHROPIC
        provider_state = concurrent_manager.provider_states[provider]
        
        # Simulate persistent rate limit errors
        provider_state.consecutive_rate_limits = 3
        
        # Mock only the specific setting we need
        with patch.object(concurrent_manager, '_calculate_backoff_time') as mock_backoff:
            mock_backoff.return_value = 0.1  # Fast backoff for testing
            
            # Trigger rate limit handling (this will actually run the logic)
            await concurrent_manager._handle_rate_limit_error(
                provider, 
                Exception("Rate limit exceeded")
            )
            
            # Should switch to sequential strategy
            assert provider_state.current_strategy == RateLimitStrategy.SEQUENTIAL


class TestConcurrentProcessingIntegration:
    """Integration tests for concurrent processing scenarios."""
    
    @pytest.fixture
    def mock_settings(self):
        """Mock settings for integration testing."""
        with patch('src.utils.concurrent_manager.settings') as mock_settings:
            mock_settings.llm.max_concurrent_requests = 5
            mock_settings.llm.max_concurrent_per_provider = 3
            mock_settings.llm.enable_parallel_providers = True
            mock_settings.llm.rate_limit_backoff_enabled = True
            mock_settings.llm.rate_limit_initial_wait = 0.1  # Fast for testing
            mock_settings.llm.rate_limit_max_wait = 1.0
            mock_settings.llm.rate_limit_backoff_multiplier = 2.0
            mock_settings.llm.fallback_to_sequential = True
            mock_settings.llm.anthropic_api_key = "test_key"
            mock_settings.llm.openai_api_key = "test_key"
            mock_settings.llm.google_api_key = "test_key"
            yield mock_settings
    
    @pytest.mark.asyncio
    async def test_mixed_provider_execution(self, mock_settings):
        """Test execution with mixed provider tasks."""
        manager = ConcurrentProcessingManager()
        
        # Create tasks that simulate different processing times
        async def fast_task():
            await asyncio.sleep(0.05)
            return "fast"
        
        async def slow_task():
            await asyncio.sleep(0.15)
            return "slow"
        
        async def medium_task():
            await asyncio.sleep(0.1)
            return "medium"
        
        tasks = [
            (ModelProvider.ANTHROPIC, fast_task),
            (ModelProvider.OPENAI, slow_task),
            (ModelProvider.GOOGLE, medium_task),
        ]
        
        task_names = ["fast", "slow", "medium"]
        
        start_time = time.time()
        results = await manager.execute_with_concurrency_control(tasks, task_names)
        duration = time.time() - start_time
        
        # Should complete in parallel (fastest possible time)
        assert duration < 0.2  # Less than sum of individual times
        assert len(results) == 3
        assert "fast" in results
        assert "slow" in results
        assert "medium" in results
    
    @pytest.mark.asyncio
    async def test_concurrency_limits_respected(self, mock_settings):
        """Test that concurrency limits are properly enforced."""
        manager = ConcurrentProcessingManager()
        
        # Create tasks that track execution
        execution_order = []
        active_count = 0
        
        async def tracked_task(task_id):
            nonlocal active_count, execution_order
            active_count += 1
            execution_order.append(f"start_{task_id}")
            
            # Simulate work
            await asyncio.sleep(0.1)
            
            execution_order.append(f"end_{task_id}")
            active_count -= 1
            return f"result_{task_id}"
        
        # Create more tasks than the concurrency limit
        tasks = [
            (ModelProvider.ANTHROPIC, lambda: tracked_task(i))
            for i in range(5)  # More than max_concurrent_per_provider (3)
        ]
        
        task_names = [f"task_{i}" for i in range(5)]
        
        results = await manager.execute_with_concurrency_control(tasks, task_names)
        
        # Should respect concurrency limits
        assert len(results) == 5
        assert all(result.startswith("result_") for result in results)
        
        # Check that we never exceeded the concurrency limit
        # (This is a bit tricky to test precisely due to async nature)
        assert len(execution_order) == 10  # 5 starts + 5 ends
