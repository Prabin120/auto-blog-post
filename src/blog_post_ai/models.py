from pydantic import BaseModel, Field
from typing import List

class BlogPost(BaseModel):
    title: str = Field(..., description=" SEO-optimized title of the blog post")
    slug: str = Field(..., description="URL-friendly slug generated from the title")
    author: str = Field(..., description="Name of the technical author")
    content: str = Field(..., description="Full blog post content in HTML format with Tailwind CSS classes")
    category: str = Field(..., description="Category of the blog post")
    tags: List[str] = Field(..., description="List of relevant tags")
    featured: bool = Field(default=False, description="Whether the post should be featured")
    status: str = Field(default="draft", description="Publication status")
