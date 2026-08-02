import base64
from io import BytesIO

from fastapi import UploadFile
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from PIL import Image, ImageOps, UnidentifiedImageError
from app.config import (
    LLMType,
    create_llm,
    PROMPT,
    PROMPT2
)
from app.schemas.receipt import ReceiptResponse

MAX_IMAGE_SIDE = 2_000
JPEG_QUALITY = 85


def prepare_image(image_bytes: bytes, content_type: str | None) -> tuple[bytes, str]:
    """Reduce phone photos before embedding them in the request to the vision model.

    A receipt remains readable at this size, while a few full-resolution phone
    photos otherwise produce an unnecessarily large and slow request.
    """
    try:
        with Image.open(BytesIO(image_bytes)) as source:
            image = ImageOps.exif_transpose(source)
            image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE), Image.Resampling.LANCZOS)

            # JPEG is smaller than PNG for camera photos. Flatten transparency
            # onto white so PNG receipts/screenshots are handled correctly too.
            if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
                background = Image.new("RGB", image.size, "white")
                alpha = image.getchannel("A") if image.mode != "P" else image.convert("RGBA").getchannel("A")
                background.paste(image.convert("RGB"), mask=alpha)
                image = background
            elif image.mode != "RGB":
                image = image.convert("RGB")

            optimized = BytesIO()
            image.save(optimized, format="JPEG", quality=JPEG_QUALITY, optimize=True)
            return optimized.getvalue(), "image/jpeg"
    except (UnidentifiedImageError, OSError, ValueError):
        # Leave formats unsupported by Pillow untouched; the vision API may
        # still support them and this keeps existing uploads compatible.
        return image_bytes, content_type or "application/octet-stream"


async def analyze_receipt(files: list[UploadFile], llm_type: LLMType = LLMType.light) -> ReceiptResponse:
    print(f"Analyzing {len(files)} files")

    llm = create_llm(llm_type)
    structured_llm = llm.with_structured_output(ReceiptResponse)
    print(f"Using LLM: {llm.model_name} with reasoning effort: {llm.reasoning_effort}")

    content = [
        {
            "type": "text",
            "text": PROMPT2,
        }
    ]

    for file in files:
        image_bytes = await file.read()
        image_bytes, content_type = prepare_image(image_bytes, file.content_type)
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")

        content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{content_type};base64,{image_base64}"},
            }
        )

    message = HumanMessage(content=content)

    response = await structured_llm.ainvoke([message])
    return response
