"""
Secure configuration management for LLM2LTL system.
"""

import os
from typing import Dict, Any


def get_config() -> Dict[str, Any]:
    """Get configuration from environment variables."""
    api_key = os.getenv('LLM_API_KEY')

    if not api_key:
        raise ValueError(
            "LLM_API_KEY environment variable is required. "
            "Set it with: export LLM_API_KEY='your_api_key_here'"
        )

    return {
        'api_host': os.getenv('LLM_API_HOST', 'aigc.x-see.cn'),
        'api_key': api_key,
        'model': os.getenv('LLM_MODEL', 'gpt-5.1'),
        'temperature': float(os.getenv('LLM_TEMPERATURE', '0.1')),
        'max_tokens': int(os.getenv('LLM_MAX_TOKENS', '1500')),
    }


def validate_config(config: Dict[str, Any]) -> bool:
    """Validate configuration parameters."""
    required_keys = ['api_host', 'api_key', 'model']

    for key in required_keys:
        if not config.get(key):
            print(f"❌ 配置错误: 缺少必要的配置项 {key}")
            return False

    # Validate temperature and max_tokens ranges
    if not (0.0 <= config['temperature'] <= 2.0):
        print("❌ 配置错误: temperature 必须在 0.0-2.0 范围内")
        return False

    if not (1 <= config['max_tokens'] <= 8000):
        print("❌ 配置错误: max_tokens 必须在 1-8000 范围内")
        return False

    return True