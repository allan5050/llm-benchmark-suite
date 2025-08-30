"""
main.py

Main entry point for the LLM Optimizer application.
Handles initialization, setup verification, and launches the dashboard.
"""

import sys
import logging
import asyncio
from pathlib import Path
from typing import Optional
import colorlog

from config.settings import settings
from src.dashboard.app import run_dashboard
from src.core.llm_client import UnifiedLLMClient
from src.core.extractor import ExtractionOrchestrator
from src.utils.logging_config import configure_logging


def setup_logging():
    """Configure logging using centralized configuration."""
    configure_logging(use_color=True)
    
    # Reduce noise from HTTP libraries and web frameworks
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    logging.getLogger("dash").setLevel(logging.WARNING)
    
    # Reduce noise from our own modules when not needed
    if not settings.verbose_logging:
        logging.getLogger("src.dashboard.callbacks.tab_callbacks").setLevel(logging.INFO)
        logging.getLogger("src.dashboard.callbacks.general_callbacks").setLevel(logging.INFO)
        # Set werkzeug to ERROR level to reduce HTTP request logging
        logging.getLogger("werkzeug").setLevel(logging.ERROR)


def verify_setup() -> bool:
    """
    Verify that the application is properly configured.
    
    Returns:
        True if setup is valid, False otherwise
    """
    logger = logging.getLogger(__name__)
    
    print("\n" + "="*60)
    print("THE MODEL KITCHEN - Setup Verification")
    print("="*60 + "\n")
    
    # Check for API keys
    has_api_key = False
    available_providers = []
    
    if settings.llm.anthropic_api_key:
        available_providers.append("[OK] Anthropic Claude")
        has_api_key = True
    else:
        print("[WARN] Anthropic API key not found")
    
    if settings.llm.openai_api_key:
        available_providers.append("[OK] OpenAI GPT")
        has_api_key = True
    else:
        print("[WARN] OpenAI API key not found")
    
    if settings.llm.google_api_key:
        available_providers.append("[OK] Google Gemini")
        has_api_key = True
    else:
        print("[WARN] Google API key not found")
    
    if not has_api_key:
        print("\n[ERROR] No API keys configured!")
        print("\nPlease add at least one API key to your .env file:")
        print("  - ANTHROPIC_API_KEY")
        print("  - OPENAI_API_KEY")
        print("  - GOOGLE_API_KEY")
        return False
    
    print("\nAvailable Providers:")
    for provider in available_providers:
        print(f"  {provider}")
    
    # Check data directories
    print("\nData Directories:")
    directories = {
        "Images": settings.data.images_dir,
        "Ground Truth": settings.data.ground_truth_dir,
        "Results": settings.data.results_dir,
        "Cache": settings.data.cache_dir
    }
    
    for name, path in directories.items():
        if path.exists():
            file_count = len(list(path.glob("*")))
            print(f"  [OK] {name}: {path} ({file_count} files)")
        else:
            print(f"  [WARN] {name}: {path} (creating...)")
            path.mkdir(parents=True, exist_ok=True)
    
    # Check for test images
    image_files = list(settings.data.images_dir.glob("*.png")) + \
                  list(settings.data.images_dir.glob("*.jpg"))
    
    if not image_files:
        print("\n[WARN] No test images found in data/images/")
        print("  Please add PNG or JPG images to benchmark")
        print("\n  Generating sample data for demo...")
        generate_sample_data()
    else:
        print(f"\n[OK] Found {len(image_files)} test images")
    
    # Test LLM client initialization
    try:
        client = UnifiedLLMClient()
        models = client.get_available_models()
        total_models = sum(len(m) for m in models.values())
        print(f"\n[OK] LLM client initialized with {total_models} models")
    except Exception as e:
        print(f"\n[ERROR] Failed to initialize LLM client: {e}")
        return False
    
    print("\n" + "="*60)
    print("[OK] Setup verification complete!")
    print("="*60 + "\n")
    
    return True


def generate_sample_data():
    """Generate sample images and ground truth for testing."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    
    logger = logging.getLogger(__name__)
    
    # Sample texts for different document types
    samples = {
        "receipt": {
            "text": """STORE RECEIPT
Date: 2024-01-15
Time: 14:32

Items:
Coffee         $4.50
Sandwich       $8.75
Cookie         $2.25
---------------
Subtotal:     $15.50
Tax:           $1.24
TOTAL:        $16.74

Thank you!""",
            "filename": "sample_receipt.png"
        },
        "table": {
            "text": """Product Sales Q4 2023

