from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.saved import SavedSearch, PriceAlert
from app.models.user import User
from app.routers.auth import get_current_user

router = APIRouter(prefix="/user", tags=["user"])


class SaveSearchRequest(BaseModel):
    origin: str
    destination: str
    depart_date: Optional[str] = None
    return_date: Optional[str] = None
    adults: int = 1
    currency: str = "USD"


class PriceAlertRequest(BaseModel):
    origin: str
    destination: str
    target_price: float
    currency: str = "USD"


def _require_user(current_user: Optional[User]) -> User:
    if not current_user:
        raise HTTPException(401, "Login required")
    return current_user


@router.post("/saves", status_code=201)
def save_search(
    body: SaveSearchRequest,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = _require_user(current_user)
    s = SavedSearch(
        user_id=user.id,
        origin=body.origin.upper(),
        destination=body.destination.upper(),
        depart_date=body.depart_date,
        return_date=body.return_date,
        adults=body.adults,
        currency=body.currency,
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"id": s.id}


@router.get("/saves")
def get_saves(
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = _require_user(current_user)
    saves = (
        db.query(SavedSearch)
        .filter(SavedSearch.user_id == user.id)
        .order_by(SavedSearch.created_at.desc())
        .all()
    )
    return [
        {
            "id": s.id,
            "origin": s.origin,
            "destination": s.destination,
            "depart_date": s.depart_date,
            "return_date": s.return_date,
            "adults": s.adults,
            "currency": s.currency,
            "created_at": str(s.created_at),
        }
        for s in saves
    ]


@router.delete("/saves/{save_id}")
def delete_save(
    save_id: int,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = _require_user(current_user)
    s = db.query(SavedSearch).filter(SavedSearch.id == save_id, SavedSearch.user_id == user.id).first()
    if not s:
        raise HTTPException(404, "Saved search not found")
    db.delete(s)
    db.commit()
    return {"ok": True}


@router.post("/alerts", status_code=201)
def create_alert(
    body: PriceAlertRequest,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = _require_user(current_user)
    a = PriceAlert(
        user_id=user.id,
        origin=body.origin.upper(),
        destination=body.destination.upper(),
        target_price=body.target_price,
        currency=body.currency,
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"id": a.id}


@router.get("/alerts")
def get_alerts(
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = _require_user(current_user)
    alerts = (
        db.query(PriceAlert)
        .filter(PriceAlert.user_id == user.id, PriceAlert.active == True)
        .all()
    )
    return [
        {
            "id": a.id,
            "origin": a.origin,
            "destination": a.destination,
            "target_price": a.target_price,
            "currency": a.currency,
            "created_at": str(a.created_at),
        }
        for a in alerts
    ]


@router.delete("/alerts/{alert_id}")
def delete_alert(
    alert_id: int,
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = _require_user(current_user)
    a = db.query(PriceAlert).filter(PriceAlert.id == alert_id, PriceAlert.user_id == user.id).first()
    if not a:
        raise HTTPException(404, "Alert not found")
    db.delete(a)
    db.commit()
    return {"ok": True}
