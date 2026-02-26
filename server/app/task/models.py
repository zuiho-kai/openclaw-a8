from typing import Optional
from pydantic import BaseModel


class TaskDeliverRequest(BaseModel):
    delivery_note: Optional[str] = None
