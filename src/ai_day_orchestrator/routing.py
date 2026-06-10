"""Price table and type to tool routing. Mirror of prices.md."""

PRICES = {
    # tool id: (input per 1k, output per 1k, peak multiplier)
    "claude_opus":      (0.005,   0.025,   1.7),
    "claude_sonnet":    (0.003,   0.015,   1.7),
    "claude_haiku":     (0.001,   0.005,   1.7),
    "gemini_flash":     (0.0003,  0.0025,  1.0),
    "deepseek_v4flash": (0.00014, 0.00028, 1.0),
    "deepseek_v4pro":   (0.00174, 0.00348, 1.0),
    "perplexity_sonar": (0.001,   0.001,   1.0),
    "kimi_2_6":         (0.0006,  0.0025,  1.0),
    "free_models":      (0.0,     0.0,     1.0),
}

TYPE_TO_TOOL = {
    "research":            "perplexity_sonar",
    "library_structure":   "deepseek_v4flash",
    "standardised_coding": "gemini_flash",
    "core_coding":         "claude_sonnet",
    "orchestration":       "claude_sonnet",
    "tests":               "gemini_flash",
    "polish":              "free_models",
}


def route(project_type: str, preferred: str | None = None) -> str:
    if preferred and preferred in PRICES:
        return preferred
    return TYPE_TO_TOOL.get(project_type, "gemini_flash")


def is_claude(tool: str) -> bool:
    return tool.startswith("claude")
