from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from app.database import SessionLocal
from app.models.blocked_ip import BlockedIP
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/blocked-ips", tags=["Blocked IPs"])

class BlockIPRequest(BaseModel):
    ip_address: str = Field(..., description="IP address to block")
    reason: str = Field(default="Manual block", description="Reason for blocking")

class UnblockIPRequest(BaseModel):
    ip_address: str = Field(..., description="IP address to unblock")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("")
async def get_blocked_ips() -> Dict[str, Any]:
    """
    Get list of all blocked IPs.
    """
    db = SessionLocal()
    try:
        query = db.query(BlockedIP).filter(BlockedIP.is_active == True).order_by(BlockedIP.blocked_at.desc())
        blocked_ips = query.all()
        
        return {
            "count": len(blocked_ips),
            "blocked_ips": [ip.to_dict() for ip in blocked_ips]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving blocked IPs: {str(e)}")
    finally:
        db.close()

@router.post("/block")
async def block_ip(request: BlockIPRequest) -> Dict[str, Any]:
    """
    Manually block an IP address.
    """
    db = SessionLocal()
    try:
        # Check if already blocked
        existing = db.query(BlockedIP).filter(BlockedIP.ip_address == request.ip_address).first()
        if existing:
            if existing.is_active:
                raise HTTPException(status_code=400, detail="IP is already blocked")
            else:
                # Reactivate block
                existing.is_active = True
                existing.reason = request.reason
                existing.blocked_at = datetime.utcnow()
                existing.blocked_by = "admin" # Manual block
        else:
            # Create new block
            new_block = BlockedIP(
                ip_address=request.ip_address,
                reason=request.reason,
                blocked_by="admin"
            )
            db.add(new_block)
            
        db.commit()
        return {"status": "success", "message": f"IP {request.ip_address} has been blocked."}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error blocking IP: {str(e)}")
    finally:
        db.close()

@router.post("/unblock")
async def unblock_ip(request: UnblockIPRequest) -> Dict[str, Any]:
    """
    Unblock an IP address.
    """
    db = SessionLocal()
    try:
        blocked_ip = db.query(BlockedIP).filter(
            BlockedIP.ip_address == request.ip_address
        ).first()
        
        if not blocked_ip:
            raise HTTPException(status_code=404, detail="IP not found in block list")
            
        # Instead of deleting, we can mark as inactive or delete. 
        # For audit logs, maybe keep inactive? 
        # But for simpler implementation, delete. Or mark inactive.
        # Let's delete to match "unblocked" state effectively, or update is_active.
        # The list endpoint only returns is_active=True.
        # Let's delete to keep the table clean for now, or update validation logic later.
        # Actually, let's delete the record or mark inactive.
        db.delete(blocked_ip)
        # OR: blocked_ip.is_active = False
        
        db.commit()
        return {"status": "success", "message": f"IP {request.ip_address} has been unblocked."}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error unblocking IP: {str(e)}")
    finally:
        db.close()
