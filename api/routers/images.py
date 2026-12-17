"""Image Studio provider capability reporting."""

from fastapi import APIRouter

from api.schemas import ImageGenerationStatus

router = APIRouter(prefix="/api/images", tags=["image studio"])


@router.get("/status", response_model=ImageGenerationStatus)
def image_generation_status() -> ImageGenerationStatus:
    return ImageGenerationStatus(
        configured=False,
        provider=None,
        message=(
            "No supported image-generation provider is configured on this backend. "
            "Add a provider integration and keep its credentials in the backend "
            "environment before generating images."
        ),
    )
