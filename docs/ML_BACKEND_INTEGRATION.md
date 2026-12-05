

\# TerraSpectra – ML Backend Integration Guide



\## 1. Purpose



This document explains how the trained Machine Learning models will connect to the TerraSpectra FastAPI backend.



The backend will receive input data, pass it to the ML prediction pipeline, and return prediction results to the frontend dashboard.



\## 2. Project Architecture



The integration workflow is:



Hyperspectral Dataset

&#x20;       ↓

Data Preprocessing

&#x20;       ↓

3D-CNN / Vision Transformer

&#x20;       ↓

ML Prediction Pipeline

&#x20;       ↓

FastAPI Backend

&#x20;       ↓

React Frontend Dashboard



\## 3. ML Models



The project plans to integrate two PyTorch models:



| Model | Expected checkpoint |

|---|---|

| 3D-CNN | cnn3d\_best.pth |

| Vision Transformer | vit\_best.pth |



The actual model architecture files and trained checkpoints are pending delivery from the ML team.



\## 4. Required Files from ML Team



Karan will provide:



1\. Model architecture Python files.

2\. Trained model checkpoint files.

3\. Preprocessing and normalization code.

4\. Class labels and class mapping.

5\. Expected input tensor dimensions.

6\. Model loading and prediction function.

7\. Required Python package versions.



\## 5. Input Data



Current synthetic dataset information:



\- Total samples: 500

\- Image height: 64 pixels

\- Image width: 64 pixels

\- Spectral bands: 100

\- Data format: HDF5

\- Image shape: (500, 64, 64, 100)



The final model input shape and preprocessing requirements must be confirmed by the ML team.



\## 6. Backend Responsibilities



The backend developer is responsible for:



\- Loading and validating input data.

\- Connecting trained models to backend services.

\- Creating prediction API endpoints.

\- Handling invalid input and model errors.

\- Returning prediction results in JSON format.

\- Testing model and API integration.



\## 7. Planned Prediction API



Proposed endpoint:



POST /api/v1/predict



The endpoint will eventually accept hyperspectral input and return:



\- Predicted crop health class.

\- Prediction confidence, if supported by the model.

\- Model name.

\- Prediction status.



The request format and response structure will be finalized after receiving the actual ML inference interface.



\## 8. Current Integration Status



| Component | Status |

|---|---|

| FastAPI backend | Ready |

| Synthetic dataset | Available |

| Dataset validation | Completed |

| Model status API | Available |

| 3D-CNN checkpoint | Pending |

| Vision Transformer checkpoint | Pending |

| ML inference pipeline | Pending |

| Prediction API | Not implemented |



\## 9. Important Notes



\- The current dataset is synthetic.

\- No real-world disease prediction is claimed.

\- Model input dimensions must not be assumed.

\- Training-time preprocessing must match inference-time preprocessing.

\- Predictions must only be returned after actual trained models are integrated and tested.



\## 10. Next Steps



1\. Receive model files and inference specifications from Karan.

2\. Verify model dependencies and input dimensions.

3\. Implement the ML prediction service.

4\. Create and test the prediction API.

5\. Coordinate API integration with the frontend developer.



