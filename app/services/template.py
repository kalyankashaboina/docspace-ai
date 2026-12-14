from app.schemas.template import DocumentTemplateResponse

TEMPLATES = (
    DocumentTemplateResponse(
        id="template-001",
        name="Business Report",
        description="Professional business performance and insights report.",
        category="Business",
        is_featured=True,
        prompt=(
            "Create a professional business performance report with an "
            "executive summary, key metrics, trends, risks, and recommendations."
        ),
    ),
    DocumentTemplateResponse(
        id="template-002",
        name="Project Proposal",
        description="Structured project scope, objectives and deliverables.",
        category="Business",
        is_featured=True,
        prompt=(
            "Draft a project proposal covering the problem, objectives, scope, "
            "deliverables, timeline, resources, risks, and success measures."
        ),
    ),
    DocumentTemplateResponse(
        id="template-003",
        name="Technical Documentation",
        description="Technical specifications, architecture and implementation.",
        category="Technical",
        is_featured=True,
        prompt=(
            "Prepare technical documentation with an overview, architecture, "
            "components, interfaces, implementation details, operations, and "
            "known limitations."
        ),
    ),
    DocumentTemplateResponse(
        id="template-004",
        name="Meeting Summary",
        description="Meeting notes, decisions and action items.",
        category="Productivity",
        is_featured=False,
        prompt=(
            "Create a concise meeting summary with attendees, discussion "
            "points, decisions, open questions, and action items with owners "
            "and due dates."
        ),
    ),
    DocumentTemplateResponse(
        id="template-005",
        name="Financial Analysis",
        description="Financial performance, trends and recommendations.",
        category="Finance",
        is_featured=False,
        prompt=(
            "Write a financial analysis with assumptions, performance metrics, "
            "comparisons, trends, risks, and actionable recommendations."
        ),
    ),
    DocumentTemplateResponse(
        id="template-006",
        name="Research Report",
        description="Research findings, evidence and conclusions.",
        category="Research",
        is_featured=False,
        prompt=(
            "Prepare a research report with the research question, methodology, "
            "evidence, findings, limitations, and conclusions."
        ),
    ),
)


class TemplateService:
    def get_templates(self) -> list[DocumentTemplateResponse]:
        return list(TEMPLATES)

    def get_template(self, template_id: str) -> DocumentTemplateResponse | None:
        return next((item for item in TEMPLATES if item.id == template_id), None)
