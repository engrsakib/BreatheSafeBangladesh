import asyncio

from app.db import SessionLocal
from app.modules.rag.service import OllamaClient, index_documents

DOCUMENTS = [
    {"title": "Bangladesh AQI guide", "source": "internal://breathesafe/aqi-guide", "content": "AQI summarizes how clean or polluted the air is. Higher AQI means higher potential risk. BreatheSafe keeps measured provider readings separate from model predictions. This information is for awareness and planning, not medical diagnosis or a replacement for government warnings."},
    {"title": "PM2.5 explained", "source": "internal://breathesafe/pm25-guide", "content": "PM2.5 means fine particulate matter 2.5 micrometers or smaller. It can travel deep into the respiratory system. When PM2.5 is elevated, reduce prolonged or strenuous outdoor activity and pay extra attention to children, older adults and people with respiratory conditions."},
    {"title": "School and workplace air guidance", "source": "internal://breathesafe/school-workplace-guidance", "content": "Schools, clinics and workplaces should use current readings, forecast direction and data freshness together. When conditions deteriorate, move strenuous activities indoors, shorten outdoor exposure and communicate the measured timestamp. A forecast is an estimate, not a guarantee."},
    {"title": "BreatheSafe model and data note", "source": "internal://breathesafe/model-data-note", "content": "BreatheSafe combines provider observations, weather context and validated forecasting models. LightGBM is the production model; Random Forest, GRU, LSTM and TCN are research models after validation. RAG does not create live AQI or forecasts; live values come from the air-quality API."},
]

async def main():
    client = OllamaClient()
    if not await client.health():
        raise RuntimeError("Ollama is not available")
    async with SessionLocal() as session:
        count = await index_documents(session, DOCUMENTS, client)
    print(f"indexed_chunks={count} documents={len(DOCUMENTS)}")

if __name__ == "__main__":
    asyncio.run(main())
