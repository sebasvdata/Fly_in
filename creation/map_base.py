from typing import Literal
from pydantic import BaseModel, Field, ValidationError, field_validator


class Zone(BaseModel):
    name: str
    x: int
    y: int
    hub_type: Literal["start_hub", "end_hub", "hub"]

    zone: Literal[
        "normal", "blocked", "restricted", "priority"
        ] = "normal"
    color: str | None = None
    max_drones: int = Field(default=1, ge=1)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if "-" in value:
            raise ValueError("Zone names cannot contain dashes")
        return value

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str) -> str:
        if value is not None and len(value.split()) != 1:
            raise ValueError(
                "Colors must be valid single-word strings "
                "(e.g., red, blue, gray)."
            )
        return value
    


class FlightPath(BaseModel):
    home: Zone
    destiny: Zone
    max_capacity: int = Field(default=1, ge=1)


class MapConfig(BaseModel):
    """Store the drone count, zones, and connections of a map."""

    nb_drones: int = Field(ge=1)
    zones: list[Zone]
    connections: list[FlightPath]