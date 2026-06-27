"""Pydantic schemas for API requests and responses."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class TransactionCreate(BaseModel):
    category_id: int
    amount: str | int
    transaction_type: str
    description: str
    transaction_date: str


class TransactionUpdate(TransactionCreate):
    pass


class CategoryCreate(BaseModel):
    name: str
    category_type: str
    color: str = "#3B82F6"
    icon: str = "📁"


class CategoryUpdate(CategoryCreate):
    pass


class BudgetCreate(BaseModel):
    category_id: int
    month: int = Field(ge=1, le=12)
    year: int
    limit_amount: str | int


class BudgetUpdate(BudgetCreate):
    pass


class AnalyticsFilterQuery(BaseModel):
    year: int | None = None
    month: int | None = None
    category_id: int | None = None
    transaction_type: str | None = None


class DashboardFilterQuery(BaseModel):
    year: int | None = None
    month: int | None = None
    category_id: int | None = None
    transaction_type: str | None = None


class TransactionFilterQuery(BaseModel):
    search_text: str = ""
    transaction_type: str | None = None
    category_id: int | None = None
    month: int | None = None
    year: int | None = None
    page: int = 1
    page_size: int = 25


class AIChatRequest(BaseModel):
    message: str
    mode: str = "chat"
    stream: bool = True


class GoalPlanRequestBody(BaseModel):
    goal_name: str
    target_amount: float
    months: int


class ThemeUpdate(BaseModel):
    theme: str


class APIResponse(BaseModel):
    success: bool = True
    data: Any = None
    message: str | None = None
