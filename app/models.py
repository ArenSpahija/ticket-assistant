"""Data models (schemas) for the API, validated with pydantic."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class Category(str, Enum):
    NETWORK = "network"
    WIFI_ROUTER = "wifi_router"
    HARDWARE = "hardware"
    SOFTWARE = "software"
    ACCOUNT = "account"
    OTHER = "other"


class Priority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TicketCreate(BaseModel):
    """What a user sends when opening a ticket."""

    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=5, max_length=4000)


class Classification(BaseModel):
    """Result of the classifier (AI model or rule-based fallback)."""

    category: Category
    priority: Priority
    suggestion: str = Field(max_length=1000)
    source: str = "rules"  # "llm" or "rules"


class Ticket(TicketCreate, Classification):
    """A stored ticket including its classification."""

    id: int
    created_at: datetime


class Stats(BaseModel):
    total: int
    by_category: dict[str, int]
    by_priority: dict[str, int]
