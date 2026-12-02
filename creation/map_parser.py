from pydantic import BaseModel, Field, field_validator, ValidationError


class Fly_in(BaseModel):
    def __init__(self, name, bases, dict, /, **kwds):
        