from pydantic import BaseModel, Field


class PaginationResponse[SchemaT: BaseModel](BaseModel):
    page: int = Field(..., description="當前頁碼")
    size: int = Field(..., description="每頁筆數")
    total: int = Field(..., description="總筆數")
    items: list[SchemaT] = Field(..., description="資料列表")
