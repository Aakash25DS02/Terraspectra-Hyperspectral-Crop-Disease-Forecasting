# TerraSpectra
### Hyperspectral Crop Disease Analysis Using Deep Learning

## 1. Project Overview

TerraSpectra is an AI-powered precision agriculture prototype designed to analyze hyperspectral crop imagery and identify possible crop diseases.

Unlike normal RGB images, hyperspectral imagery contains information across multiple spectral bands. These bands can help reveal crop characteristics that may not be visible to the human eye.

TerraSpectra combines deep learning, spectral data processing, a FastAPI backend, and an interactive React dashboard to support crop-health monitoring.

## 2. Problem Statement

Traditional crop monitoring often depends on visible symptoms, which may appear after crop stress has already developed.

Farmers need better tools to examine crop conditions and identify possible disease-related patterns.

TerraSpectra explores how hyperspectral data and deep learning can support this process.

## 3. Project Objectives

- Process hyperspectral crop imagery.
- Prepare and normalize spectral data.
- Explore dimensionality reduction using PCA.
- Develop a hybrid CNN and Vision Transformer model.
- Classify wheat imagery into Healthy, Rust, and Other categories.
- Provide predictions through a FastAPI backend.
- Display prediction results in an interactive dashboard.
- Support future development of geospatial crop-health monitoring and early-warning systems.

## 4. Technology Stack

**Machine Learning**
- Python
- PyTorch
- NumPy
- Pandas
- Scikit-learn

**Backend**
- FastAPI
- Uvicorn

**Frontend**
- React
- Vite
- Recharts
- Lucide React

**Development Tools**
- Git and GitHub
- Visual Studio Code
- Swagger API Documentation

## 5. System Architecture

1. Hyperspectral TIFF image is selected by the user.
2. The React dashboard uploads the image to the FastAPI backend.
3. The backend preprocesses the input for the trained model.
4. The hybrid CNN-Vision Transformer model generates class probabilities.
5. The backend returns the prediction and model information.
6. The dashboard displays the predicted class, confidence, and class probabilities.

## 6. Current Model Results

The current hybrid wheat classification model supports three classes:

- Healthy
- Rust
- Other

**Reported validation accuracy:** 66.09%

**Validation samples:** 115

These results represent an experimental classification model and should not be interpreted as proof of reliable field-level disease forecasting.

## 7. How to Run the Project

### Requirements
- Python
- Node.js and npm

### Start the Backend

From the project root:

```bash
python -m uvicorn app.main:app --app-dir backend --reload
```

Backend: `http://127.0.0.1:8000`

API documentation: `http://127.0.0.1:8000/docs`

### Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL displayed by Vite, usually:

`http://localhost:5173`

### Test Disease Prediction

1. Open the dashboard.
2. Navigate to Disease Detection.
3. Select a supported hyperspectral `.tif` or `.tiff` wheat image.
4. Click Run Disease Prediction.
5. View the predicted class and probability scores.

## 8. Project Modules

- Hyperspectral data preprocessing
- Hybrid CNN and Vision Transformer model
- Model training and evaluation
- FastAPI prediction service
- Interactive React dashboard
- Disease detection interface
- Spectral and crop-monitoring dashboard sections

## 9. Team Contributions

- **Aakash:** Team leadership, backend development, FastAPI services and system integration.
- **Karan:** Machine learning, dataset research and preparation, model development, training and evaluation.
- **Shweethasri:** Frontend and project support.

## 10. Current Limitations and Future Scope

The current prototype demonstrates hyperspectral TIFF upload and wheat disease classification.

Further work is required to improve model accuracy, validate predictions using larger and independent datasets, integrate reliable geospatial data, and evaluate disease progression over time.

The proposed three-week early-warning capability is a future objective and has not yet been scientifically validated.

## 11. Project Status

**Working Prototype**

The frontend dashboard, backend API, and disease prediction workflow are integrated. The project is available in this GitHub repository:

https://github.com/Aakash25DS02/Terraspectra-Hyperspectral-Crop-Disease-Forecasting