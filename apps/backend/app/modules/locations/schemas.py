from pydantic import BaseModel, Field
class LocationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    city: str = Field(min_length=2, max_length=80)
    latitude: float
    longitude: float
class LocationResponse(LocationCreate):
    id: int
    model_config = {"from_attributes": True}
