"""Intent Resolution Service

Classifica a intenção do usuário baseado em hints e padrões.
"""

from app.domain.models.intent import ResolvedIntent


ADVISOR_HINTS = [
    "o que você me sugere",
    "o que você sugere",
    "como melhorar",
    "melhorar este projeto",
    "mais próximo de um copiloto",
    "o que dá para melhorar",
    "quais melhorias",
    "como deixar melhor",
]

CREATE_FEATURE_HINTS = [
    "adicione",
    "adicionar",
    "crie",
    "criar",
    "implemente",
    "implementar",
    "gera uma funcionalidade",
    "gerar uma funcionalidade",
    "nova funcionalidade",
    "novo endpoint",
    "nova rota",
]

BUGFIX_HINTS = [
    "corrija",
    "corrigir",
    "conserte",
    "consertar",
    "bug",
    "erro",
    "falha",
    "quebrou",
    "não funciona",
]

REFACTOR_HINTS = [
    "refatore",
    "refatorar",
    "reorganize",
    "reorganizar",
    "ajuste",
    "melhore a estrutura",
    "sem mudar o comportamento",
]

DIAGNOSE_HINTS = [
    "diagnostique",
    "diagnóstico",
    "investigue",
    "investigar",
    "analise esse erro",
    "analisa esse erro",
    "por que isso acontece",
]

EXPLAIN_HINTS = [
    "explique",
    "me explica",
    "o que isso faz",
    "como isso funciona",
    "qual a função de",
]


def _contains_any(text: str, hints: list[str]) -> bool:
    """Verifica se o texto contém alguma das hints"""
    return any(hint in text for hint in hints)


def resolve_intent(prompt: str) -> ResolvedIntent:
    """Resolve a intenção do usuário baseado no prompt"""
    prompt_lower = prompt.strip().lower()

    if _contains_any(prompt_lower, ADVISOR_HINTS):
        return ResolvedIntent(
            mode="advisor",
            intent="advisor",
            reasoning="Prompt asks for strategic suggestions rather than direct code execution.",
        )

    if _contains_any(prompt_lower, EXPLAIN_HINTS):
        return ResolvedIntent(
            mode="advisor",
            intent="explain",
            reasoning="Prompt asks for explanation or understanding before any code change.",
        )

    if _contains_any(prompt_lower, DIAGNOSE_HINTS):
        return ResolvedIntent(
            mode="builder",
            intent="diagnose",
            reasoning="Prompt asks to investigate a problem or understand a failure.",
        )

    if _contains_any(prompt_lower, CREATE_FEATURE_HINTS):
        return ResolvedIntent(
            mode="builder",
            intent="create_feature",
            reasoning="Prompt requests implementation of a new capability.",
        )

    if _contains_any(prompt_lower, BUGFIX_HINTS):
        return ResolvedIntent(
            mode="builder",
            intent="bugfix",
            reasoning="Prompt suggests fixing an existing issue.",
        )

    if _contains_any(prompt_lower, REFACTOR_HINTS):
        return ResolvedIntent(
            mode="builder",
            intent="refactor",
            reasoning="Prompt requests structural improvement while preserving behavior.",
        )

    return ResolvedIntent(
        mode="advisor",
        intent="explain",
        reasoning="Fallback classification used for ambiguous prompts until the system gathers more evidence.",
    )

