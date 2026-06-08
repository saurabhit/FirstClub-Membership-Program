from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from enum import Enum
from datetime import datetime, timedelta
from typing import Dict, List, Optional


app = FastAPI(title="FirstClub Membership Program")


class PlanType(str, Enum):
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class TierType(str, Enum):
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"


class BenefitType(str, Enum):
    FREE_DELIVERY = "free_delivery"
    DISCOUNT = "discount"
    EXCLUSIVE_DEALS = "exclusive_deals"
    PRIORITY_SUPPORT = "priority_support"


class Plan(BaseModel):
    id: str
    name: PlanType
    duration_days: int
    price: float


class Benefit(BaseModel):
    type: BenefitType
    value: Optional[float] = None
    description: str


class Tier(BaseModel):
    id: str
    name: TierType
    benefits: List[Benefit]


class User(BaseModel):
    id: str
    name: str
    order_count_month: int = 0
    order_value_month: float = 0
    cohort: Optional[str] = None


class Subscription(BaseModel):
    user_id: str
    plan_id: str
    tier_id: str
    start_date: datetime
    expiry_date: datetime
    active: bool = True


class SubscribeRequest(BaseModel):
    user_id: str
    plan_id: str
    tier_id: str


class ChangeTierRequest(BaseModel):
    user_id: str
    new_tier_id: str


plans: Dict[str, Plan] = {
    "monthly": Plan(id="monthly", name=PlanType.MONTHLY, duration_days=30, price=199),
    "quarterly": Plan(id="quarterly", name=PlanType.QUARTERLY, duration_days=90, price=499),
    "yearly": Plan(id="yearly", name=PlanType.YEARLY, duration_days=365, price=1499),
}

tiers: Dict[str, Tier] = {
    "silver": Tier(
        id="silver",
        name=TierType.SILVER,
        benefits=[
            Benefit(type=BenefitType.FREE_DELIVERY, description="Free delivery on eligible orders"),
            Benefit(type=BenefitType.DISCOUNT, value=5, description="5% discount on selected items"),
        ],
    ),
    "gold": Tier(
        id="gold",
        name=TierType.GOLD,
        benefits=[
            Benefit(type=BenefitType.FREE_DELIVERY, description="Free delivery"),
            Benefit(type=BenefitType.DISCOUNT, value=10, description="10% discount"),
            Benefit(type=BenefitType.EXCLUSIVE_DEALS, description="Exclusive deals access"),
        ],
    ),
    "platinum": Tier(
        id="platinum",
        name=TierType.PLATINUM,
        benefits=[
            Benefit(type=BenefitType.FREE_DELIVERY, description="Free delivery"),
            Benefit(type=BenefitType.DISCOUNT, value=15, description="15% discount"),
            Benefit(type=BenefitType.EXCLUSIVE_DEALS, description="Early sale access"),
            Benefit(type=BenefitType.PRIORITY_SUPPORT, description="Priority support"),
        ],
    ),
}

users: Dict[str, User] = {
    "u1": User(id="u1", name="Saurabh", order_count_month=12, order_value_month=25000, cohort="premium"),
    "u2": User(id="u2", name="Rahul", order_count_month=3, order_value_month=4000, cohort="normal"),
}

subscriptions: Dict[str, Subscription] = {}


class TierEvaluator:
    def evaluate(self, user: User) -> str:
        if user.cohort == "premium":
            return "platinum"

        if user.order_count_month >= 10 or user.order_value_month >= 20000:
            return "platinum"

        if user.order_count_month >= 5 or user.order_value_month >= 10000:
            return "gold"

        return "silver"


tier_evaluator = TierEvaluator()


@app.get("/plans")
def get_plans():
    return {
        "plans": list(plans.values()),
        "tiers": list(tiers.values()),
    }


@app.post("/subscribe")
def subscribe(req: SubscribeRequest):
    if req.user_id not in users:
        raise HTTPException(status_code=404, detail="User not found")

    if req.plan_id not in plans:
        raise HTTPException(status_code=404, detail="Plan not found")

    if req.tier_id not in tiers:
        raise HTTPException(status_code=404, detail="Tier not found")

    plan = plans[req.plan_id]
    now = datetime.utcnow()

    subscription = Subscription(
        user_id=req.user_id,
        plan_id=req.plan_id,
        tier_id=req.tier_id,
        start_date=now,
        expiry_date=now + timedelta(days=plan.duration_days),
        active=True,
    )

    subscriptions[req.user_id] = subscription
    return subscription


@app.get("/users/{user_id}/membership")
def get_membership(user_id: str):
    sub = subscriptions.get(user_id)

    if not sub or not sub.active:
        return {"message": "No active membership"}

    if sub.expiry_date < datetime.utcnow():
        sub.active = False
        return {"message": "Membership expired"}

    return {
        "subscription": sub,
        "plan": plans[sub.plan_id],
        "tier": tiers[sub.tier_id],
    }


@app.post("/upgrade")
def upgrade(req: ChangeTierRequest):
    return change_tier(req.user_id, req.new_tier_id)


@app.post("/downgrade")
def downgrade(req: ChangeTierRequest):
    return change_tier(req.user_id, req.new_tier_id)


def change_tier(user_id: str, new_tier_id: str):
    if new_tier_id not in tiers:
        raise HTTPException(status_code=404, detail="Tier not found")

    sub = subscriptions.get(user_id)

    if not sub or not sub.active:
        raise HTTPException(status_code=400, detail="No active subscription")

    sub.tier_id = new_tier_id
    subscriptions[user_id] = sub

    return {
        "message": "Tier changed successfully",
        "subscription": sub,
        "new_tier": tiers[new_tier_id],
    }


@app.post("/cancel/{user_id}")
def cancel(user_id: str):
    sub = subscriptions.get(user_id)

    if not sub or not sub.active:
        raise HTTPException(status_code=400, detail="No active subscription")

    sub.active = False
    subscriptions[user_id] = sub

    return {"message": "Subscription cancelled successfully"}


@app.post("/evaluate-tier/{user_id}")
def evaluate_tier(user_id: str):
    user = users.get(user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    eligible_tier_id = tier_evaluator.evaluate(user)

    return {
        "user": user,
        "eligible_tier": tiers[eligible_tier_id],
    }
