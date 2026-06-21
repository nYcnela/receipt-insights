from app.config import LLMType

from app.services.receipt_analyzer import analyze_receipt as analyze_receipt_service
from fastapi import FastAPI, UploadFile, File

app = FastAPI()


@app.get("/")
def health_check():
    return {"status": "ok"}


@app.post("/receipt/analyze")
async def analyze_receipt(files: list[UploadFile] = File(...), llm_type: LLMType = LLMType.light):
    result = await analyze_receipt_service(files, llm_type)
    return result


if __name__ == "__main__":
    print("test")
