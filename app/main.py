"""REST API for the AI ticket assistant."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query

from app import db
from app.classifier import classify
from app.models import Category, Priority, Stats, Ticket, TicketCreate


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="AI Ticket Assistant",
    description="Classifies IT support tickets by category and priority and suggests a first troubleshooting step.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/tickets", response_model=Ticket, status_code=201)
def create_ticket(ticket: TicketCreate) -> Ticket:
    result = classify(ticket.title, ticket.description)
    return db.insert_ticket(ticket, result)


@app.get("/tickets", response_model=list[Ticket])
def list_tickets(
    category: Category | None = Query(default=None),
    priority: Priority | None = Query(default=None),
) -> list[Ticket]:
    return db.list_tickets(
        category=category.value if category else None,
        priority=priority.value if priority else None,
    )


@app.get("/tickets/{ticket_id}", response_model=Ticket)
def get_ticket(ticket_id: int) -> Ticket:
    ticket = db.get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.get("/stats", response_model=Stats)
def get_stats() -> Stats:
    return Stats(**db.stats())
