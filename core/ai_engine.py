from groq import Groq
from typing import Callable

MODEL = "llama-3.1-8b-instant"
GROQ_API_KEY = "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"

SYSTEM_PROMPT = """You are an expert technical and academic report writer.
You write clear, formal, well-structured content for project reports.
Your writing is professional, precise, and appropriately detailed.
Never use bullet points unless explicitly asked. Write in full paragraphs.
Do not include the section heading in your response — only the body content."""

def buildSectionPrompt(
    project_title: str,
    context: str,
    section_title: str,
    all_sections: list[str],
    section_index: int,
) -> str:
    sections_list = "\n".join(f"  - {s}" for s in all_sections)
    return f"""You are writing a section of a formal project report.

Project Title: {project_title}

Project Description:
{context}

This report contains the following sections:
{sections_list}

Your task: Write the content for the section titled "{section_title}".

Guidelines:
- Write 2 to 4 paragraphs of formal academic/professional prose.
- Be specific to the project described above.
- Maintain consistency with what other sections of this report would say.
- Do NOT include the section heading itself.
- Do NOT use bullet points or numbered lists.
- Use formal, third-person academic language.
"""

def generateReportContent(
    project_title: str,
    context: str,
    sections: list[str],
    api_key: str,
    on_section_done: Callable[[str, int, int], None] | None = None,
) -> dict[str, str]:
    client = Groq(api_key=api_key)
    results: dict[str, str] = {}
    total = len(sections)

    for i, section_title in enumerate(sections):
        prompt = buildSectionPrompt(
            project_title=project_title,
            context=context,
            section_title=section_title,
            all_sections=sections,
            section_index=i,
        )

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=1024,
        )

        generated = response.choices[0].message.content.strip()
        results[section_title] = generated

        if on_section_done:
            on_section_done(section_title, i + 1, total)

    return results
