"""Image processing utilities for profile pictures."""

import base64
from io import BytesIO
from pathlib import Path

import aiohttp
from PIL import Image, ImageOps

from linkedin_cv.utils.cache import get_image_cache


class ImageProcessor:
    """Processes and optimizes profile pictures for PDF embedding."""

    def __init__(self, max_size: int = 400, quality: int = 85, use_cache: bool = True):
        """Initialize the image processor.

        Args:
            max_size: Maximum dimension (width/height) in pixels
            quality: JPEG quality (1-100)
            use_cache: Enable image caching (default: True)
        """
        self.max_size = max_size
        self.quality = quality
        self.use_cache = use_cache
        self.cache = get_image_cache() if use_cache else None

    async def process(self, image_url: str) -> str:
        """Load (local path or URL), resize and convert an image to a base64 data URI.

        Args:
            image_url: URL or local file path of the picture

        Returns:
            Data URI string for HTML embedding

        Raises:
            Exception: If image processing fails
        """
        # Only remote images are cached; a local file may change under the same path.
        cacheable = bool(
            self.use_cache and self.cache and image_url.startswith(("http://", "https://"))
        )
        if cacheable:
            cache_key = f"{image_url}::{self.max_size}::{self.quality}"
            cached_data = self.cache.get(cache_key, extension="img")
            if cached_data:
                # Cache hit - return cached data URI
                img_data = base64.b64encode(cached_data).decode()
                return f"data:image/jpeg;base64,{img_data}"

        try:
            local = Path(image_url).expanduser()
            if not image_url.startswith(("http://", "https://")) and local.is_file():
                content = local.read_bytes()
            else:
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        image_url, timeout=aiohttp.ClientTimeout(total=10)
                    ) as response:
                        response.raise_for_status()
                        content = await response.read()

            # Phone photos store rotation in EXIF; apply it before anything else.
            image = ImageOps.exif_transpose(Image.open(BytesIO(content)))

            # Flatten transparency onto white; JPEG has no alpha channel.
            if image.mode in ("RGBA", "LA", "P"):
                image = image.convert("RGBA")
                background = Image.new("RGB", image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[-1])
                image = background
            elif image.mode not in ("RGB", "L"):
                image = image.convert("RGB")

            # Every theme shows the photo square or round: centre-crop, then cap the size.
            side = min(min(image.size), self.max_size)
            image = ImageOps.fit(image, (side, side), Image.Resampling.LANCZOS)

            # Convert to JPEG bytes
            buffered = BytesIO()
            image.save(buffered, format="JPEG", quality=self.quality, optimize=True)
            jpeg_bytes = buffered.getvalue()

            if cacheable:
                cache_key = f"{image_url}::{self.max_size}::{self.quality}"
                self.cache.set(cache_key, jpeg_bytes, extension="img")

            # Convert to base64 and return data URI
            img_data = base64.b64encode(jpeg_bytes).decode()
            return f"data:image/jpeg;base64,{img_data}"

        except Exception as e:
            raise ValueError(f"Failed to process image: {e}") from e

    async def validate_url(self, url: str) -> bool:
        """Validate if URL is accessible.

        Args:
            url: Image URL to validate

        Returns:
            True if URL is accessible, False otherwise
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.head(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                    return response.status == 200
        except Exception:
            return False
