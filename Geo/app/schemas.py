from pydantic import BaseModel

class MunicipeGeo(BaseModel):
    municipeid: int
    latitude: float
    longitude: float
    altitude: float