"""
Core LTL processing: LLM → TuLiP synthesis → Controller
Simplified, direct implementation following Linus's principles.
"""

import requests
import json
import warnings
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

# Suppress TuLiP warnings
warnings.filterwarnings("ignore", category=UserWarning, module="tulip")


@dataclass
class ProcessingResult:
    """Result of LTL processing."""
    success: bool
    error: Optional[str] = None
    controller: Optional[Any] = None
    stats: Optional[Dict[str, int]] = None
    llm_response: Optional[str] = None
    parsed_spec: Optional[Dict[str, Any]] = None


class LTLController:
    """Main controller for LLM→LTL→TuLiP processing."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize with configuration."""
        from .config import get_config, validate_config

        self.config = config or get_config()
        if not validate_config(self.config):
            raise ValueError("Invalid configuration - check API key and required settings")

    def process(self, task_description: str) -> ProcessingResult:
        """
        Complete LLM→TuLiP processing pipeline.

        Args:
            task_description: Natural language description of the task

        Returns:
            ProcessingResult with synthesis outcome
        """
        # Step 1: Generate LTL specification using LLM
        llm_response = self._call_llm(task_description)
        if llm_response.startswith("错误："):
            return ProcessingResult(success=False, error=f"LLM调用失败: {llm_response}")

        # Step 2: Parse LTL specification
        parsed_spec = self._parse_ltl_spec(llm_response)
        if not self._validate_spec(parsed_spec):
            return ProcessingResult(success=False, error="生成的规范不兼容TuLiP")

        # Step 3: TuLiP synthesis
        synthesis_result = self._synthesize_controller(parsed_spec)
        if not synthesis_result.success:
            return ProcessingResult(
                success=False,
                error=synthesis_result.error,
                llm_response=llm_response,
                parsed_spec=parsed_spec
            )

        return ProcessingResult(
            success=True,
            controller=synthesis_result.controller,
            stats=synthesis_result.stats,
            llm_response=llm_response,
            parsed_spec=parsed_spec
        )

    def _call_llm(self, task_description: str) -> str:
        """Call LLM API to generate LTL specification."""
        system_prompt = """生成简单的无人机LTL规范，只使用安全约束。

格式：
环境变量：
battery_low: boolean // 电池电量低

系统变量：
returning: boolean // 返航状态

安全约束：
[](battery_low -> returning) // 电量低必须返航

严格按照这个格式输出。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": task_description}
        ]

        try:
            response = requests.post(
                f"http://{self.config['api_host']}/v1/chat/completions",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.config['api_key']}"
                },
                json={
                    "model": self.config['model'],
                    "messages": messages,
                    "temperature": self.config['temperature'],
                    "max_tokens": self.config['max_tokens'],
                    "stream": True
                },
                stream=True,
                timeout=60
            )

            if response.status_code != 200:
                return f"错误：API调用失败 (状态码: {response.status_code})"

            # Parse streaming response
            content = ""
            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data_str = line[6:]
                        if data_str.strip() == '[DONE]':
                            break
                        try:
                            data = json.loads(data_str)
                            if 'choices' in data and data['choices']:
                                delta = data['choices'][0].get('delta', {})
                                if 'content' in delta:
                                    content += delta['content']
                        except json.JSONDecodeError:
                            continue

            return content.strip() if content else "错误：无响应内容"

        except Exception as e:
            return f"错误：{e}"

    def _parse_ltl_spec(self, spec_text: str) -> Dict[str, Any]:
        """Parse LTL specification into TuLiP format."""
        env_vars = {}
        sys_vars = {}
        env_safety = []
        sys_safety = []

        current_section = None

        for line in spec_text.split('\n'):
            line = line.strip()

            # Identify sections
            if "环境变量" in line or "Environment Variables" in line:
                current_section = "env_vars"
                continue
            elif "系统变量" in line or "System Variables" in line:
                current_section = "sys_vars"
                continue
            elif "安全约束" in line or "Safety Constraints" in line:
                current_section = "safety"
                continue

            # Parse variables
            if current_section in ["env_vars", "sys_vars"] and ":" in line and "boolean" in line.lower():
                var_name = line.split(":")[0].strip()
                if current_section == "env_vars":
                    env_vars[var_name] = "boolean"
                else:
                    sys_vars[var_name] = "boolean"

            # Parse constraints
            elif line.startswith("[]"):
                constraint = line[2:]  # Remove []
                if "//" in constraint:
                    constraint = constraint.split("//")[0].strip()

                if not constraint:
                    continue

                # Determine if constraint involves environment variables
                if self._constraint_involves_env_vars(constraint, env_vars):
                    env_safety.append(constraint)
                else:
                    sys_safety.append(constraint)

        return {
            'env_vars': env_vars,
            'sys_vars': sys_vars,
            'env_safety': env_safety,
            'sys_safety': sys_safety
        }

    def _constraint_involves_env_vars(self, constraint: str, env_vars: Dict[str, str]) -> bool:
        """Check if constraint involves environment variables."""
        for var_name in env_vars.keys():
            if var_name in constraint:
                return True
        return False

    def _validate_spec(self, spec: Dict[str, Any]) -> bool:
        """Validate that specification is compatible with TuLiP."""
        # Must have at least one variable
        total_vars = len(spec.get('env_vars', {})) + len(spec.get('sys_vars', {}))
        if total_vars == 0:
            return False

        # Must have at least one constraint
        total_constraints = len(spec.get('env_safety', [])) + len(spec.get('sys_safety', []))
        if total_constraints == 0:
            return False

        return True

    def _synthesize_controller(self, spec: Dict[str, Any]) -> ProcessingResult:
        """Synthesize controller using TuLiP."""
        try:
            from tulip import spec as tulip_spec
            from tulip import synth
        except ImportError:
            return ProcessingResult(success=False, error='TuLiP未安装。请运行: pip install tulip-control')

        try:
            # Create TuLiP GR(1) specification
            gr1_spec = tulip_spec.GRSpec(
                env_vars=spec['env_vars'],
                sys_vars=spec['sys_vars'],
                env_init=[],
                sys_init=[],  # Let TuLiP choose initial states
                env_safety=spec['env_safety'],
                env_prog=[],  # No liveness goals for now
                sys_safety=spec['sys_safety'],
                sys_prog=[]   # No liveness goals for now
            )

            # Synthesize controller
            ctrl = synth.synthesize(gr1_spec)

            if ctrl is None:
                return ProcessingResult(success=False, error='合成失败：规范可能不可实现')

            # Calculate statistics
            num_states = len(ctrl.nodes())
            num_transitions = len(ctrl.edges())

            return ProcessingResult(
                success=True,
                controller=ctrl,
                stats={
                    'states': num_states,
                    'transitions': num_transitions,
                    'env_vars': len(spec['env_vars']),
                    'sys_vars': len(spec['sys_vars']),
                    'total_constraints': len(spec['env_safety']) + len(spec['sys_safety'])
                }
            )

        except Exception as e:
            return ProcessingResult(success=False, error=f'TuLiP合成失败: {e}')


def create_controller(config: Optional[Dict[str, Any]] = None) -> LTLController:
    """Factory function to create LTL controller."""
    return LTLController(config)