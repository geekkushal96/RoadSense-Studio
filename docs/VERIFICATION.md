# Verification record

## Completed checks
- Python 3.12, Django 5.2.20, OpenCV 5.1, ONNX Runtime CPU.
- Five automated Django test cases: login enforcement; demo seeding; upload → queue → AI inference → review → scoring → sharing/access checks → deletion; missing GPS/rating validation; model execution.
- Tested model tensor input [1,3,640,640] and output [1,7,8400]. Inference runs with trained weights, not simulated output.
- Real image smoke test: a road-damage image from the public DarshanM0di/potholedetect model repository. The bundled detector returned a pothole candidate (0.368) and a crack candidate (0.3642) using the 0.35 candidate threshold. The boxes were inspected visually. This is a single-image functionality check, not an accuracy benchmark or an independently annotated holdout.
  Source: https://huggingface.co/DarshanM0di/potholedetect/blob/d1f6413bedbb46b65ce8519c5b2274b9dde377b7/99b267afc3d05210c797fd45ae3f9302.jpg (image itself not redistributed).
- Optional Tesseract LSTM OCR: recovered "GOA 50 KM" from a synthetic green sign.
- JavaScript syntax and offline Three.js geometry/selection smoke test using a mock renderer.

## Not verified
Windows launch, GPU/browser rendering and mobile visual appearance, Docker deployment, PostgreSQL concurrent worker stress testing, or large-scale security/load testing. Local browser binary was unavailable. No independent performance or safety certification. The included synthetic clip and demo route data are not actual Khopoli-to-Goa conditions.

# Studio interface upgrade

- Six automated Django test cases passed, now including registration, login, sign-out and authenticated video-upload-page access. The earlier actual upload → worker inference → review → rating → permissions → deletion test still passes.
- Offline headless Chromium rendered the real login, registration, dashboard and upload templates and bundled assets with all non-fixture network requests blocked.
- Verified Three.js WebGL canvas creation and road geometry, checkpoint next/previous and route switching, password reveal, selected sample video preview and GPS CSV filename, and mobile layout with no page-level horizontal overflow. The mock-renderer test also passes.
- A combined live browser/HTTP server test was stopped by the environment's external-telemetry safety check. Browser rendering and interactions were therefore checked against local offline fixtures, and backend upload/AI/permissions against Django's real test client. Do not treat this as an internet-deployed system validation.
- The Studio starts on port 8012 (Docker template remains 8000). The Windows launcher itself is not executed here.
