"""Response contracts for JSONPlaceholder resources.

Two complementary approaches are shown:
  * Pydantic models (strict types, no unknown fields) for every resource.
  * A JSON Schema for /posts, useful when the contract is shared with
    non-Python tools (Postman uses the same schema shape).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr


class StrictModel(BaseModel):
    # forbid: an unexpected field is a contract change and should fail the test
    model_config = ConfigDict(extra="forbid", strict=True)


class Post(StrictModel):
    userId: StrictInt = Field(gt=0)
    id: StrictInt = Field(gt=0)
    title: StrictStr = Field(min_length=1)
    body: StrictStr = Field(min_length=1)


class Comment(StrictModel):
    postId: StrictInt = Field(gt=0)
    id: StrictInt = Field(gt=0)
    name: StrictStr
    email: StrictStr = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    body: StrictStr


class Album(StrictModel):
    userId: StrictInt = Field(gt=0)
    id: StrictInt = Field(gt=0)
    title: StrictStr


class Todo(StrictModel):
    userId: StrictInt = Field(gt=0)
    id: StrictInt = Field(gt=0)
    title: StrictStr
    completed: bool


class Geo(StrictModel):
    lat: StrictStr
    lng: StrictStr


class Address(StrictModel):
    street: StrictStr
    suite: StrictStr
    city: StrictStr
    zipcode: StrictStr
    geo: Geo


class Company(StrictModel):
    name: StrictStr
    catchPhrase: StrictStr
    bs: StrictStr


class User(StrictModel):
    id: StrictInt = Field(gt=0)
    name: StrictStr
    username: StrictStr
    email: StrictStr = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    address: Address
    phone: StrictStr
    website: StrictStr
    company: Company


POST_JSON_SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "required": ["userId", "id", "title", "body"],
        "additionalProperties": False,
        "properties": {
            "userId": {"type": "integer", "minimum": 1},
            "id": {"type": "integer", "minimum": 1},
            "title": {"type": "string", "minLength": 1},
            "body": {"type": "string", "minLength": 1},
        },
    },
}
