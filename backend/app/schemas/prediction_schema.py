
from pydantic import BaseModel, Field, ConfigDict


class PredictionRequest(BaseModel):
    """
    Temporary structured request for prediction API preparation.

    This schema does not define the final hyperspectral tensor.
    Final input specifications will be confirmed by the ML team.
    """

    model_config = ConfigDict(extra="forbid")

    model_name: str = Field(
        ...,
        description="Requested model: 3d_cnn or vision_transformer",
        examples=["3d_cnn"],
    )

    sample_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Unique identifier for the input sample",
        examples=["sample_001"],
    )

    dataset_reference: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Reference to an existing hyperspectral dataset sample",
        examples=["sample_001"],
    )
