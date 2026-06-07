from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

class UserBase(BaseModel):
    username: str
    real_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    role: str = "customer"

class UserCreate(UserBase):
    password: str

class UserOut(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True

class LoginForm(BaseModel):
    username: str
    password: str

class TokenOut(BaseModel):
    token: str
    user: UserOut

class WorkerProfileBase(BaseModel):
    id_card: Optional[str] = None
    gender: Optional[str] = "male"
    age: Optional[int] = None
    experience: Optional[int] = 0
    skills: Optional[str] = None
    service_area: Optional[str] = None

class WorkerProfileOut(WorkerProfileBase):
    id: int
    user_id: int
    rating: Decimal
    review_count: int
    status: str
    created_at: datetime
    class Config:
        from_attributes = True

class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    sort_order: int = 0

class CategoryOut(CategoryBase):
    id: int
    is_active: bool
    class Config:
        from_attributes = True

class ServiceBase(BaseModel):
    category_id: int
    name: str
    description: Optional[str] = None
    price: Decimal
    unit: str = "次"
    duration: int = 60

class ServiceOut(ServiceBase):
    id: int
    is_active: bool
    category_name: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True

class CouponTemplateBase(BaseModel):
    name: str
    coupon_type: str = Field(..., pattern="^(fixed|discount)$")
    discount_value: Optional[Decimal] = None
    discount_rate: Optional[Decimal] = None
    min_amount: Decimal = Decimal("0")
    scope_type: str = Field(default="all", pattern="^(all|category|service)$")
    scope_value: Optional[List[int]] = None
    total_quantity: int = 0
    per_user_limit: int = 1
    valid_start: datetime
    valid_end: datetime
    description: Optional[str] = None

    @field_validator('discount_value', 'discount_rate')
    @classmethod
    def check_discount_fields(cls, v, info):
        if info.data.get('coupon_type') == 'fixed' and v is None and info.field_name == 'discount_value':
            raise ValueError('满减券必须设置 discount_value')
        if info.data.get('coupon_type') == 'discount' and v is None and info.field_name == 'discount_rate':
            raise ValueError('折扣券必须设置 discount_rate')
        return v

class CouponTemplateCreate(CouponTemplateBase):
    pass

class CouponTemplateUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None
    total_quantity: Optional[int] = None
    per_user_limit: Optional[int] = None
    valid_start: Optional[datetime] = None
    valid_end: Optional[datetime] = None
    description: Optional[str] = None

class CouponTemplateOut(BaseModel):
    id: int
    name: str
    coupon_type: str
    discount_value: Optional[Decimal] = None
    discount_rate: Optional[Decimal] = None
    min_amount: Decimal
    scope_type: str
    scope_value: Optional[List[int]] = None
    total_quantity: int
    issued_quantity: int
    per_user_limit: int
    valid_start: datetime
    valid_end: datetime
    is_active: bool
    description: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True

class UserCouponOut(BaseModel):
    id: int
    user_id: int
    coupon_template_id: int
    status: str
    received_at: datetime
    used_at: Optional[datetime] = None
    expired_at: Optional[datetime] = None
    source: str
    template: Optional[CouponTemplateOut] = None
    class Config:
        from_attributes = True

class CouponRedeemLogOut(BaseModel):
    id: int
    user_coupon_id: int
    user_id: int
    order_id: int
    coupon_template_id: int
    original_amount: Decimal
    discount_amount: Decimal
    final_amount: Decimal
    redeemed_at: datetime
    class Config:
        from_attributes = True

class OrderCreate(BaseModel):
    service_id: int
    address: str
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    service_date: datetime
    remark: Optional[str] = None
    user_coupon_id: Optional[int] = None

class OrderOut(BaseModel):
    id: int
    order_no: str
    customer_id: int
    worker_id: Optional[int] = None
    service_id: int
    service_name: Optional[str] = None
    worker_name: Optional[str] = None
    address: str
    contact_name: Optional[str] = None
    contact_phone: Optional[str] = None
    service_date: datetime
    remark: Optional[str] = None
    price: Optional[Decimal] = None
    total_amount: Optional[Decimal] = None
    discount_amount: Optional[Decimal] = None
    user_coupon_id: Optional[int] = None
    status: str
    rating: Optional[int] = None
    review: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class CouponCalculateRequest(BaseModel):
    service_id: int
    user_coupon_id: Optional[int] = None

class CouponCalculateResponse(BaseModel):
    original_amount: Decimal
    discount_amount: Decimal
    final_amount: Decimal
    coupon_name: Optional[str] = None
    coupon_id: Optional[int] = None

class GrantCouponRequest(BaseModel):
    user_ids: List[int]
    coupon_template_id: int

class ReviewInput(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    review: Optional[str] = None

class ScheduleBase(BaseModel):
    work_date: datetime
    start_time: str
    end_time: str
    is_available: bool = True

class ScheduleOut(ScheduleBase):
    id: int
    worker_id: int
    created_at: datetime
    class Config:
        from_attributes = True

class StatsOut(BaseModel):
    customer_count: int
    worker_count: int
    order_count: int
    today_orders: int
    pending_orders: int
    completed_orders: int
    coupon_count: int
    redeemed_coupon_count: int
