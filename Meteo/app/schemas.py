from pydantic import BaseModel

class Temperatures(BaseModel):
    max: str
    min: str

class MunicipeMeteo(BaseModel):
    municipeid: int
    actual_temperature: str
    temperatures: Temperatures
    humedity: str
    wind: str
    precipitation: str
    skystate: str