Product    | Units | Revenue
-----------|-------|--------
Widget A   | 1,234 | $12,340
Widget B   | 2,345 | $46,900
Widget C   | 3,456 | $103,680
-----------|-------|--------
Total      | 7,035 | $162,920""",
            "filename": "sample_table.png"
        },
        "document": {
            "text": """MEMORANDUM

To: All Staff
From: Management
Date: January 15, 2024
Re: Quarterly Performance

This quarter has shown remarkable 
growth across all departments. Sales 
increased by 23% year-over-year, while 
operational efficiency improved by 15%.

Key achievements:
• New client acquisitions: 47
• Customer retention rate: 92%
• Employee satisfaction: 4.2/5.0

Best regards,
The Management Team""",
            "filename": "sample_memo.png"
        }
    }
    
    for doc_type, data in samples.items():
        # Create image with text
        img = Image.new('RGB', (600, 400), color='white')
        draw = ImageDraw.Draw(img)
        
        # Try to use a monospace font
        try:
            font = ImageFont.truetype("consolas.ttf", 16)
        except:
            font = ImageFont.load_default()
        
        # Draw text
        draw.multiline_text((20, 20), data['text'], fill='black', font=font)
        
        # Save image
        image_path = settings.data.images_dir / data['filename']
        img.save(image_path)
        logger.info(f"Generated sample image: {image_path}")
        
        # Save ground truth
        gt_path = settings.data.ground_truth_dir / f"{Path(data['filename']).stem}.txt"
        gt_path.write_text(data['text'])
        logger.info(f"Generated ground truth: {gt_path}")
    
    print(f"  [OK] Generated {len(samples)} sample images with ground truth")


async def run_demo_benchmark():
    """Run a quick benchmark to ensure everything works."""
    logger = logging.getLogger(__name__)
    
    print("\nRunning quick test benchmark...")
    
    try:
        orchestrator = ExtractionOrchestrator()
        
        # Get first available model
        client = UnifiedLLMClient()
        available = client.get_available_models()
        
        if not available:
            print("[ERROR] No models available for testing")
            return
        
        provider = list(available.keys())[0]
        model = available[provider][0]
        
        # Get first test image
        images = list(settings.data.images_dir.glob("*.png")) + list(settings.data.images_dir.glob("*.jpg"))
        if not images:
            print("[ERROR] No test images found")
            return
        
        test_image = str(images[0])
        
        # Load or create ground truth
        gt_path = settings.data.ground_truth_dir / f"{images[0].stem}.txt"
        if gt_path.exists():
            ground_truth = gt_path.read_text()
        else:
            ground_truth = "Sample text for testing"
        
        print(f"  Testing {provider}:{model} on {images[0].name}")
        
        # Run single benchmark
        from config.models import ModelProvider
        result = await orchestrator.benchmark_single(
            model_name=model,
            provider=ModelProvider(provider),
            image_path=test_image,
            ground_truth=ground_truth,
            use_judge=False  # Skip judge for quick test
        )
        
        print(f"  [OK] Test completed!")
        print(f"     Composite Score: {result.metrics.composite_score:.2f}/100")
        print(f"     Processing Time: {result.total_time:.2f}s")
        
    except Exception as e:
        logger.error(f"Test benchmark failed: {e}")
        print(f"  [WARN] Test failed: {e}")
        print("     The dashboard will still run, but check your configuration")


def main():
    """Main entry point."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    print("""
    ============================================================
                                                              
                 THE MODEL KITCHEN                         
             Live LLM Performance Lab                         
                                                              
                                                              
         Comparing LLM Performance with Dash Plotly           
                                                              
    ============================================================
    """)
    
    # Verify setup
    if not verify_setup():
        logger.error("Setup verification failed. Please check configuration.")
        sys.exit(1)
    
    # Optional: Run test benchmark
    if "--test" in sys.argv:
        asyncio.run(run_demo_benchmark())
    
    # Launch dashboard
    try:
        print(f"\nStarting dashboard at http://{settings.dashboard.host}:{settings.dashboard.port}")
        print("\nTips for the demo:")
        print("  1. Select multiple models to compare")
        print("  2. Choose varied image types (receipts, tables, documents)")
        print("  3. Click 'Run Benchmark' to start processing")
        print("  4. Use 'Refresh Visualizations' to update charts")
        print("  5. Check the 'Live Coding Area' for demo modifications")
        print("\nPress Ctrl+C to stop the server\n")
        
        run_dashboard()
        
    except KeyboardInterrupt:
        print("\n\nShutting down gracefully...")
        logger.info("Application stopped by user")
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()