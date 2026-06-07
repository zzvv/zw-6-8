from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Optional
from decimal import Decimal, ROUND_HALF_UP
from app.core.database import get_db
from app.dependencies import get_current_user, require_role
from app.models import (
    User, Service, CouponTemplate, UserCoupon, CouponRedeemLog, Order, ServiceCategory
)
from app.schemas import (
    CouponTemplateCreate, CouponTemplateUpdate, CouponTemplateOut,
    UserCouponOut, CouponRedeemLogOut, CouponCalculateRequest,
    CouponCalculateResponse, GrantCouponRequest
)

router = APIRouter(prefix="/coupons", tags=["Coupons"])


def calculate_discount(template: CouponTemplate, amount: Decimal) -> Decimal:
    if template.coupon_type == "fixed":
        return template.discount_value or Decimal("0")
    elif template.coupon_type == "discount":
        rate = (template.discount_rate or Decimal("10")) / Decimal("10")
        discount = amount * (Decimal("1") - rate)
        return discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return Decimal("0")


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


@router.post("/templates", response_model=CouponTemplateOut)
def create_coupon_template(
    data: CouponTemplateCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin"))
):
    if data.valid_end <= data.valid_start:
        raise HTTPException(status_code=400, detail="有效期结束时间必须晚于开始时间")
    if data.coupon_type == "fixed" and data.discount_value is None:
        raise HTTPException(status_code=400, detail="满减券必须设置优惠金额")
    if data.coupon_type == "discount":
        if data.discount_rate is None:
            raise HTTPException(status_code=400, detail="折扣券必须设置折扣比例")
        if data.discount_rate <= 0 or data.discount_rate >= 10:
            raise HTTPException(status_code=400, detail="折扣比例必须在0-10之间（不含）")
    tpl = CouponTemplate(
        name=data.name,
        coupon_type=data.coupon_type,
        discount_value=data.discount_value,
        discount_rate=data.discount_rate,
        min_amount=data.min_amount,
        scope_type=data.scope_type,
        scope_value=data.scope_value,
        total_quantity=data.total_quantity,
        per_user_limit=data.per_user_limit,
        valid_start=data.valid_start,
        valid_end=data.valid_end,
        description=data.description,
    )
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return tpl


@router.put("/templates/{template_id}", response_model=CouponTemplateOut)
def update_coupon_template(
    template_id: int,
    data: CouponTemplateUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin"))
):
    tpl = db.query(CouponTemplate).filter(CouponTemplate.id == template_id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="优惠券模板不存在")
    update_data = data.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        setattr(tpl, k, v)
    db.commit()
    db.refresh(tpl)
    return tpl


@router.get("/templates", response_model=List[CouponTemplateOut])
def list_coupon_templates(
    is_active: Optional[bool] = None,
    coupon_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(CouponTemplate)
    if is_active is not None:
        q = q.filter(CouponTemplate.is_active == is_active)
    if coupon_type:
        q = q.filter(CouponTemplate.coupon_type == coupon_type)
    if current_user.role != "admin":
        q = q.filter(CouponTemplate.is_active == True)
    return q.order_by(CouponTemplate.created_at.desc()).all()


@router.get("/templates/{template_id}", response_model=CouponTemplateOut)
def get_coupon_template(
    template_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user)
):
    tpl = db.query(CouponTemplate).filter(CouponTemplate.id == template_id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="优惠券模板不存在")
    return tpl


