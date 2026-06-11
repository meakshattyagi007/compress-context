from pydantic import BaseModel, Field, field_validator

class CompressRequest(BaseModel):
    text: str = Field(
        ..., 
        description="The massive text prompt to be compressed.",
        examples=["This is a sample prompt. It contains some text that can be compressed. Basically, we want to save token costs."]
    )
    target_compression_ratio: float = Field(
        ..., 
        ge=0.0, 
        le=1.0, 
        description="Target ratio of compression (e.g., 0.5 for a 50% reduction in tokens). Must be between 0.0 and 1.0.",
        examples=[0.5]
    )

    @field_validator("text")
    @classmethod
    def text_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Input text must not be empty or whitespace-only.")
        return v

class CompressResponse(BaseModel):
    original_token_count: int = Field(..., description="The number of tokens in the original text.")
    compressed_token_count: int = Field(..., description="The number of tokens in the compressed text.")
    tokens_saved: int = Field(..., description="The number of tokens saved by compression.")
    cost_saved_estimation: float = Field(..., description="Estimated cost saved in USD based on gpt-4o input pricing.")
    compressed_text: str = Field(..., description="The final compressed text.")
