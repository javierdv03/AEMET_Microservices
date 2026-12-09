from pydantic import BaseModel

class MunicipeDemo(BaseModel):
    municipeid: int
    mayor: str
    party: str
    numhabitants: int