@router.post("/templates/{template_id}/receive", response_model=UserCouponOut)
def receive_coupon(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    tpl = db.query(CouponTemplate).filter(CouponTemplate.id == template_id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="优惠券模板不存在")
    if not is_coupon_valid(tpl):
        raise HTTPException(status_code=400, detail="该优惠券已失效或不在有效期内")
    if tpl.total_quantity > 0 and tpl.issued_quantity >= tpl.total_quantity:
        raise HTTPException(status_code=400, detail="该优惠券已领完")
    received_count = db.query(UserCoupon).filter(
        UserCoupon.user_id == current_user.id,
        UserCoupon.coupon_template_id == template_id
    ).count()
    if tpl.per_user_limit > 0 and received_count >= tpl.per_user_limit:
        raise HTTPException(status_code=400, detail="已达到领取上限")
    user_coupon = UserCoupon(
        user_id=current_user.id,
        coupon_template_id=template_id,
        status="unused",
        expired_at=tpl.valid_end,
        source="receive"
    )
    tpl.issued_quantity += 1
    db.add(user_coupon)
    db.commit()
    db.refresh(user_coupon)
    user_coupon.template = tpl
    return user_coupon


@router.post("/grant", response_model=dict)
def grant_coupon_to_users(
    data: GrantCouponRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin"))
):
    tpl = db.query(CouponTemplate).filter(CouponTemplate.id == data.coupon_template_id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="优惠券模板不存在")
    success_count = 0
    for uid in data.user_ids:
        user = db.query(User).filter(User.id == uid).first()
        if not user:
            continue
        received_count = db.query(UserCoupon).filter(
            UserCoupon.user_id == uid,
            UserCoupon.coupon_template_id == data.coupon_template_id
        ).count()
        if tpl.per_user_limit > 0 and received_count >= tpl.per_user_limit:
            continue
        if tpl.total_quantity > 0 and tpl.issued_quantity >= tpl.total_quantity:
            break
        user_coupon = UserCoupon(
            user_id=uid,
            coupon_template_id=data.coupon_template_id,
            status="unused",
            expired_at=tpl.valid_end,
            source="grant"
        )
        tpl.issued_quantity += 1
        db.add(user_coupon)
        success_count += 1
    db.commit()
    return {"success": success_count, "total": len(data.user_ids)}


@router.get("/my", response_model=List[UserCouponOut])
def my_coupons(
    status: Optional[str] = Query(None, pattern="^(unused|used|expired)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    now = datetime.now()
    db.query(UserCoupon).filter(
        UserCoupon.user_id == current_user.id,
        UserCoupon.status == "unused",
        UserCoupon.expired_at < now
    ).update({UserCoupon.status: "expired"}, synchronize_session=False)
    db.commit()
    q = db.query(UserCoupon).filter(UserCoupon.user_id == current_user.id)
    if status:
        q = q.filter(UserCoupon.status == status)
    user_coupons = q.order_by(UserCoupon.received_at.desc()).all()
    for uc in user_coupons:
        uc.template = db.query(CouponTemplate).filter(CouponTemplate.id == uc.coupon_template_id).first()
    return user_coupons


@router.get("/available", response_model=List[UserCouponOut])
def available_coupons_for_service(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="服务不存在")
    now = datetime.now()
    db.query(UserCoupon).filter(
        UserCoupon.user_id == current_user.id,
        UserCoupon.status == "unused",
        UserCoupon.expired_at < now
    ).update({UserCoupon.status: "expired"}, synchronize_session=False)
    db.commit()
    q = db.query(UserCoupon).join(CouponTemplate, UserCoupon.coupon_template_id == CouponTemplate.id).filter(
        UserCoupon.user_id == current_user.id,
        UserCoupon.status == "unused",
        UserCoupon.expired_at >= now,
        CouponTemplate.is_active == True,
        CouponTemplate.min_amount <= service.price
    )
    user_coupons = q.order_by(UserCoupon.received_at.desc()).all()
    result = []
    for uc in user_coupons:
        tpl = db.query(CouponTemplate).filter(CouponTemplate.id == uc.coupon_template_id).first()
        if is_coupon_applicable(tpl, service):
            uc.template = tpl
            result.append(uc)
    return result


@router.post("/calculate", response_model=CouponCalculateResponse)
def calculate_coupon_discount(
    data: CouponCalculateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = db.query(Service).filter(Service.id == data.service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="服务不存在")
    original_amount = service.price
    if not data.user_coupon_id:
        return CouponCalculateResponse(
            original_amount=original_amount,
            discount_amount=Decimal("0"),
            final_amount=original_amount
        )
    user_coupon = db.query(UserCoupon).filter(
        UserCoupon.id == data.user_coupon_id,
        UserCoupon.user_id == current_user.id
    ).first()
    if not user_coupon:
        raise HTTPException(status_code=404, detail="优惠券不存在")
    if user_coupon.status != "unused":
        raise HTTPException(status_code=400, detail="优惠券状态不可用")
    tpl = db.query(CouponTemplate).filter(CouponTemplate.id == user_coupon.coupon_template_id).first()
    if not tpl or not is_coupon_valid(tpl):
        raise HTTPException(status_code=400, detail="优惠券已失效")
    if original_amount < tpl.min_amount:
        raise HTTPException(status_code=400, detail="未达到优惠券最低消费金额")
    if not is_coupon_applicable(tpl, service):
        raise HTTPException(status_code=400, detail="该优惠券不适用于此服务")
    discount = calculate_discount(tpl, original_amount)
    if discount > original_amount:
        discount = original_amount
    final_amount = (original_amount - discount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if final_amount < 0:
        final_amount = Decimal("0")
    return CouponCalculateResponse(
        original_amount=original_amount,
        discount_amount=discount,
        final_amount=final_amount,
        coupon_name=tpl.name,
        coupon_id=tpl.id
    )


@router.get("/redeem-logs", response_model=List[CouponRedeemLogOut])
def list_redeem_logs(
    user_id: Optional[int] = None,
    coupon_template_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin"))
):
    q = db.query(CouponRedeemLog)
    if user_id:
        q = q.filter(CouponRedeemLog.user_id == user_id)
    if coupon_template_id:
        q = q.filter(CouponRedeemLog.coupon_template_id == coupon_template_id)
    return q.order_by(CouponRedeemLog.redeemed_at.desc()).all()
