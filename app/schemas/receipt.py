from pydantic import BaseModel, model_validator, Field
from typing import Optional
from app.utils.money import sum_discount, price_with_discount


class ReceiptItem(BaseModel):
    name: str
    quantity: Optional[int] = 0
    weight: Optional[float] = 0.0
    price: float
    discountLines: list[float] = Field(default_factory=list) #dla kazdego produktu utworz nowa, pusta liste
    discount: float = 0.0
    totalPrice: float
    priceWithDiscount: Optional[float] = None

    @model_validator(mode="after")
    def calculate_prices(self):
        self.discount = sum_discount(self.discountLines)
        self.priceWithDiscount = price_with_discount(self.totalPrice, self.discount)
        return self


class PetDeposit(BaseModel):
    name: str
    quantity: int
    price: float
    totalPrice: float


class ReceiptResponse(BaseModel):
    storeName: Optional[str] = None
    data: Optional[str] = None
    items: list[ReceiptItem]
    petDeposit: Optional[PetDeposit] = None
    total: Optional[float] = None
    currency: Optional[str] = "PLN"
