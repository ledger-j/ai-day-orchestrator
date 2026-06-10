"""Agent 3, Memory Agent.

Writes one Markdown file per project with frontmatter, a shareable project memory, plus
a MEMORY.md index. The format matches a file based agent memory: name, description and a
metadata block, then the body with links between related projects.
"""
from __future__ import annotations
import os
from ..models import Project


class MemoryAgent:
    name = "Memory Agent"

    def __init__(self, memory_dir: str):
        self.memory_dir = memory_dir
        os.makedirs(memory_dir, exist_ok=True)

    def run(self, projects: list[Project], synergies: list[dict]) -> dict:
        written = []
        index_lines = ["# Project memory index", ""]
        for proj in projects:
            slug = f"project-{proj.id.lower()}"
            related = sorted({pid for s in synergies if proj.id in s["projects"]
                              for pid in s["projects"] if pid != proj.id})
            links = " ".join(f"[[project-{r.lower()}]]" for r in related) or "none"
            status = "DEFERRED" if proj.deferred else "active"
            body = (
                f"---\n"
                f"name: {slug}\n"
                f"description: {proj.title}, {proj.importance} priority, "
                f"value {proj.value_eur:.0f} EUR, {proj.t_k:.0f}k tokens on {proj.tool}\n"
                f"metadata:\n  type: project\n---\n\n"
                f"{proj.title} ({proj.id}). Type {proj.type}, routed to {proj.tool}. "
                f"Importance {proj.importance}, urgent {proj.urgent}. Status {status}.\n\n"
                f"**Finance:** value {proj.value_eur:.0f} EUR, tokens {proj.t_k:.0f}k, "
                f"C_eff {proj.c_eff:.3f} EUR, TER {proj.ter:.1f} EUR per 1k, RoTS {proj.rots}.\n\n"
                f"**Note:** {proj.note or 'n/a'}.\n\n"
                f"**Splits:** {proj.split_into} file(s) to stay under the per task cap.\n\n"
                f"**Related:** {links}\n"
            )
            path = os.path.join(self.memory_dir, f"{slug}.md")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body)
            written.append(path)
            index_lines.append(
                f"- [{proj.title}]({slug}.md) - {proj.importance}, TER {proj.ter:.1f}, "
                f"{'deferred' if proj.deferred else 'funded'}")
        with open(os.path.join(self.memory_dir, "MEMORY.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(index_lines) + "\n")
        return {"written": written, "memory_dir": self.memory_dir}
