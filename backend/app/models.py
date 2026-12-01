from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .config import CATALOG


class Experiment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["demo", "real"] = "demo"
    case: str = Field(default="piloto", max_length=100, pattern=r"^[\w.-]+$")
    source: str | None = Field(default=None, min_length=1, max_length=60000)
    specification: str = Field(default="", max_length=4000)
    strategy: Literal["A", "B", "C", "AB", "ABC"] = "AB"
    iterations: int = Field(default=3, ge=1, le=5)
    repetitions: int = Field(default=1, ge=1, le=10)
    patience: int = Field(default=2, ge=1, le=4)
    mutants: int = Field(default=8, ge=0, le=24)

    @model_validator(mode="after")
    def supported_case(self):
        if self.source is None and self.case not in CATALOG:
            raise ValueError("Seleccione un caso del catálogo")
        if self.mode == "demo" and (self.case != "piloto" or self.source is not None):
            raise ValueError("La demostración utiliza el piloto de enteros")
        return self
