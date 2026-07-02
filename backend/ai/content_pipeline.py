import os
from dataclasses import dataclass

from backend.ai.gemini_client import GeminiClient
from backend.ai.groq_client import GroqClient
from backend.ai.prompt_builder import PromptBuilder
from backend.compliance.checker import ComplianceChecker, ComplianceResult

LLM_CLIENTS = {
    "gemini": GeminiClient,
    "groq": GroqClient,
}


@dataclass
class ContentDraft:
    template_name: str
    vars_used: dict
    raw_llm_output: str
    compliance_result: ComplianceResult
    final_content: str
    blocked: bool


class ContentPipeline:
    def __init__(self, provider: str | None = None):
        self.prompt_builder = PromptBuilder()
        provider = provider or os.environ.get("LLM_PROVIDER", "gemini")
        if provider not in LLM_CLIENTS:
            raise ValueError(f"Unknown LLM provider '{provider}'. Valid: {list(LLM_CLIENTS.keys())}")
        self.llm_client = LLM_CLIENTS[provider]()
        self.compliance_checker = ComplianceChecker()

    def generate(self, template_name: str, vars: dict) -> ContentDraft:
        prompt = self.prompt_builder.build(template_name, vars)
        raw_output = self.llm_client.generate(prompt, template_name=template_name)
        result = self.compliance_checker.check(raw_output, vars, intended_mfd_name=vars.get('mfd_name'))

        if result.blocked:
            print(f"[COMPLIANCE] BLOCKED template={template_name} reasons={result.reasons}")
            return ContentDraft(
                template_name=template_name,
                vars_used=vars,
                raw_llm_output=raw_output,
                compliance_result=result,
                final_content="",
                blocked=True,
            )

        return ContentDraft(
            template_name=template_name,
            vars_used=vars,
            raw_llm_output=raw_output,
            compliance_result=result,
            final_content=result.final_content,
            blocked=False,
        )
