import httpx
import logging
from fastapi import HTTPException, status

from app.core.config import settings

logger = logging.getLogger(__name__)


async def verify_user_exists(user_id: int, token: str = "") -> dict:
    async with httpx.AsyncClient() as client:
        try:
            url = f"{settings.AUTH_SERVICE_URL}/api/v1/users/{user_id}"
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            response = await client.get(url, headers=headers, timeout=5.0)
            if response.status_code == 404:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"User ID '{user_id}' not found in Auth Service.",
                )
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            logger.error(f"Error calling Auth Service: {e}")
            logger.warning("Auth Service unreachable. Bypassing user verification for now.")
            return {"id": str(user_id), "mocked": True}
