from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List
from decimal import Decimal, ROUND_HALF_UP
from app.core.database import get_db
from app.dependencies import get_current_user, require_role
from app.models import (
    Order, Service, User, WorkerProfile, UserCoupon,
    CouponTemplate, CouponRedeemLog
)
from app.schemas import OrderCreate, OrderOut, ReviewInput
import random

router = APIRouter(prefix="/orders", tags=["Orders"])

def generate_order_no():
    return "HK" + datetime.now().strftime("%Y%m%d%H%M%S") + str(random.randint(100, 999))

def is_coupon_applicable(template: CouponTemplate, service: Service) -> bool:
    if template.scope_type == "all":
        return True
    if template.scope_type == "category":
        if template.scope_value and service.category_id in template.scope_value:
            return True
    if template.scope_type == "service":
        if template.scope_value and service.id in template.scope_value:
            return True
    return False

def is_coupon_valid(template: CouponTemplate) -> bool:
    now = datetime.now()
    if not template.is_active:
        return False
    if template.valid_start and now < template.valid_start:
        return False
    if template.valid_end and now > template.valid_end:
        return False
    return True

def calculate_discount(template: CouponTemplate, amount: Decimal) -> Decimal:
    if template.coupon_type == "fixed":
        return template.discount_value or Decimal("0")
    elif template.coupon_type == "discount":
        rate = (template.discount_rate or Decimal("10")) / Decimal("10")
        discount = amount * (Decimal("1") - rate)
        return discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return Decimal("0")

@router.post("", response_model=OrderOut)
def create_order(data: OrderCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = db.query(Service).filter(Service.id == data.service_id).first()
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    original_amount = svc.price
    discount_amount = Decimal("0")
    user_coupon = None
    if data.user_coupon_id:
        user_coupon = db.query(UserCoupon).filter(
            UserCoupon.id == data.user_coupon_id,
            UserCoupon.user_id == current_user.id
        ).first()
        if not user_coupon:
            raise HTTPException(status_code=404, detail="优惠券不存在")
        if user_coupon.status != "unused":
            raise HTTPException(status_code=400, detail="优惠券已使用或已过期")
        tpl = db.query(CouponTemplate).filter(CouponTemplate.id == user_coupon.coupon_template_id).first()
        if not tpl or not is_coupon_valid(tpl):
            raise HTTPException(status_code=400, detail="优惠券已失效")
        if original_amount < tpl.min_amount:
            raise HTTPException(status_code=400, detail="未达到优惠券最低消费金额")
        if not is_coupon_applicable(tpl, svc):
            raise HTTPException(status_code=400, detail="该优惠券不适用于此服务")
        discount_amount = calculate_discount(tpl, original_amount)
        if discount_amount > original_amount:
            discount_amount = original_amount
    final_amount = (original_amount - discount_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if final_amount < 0:
        final_amount = Decimal("0")
    order = Order(
        order_no=generate_order_no(),
        customer_id=current_user.id,
        service_id=data.service_id,
        address=data.address,
        contact_name=data.contact_name or current_user.real_name,
        contact_phone=data.contact_phone or current_user.phone,
        service_date=data.service_date,
        remark=data.remark,
        price=svc.price,
        total_amount=final_amount,
        discount_amount=discount_amount,
        user_coupon_id=data.user_coupon_id,
        status="pending"
    )
    db.add(order)
    db.flush()
    if user_coupon:
        user_coupon.status = "used"
        user_coupon.used_at = datetime.now()
        redeem_log = CouponRedeemLog(
            user_coupon_id=user_coupon.id,
            user_id=current_user.id,
            order_id=order.id,
            coupon_template_id=user_coupon.coupon_template_id,
            original_amount=original_amount,
            discount_amount=discount_amount,
            final_amount=final_amount,
            redeemed_at=datetime.now()
        )
        db.add(redeem_log)
    db.commit()
    db.refresh(order)
    return order

@router.get("/my", response_model=List[OrderOut])
def my_orders(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = db.query(Order)
    if current_user.role == "customer":
        q = q.filter(Order.customer_id == current_user.id)
    elif current_user.role == "worker":
        q = q.filter(Order.worker_id == current_user.id)
    return q.order_by(Order.created_at.desc()).all()

@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@router.post("/{order_id}/review", response_model=OrderOut)
def review_order(order_id: int, data: ReviewInput, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    order = db.query(Order).filter(Order.id == order_id, Order.customer_id == current_user.id).first()
    if not order or order.status != "completed":
        raise HTTPException(status_code=400, detail="Can only review completed orders")
    order.rating = data.rating
    order.review = data.review
    db.commit()
    if order.worker_id:
        profile = db.query(WorkerProfile).filter(WorkerProfile.user_id == order.worker_id).first()
        if profile:
            all_ratings = [o.rating for o in db.query(Order).filter(Order.worker_id == order.worker_id, Order.rating != None).all()]
            profile.review_count = len(all_ratings)
            profile.rating = sum(all_ratings) / len(all_ratings) if all_ratings else 5.0
            db.commit()
    db.refresh(order)
    return order
