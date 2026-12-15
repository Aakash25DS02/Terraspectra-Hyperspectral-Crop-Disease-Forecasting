
from pydantic import BaseModel, Field, ConfigDict


class PredictionRequest(BaseModel):
    """
    Request schema for TerraSpectra prediction API preparation.

    This is a temporary metadata-based request.
    Final hyperspectral input details will be confirmed
    by the ML team.
    """

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "model_name": "3d_cnn",
                    "sample_id": "sample_001",
                    "dataset_reference": "sample_001",
                }
            ]
        },
    )

    model_name: str = Field(
        ...,
        title="Model Name",
        description=(
            "ML model requested for future prediction. "
            "Supported names: 3d_cnn and vision_transformer."
        ),
        examples=["3d_cnn", "vision_transformer"],
    )

    sample_id: str = Field(
        ...,
        title="Sample ID",
        min_length=1,
        max_length=100,
        description=(
            "Unique identifier assigned to the crop sample."
        ),
        examples=["sample_001"],
    )

    dataset_reference: str = Field(
        ...,
        title="Dataset Reference",
        min_length=1,
        max_length=255,
        description=(
            "Reference identifying the hyperspectral dataset sample."
        ),
        examples=["sample_001"],
    )
