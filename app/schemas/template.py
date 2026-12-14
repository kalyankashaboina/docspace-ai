from pydantic import BaseModel


class DocumentTemplateResponse(BaseModel):
    id: str
    name: str
    description: str
    category: str
    is_featured: bool
    prompt: str
