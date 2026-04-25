from pydantic import BaseModel, Field

class HealthCheckResponse(BaseModel):
    status: str = Field(default=None, description="The status of the service")
    at: str = Field(default=None, description="The current timestamp")