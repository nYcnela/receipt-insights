import base64
from fastapi import UploadFile
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from app.config import (
    LLMType,
    create_llm,
    PROMPT,
    PROMPT2
)
from app.schemas.receipt import ReceiptResponse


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
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")

        content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{file.content_type};base64,{image_base64}"},
            }
        )

    message = HumanMessage(content=content)

    response = await structured_llm.ainvoke([message])
    return response
