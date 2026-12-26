# RoadSense Studio — AI & 3D

RoadSense collects dashcam footage and GPS data, analyses video frames with a trained neural network, stores reviewed observations and compares surveyed routes. It includes an interactive Three.js road explorer and a central database.

**Status:** deployment-oriented portfolio prototype. The AI model runs out of the box. Road safety, model accuracy, load capacity, privacy compliance and road coverage require further validation before an operational or commercial release.

## Windows quick start

1. Install 64-bit Python 3.12 with “Add Python to PATH” selected.
2. Extract this ZIP to a **new** folder. Do not overwrite the earlier RoadSense project or copy its SQLite database. This version has a fresh schema.
3. Double-click **start.bat** next to manage.py. Internet is needed to install Python packages on the first run. The model and 3D library are included.
4. Keep both the web server and **RoadSense AI Worker** terminal windows open.
5. Open http://127.0.0.1:8012/ and click Create an account. Use a strong password. The demo route data appears on the dashboard.
6. Stop both processes with Ctrl+C before shutting down. If a job was interrupted, stop *all* workers and run `python manage.py recover_jobs` in the activated environment, then restart.

This Studio edition runs on port 8012 to avoid the older application on port 8000. If port 8012 is busy, use the manual commands with 8013. No GPU is required. Windows launcher is provided but was not executed in this environment.

## Try the complete workflow

- On the new sign-in screen click Create account, register a username and password, and sign in. Open **Upload dashcam**. Drag in a video or click Choose video, preview the selected video, add GPS and route details, and submit. Actual upload progress appears before worker status. Enter a new route name such as "Practice road"; keep the default recording time. Choose examples/sample.mp4 and examples/gps.csv. Both are synthetic. Confirm permission and submit.
- The worker processes queued jobs, runs real ONNX inference, stores annotated frames and updates the status. The synthetic clip is intended to demonstrate workflow, not verify real pothole accuracy.
- Open the survey. Review each JPEG and its detection confidence/boxes. Change categories if needed, select severity and confirm. Clear means severity zero. Skip uncertain or duplicate samples.
- Return to Overview. The route score includes only current, confirmed GPS checkpoints. Select any route and rotate the schematic 3D road, zoom, and inspect markers. Use Previous/Next for every checkpoint (up to 34 markers are drawn at a time). The animated vehicle, terrain and checkpoints are an illustrative model, not measured geometry or navigation.
- Export your observations as CSV. Choose Load map tiles only if you want to contact an external map provider. The offline plot and 3D model work without a map API.
- Test with your own redacted, permissioned and GPS-synchronized clip. Use a short H.264 constant-frame-rate MP4. Limit of 150 MB and 5 minutes. The worker samples at 2-second intervals. GPS CSV headers are seconds,lat,lng, with increasing time relative to video start. Each camera location is matched to the nearest reading within 2 seconds, not the defect's exact physical coordinates.

## Model and categories

| Feature | Implementation |
| --- | --- |
| Potholes, cracks, manholes | Bundled trained YOLOv8n ONNX network; RGB letterbox preprocessing, 0.35 candidate threshold, per-class NMS, annotated bounding boxes |
| Poor visibility | Low luminance or contrast screening (heuristic, not an AI weather classifier) |
| Direction/sign text | Optional Tesseract LSTM OCR for blue/green sign-like rectangular regions; results are shown for human review |
| Uneven surface, faded markings, damaged or obstructed boards, barriers, waterlogging, roadworks, congestion | Manual review categories; dedicated detection models still required |
| Severity | Human-assigned level 1–3. Model confidence is not severity, depth or calibrated probability. |

If Tesseract is installed and found on PATH, OCR runs automatically on qualifying sign regions. For Windows, install a trusted Tesseract 5 distribution separately (including English language data), then set TESSERACT_CMD to its tesseract.exe path if it is not on PATH. Set OCR_LANG to an installed language combination such as eng+hin+mar; it defaults to eng. Set ROAD_OCR=0 to disable. OCR does not determine if a missing or unreadable sign is actually present.

The original model is **SafeVixAI/pothole-detector-yolov8n** at revision 62861c3bb2b19db21f5fd71283680bbdb21fd07b, file pothole.onnx. SHA-256 40a98f1bf3e1a880675db95b6b8b502f09b75d63f2215f34a998e09e586e976e. Source: https://huggingface.co/SafeVixAI/pothole-detector-yolov8n/tree/62861c3bb2b19db21f5fd71283680bbdb21fd07b . Original model card and MIT notice are in models/. The author notes the training and validation split overlapped, as well as upstream Ultralytics AGPL-3.0 metadata. Do not treat published metrics or MIT notice alone as independent validation or commercial rights clearance. Review upstream framework, weights and data licenses before commercial distribution; replace with an appropriately licensed independently validated model when needed. Three.js is bundled under its MIT notice.

### Train your own model
The optional ml/train.py uses Ultralytics to train/evaluate/export the same 3-class model contract. Install ml/requirements.txt in a **separate** training environment after reviewing licensing, obtain a licensed annotated dataset (for example RDD2022 for potholes/cracks, plus licensed manhole data), produce disjoint train/validation/test splits by road trip, and use the supplied ml/data.example.yaml structure. Run:

    python ml/train.py --data path/to/data.yaml --base path/to/trusted-local-weights.pt --epochs 50 --device cpu

For GPU specify the proper device. Compare precision/recall, mAP, missed detections, false-positive rates and per-region/lighting metrics using held-out trips. Candidate ONNX must have [1,3,640,640] RGB input and [1,7,8400] output, classes pothole, crack, manhole in that order. After validation, replace models/road_damage.onnx, restart the worker and record new provenance. Adjust runtime adapter if export tensor contract differs. The training script is supplied but not run (no user-provided labelled dataset). A local prediction utility is included: `python ml/predict.py path/to/image.jpg --output result.jpg`.

## How ratings work
Each signed-in user can upload to a centrally named route or create a new route label. Use consistent labels for the same corridor, direction and start/end points. For example "Khopoli → Panaji · Via Kolhapur" and "Khopoli → Panaji · Via Raigad" are fictional examples.

The current score = 10 − 3 × average confirmed severity (0–3) of located samples. Latest valid observation per GPS coordinate rounded to 4 decimals is retained. Shared or user-owned observations contribute. Temporary issues expire after 2 hours, other conditions after 30 days. The demo is always labelled and separate. Observations without GPS are excluded. This simple rating is not length-weighted or lane-aware; it may merge nearby defects, and a longer route or more thoroughly sampled route may appear worse. There is no coverage guarantee or live road routing, map matching, navigation, automatic critical hazard alerts, precise roughness or physical pothole depth measurement. Think of scores as a relative inspection summary for similarly surveyed trips, not safe driving advice.

## Architecture / technologies

    Browser (Django templates, CSS, JavaScript, Three.js, optional Leaflet)
       |
    Django views + auth + CSRF + JSON/CSV interfaces
       |
    SQLite (local) or PostgreSQL (deployment)
       |
    Worker polls queued surveys, claims one atomically
       |
    OpenCV → ONNX Runtime CPU → optional OCR → evidence + GPS observations
       |
    Review → current route summaries → 3D and GPS views

- `roads/models.py` defines Route, Survey and Observation, including job states, evidence, model hash, sharing and review.
- `roads/views.py` connects web pages, permissions, uploads, review, reports and data export.
- `roads/analysis.py` implements actual inference and OCR. `roads/worker.py` handles background processing; `manage.py worker` runs it.
- `roads/templates/` and `roads/static/` contain all frontend code.
- `models/` contains actual pretrained ONNX weights and provenance.
- `ml/` contains a retraining pipeline and one-image inference command.
- `docs/VERIFICATION.md` records executed tests and gaps.

## Manual setup on PowerShell
From the extracted directory containing manage.py:

    python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe manage.py migrate
    .venv\Scripts\python.exe manage.py demo
    .venv\Scripts\python.exe manage.py collectstatic --noinput
    .venv\Scripts\python.exe manage.py runserver 127.0.0.1:8012 --noreload

In a second terminal (same directory):

    .venv\Scripts\python.exe manage.py worker

Use .venv/bin/python on Linux/macOS. For a local PostgreSQL database set PGDATABASE, PGUSER, PGPASSWORD, PGHOST and PGPORT in **both** terminals before migrations, startup and worker. Use a dedicated empty database and least-privilege DB account. SQLite is for local development; run a single worker on SQLite.

## Docker / PostgreSQL deployment template

Copy .env.example to .env and set unique values for both credentials (generate them with `python -c "import secrets;print(secrets.token_urlsafe(48))"`). Run `docker compose up --build` with Docker Compose. The web service binds only to host loopback, with a separate background worker and named volumes. Register on localhost. Administrator account: `docker compose exec web python manage.py createsuperuser`. This Compose setup is a development/staging template; it has not been executed here.

For public production, put Gunicorn behind a trusted TLS reverse proxy, configure body size and rate limits, set DJANGO_PRODUCTION=1, secure DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS and DJANGO_CSRF_ORIGINS. Enable TRUST_HTTPS_PROXY=1 only if the proxy strips client-provided forwarded headers. Production disables public registration; create accounts via admin. Add rate limiting for login/upload, a restricted network and worker sandbox for untrusted media, backups, monitoring, quotas, retention/deletion policy and incident response. Keep raw footage access limited and never publish the private media directory. Validate deployments and security before exposing to the internet. Web health endpoint: /health/ (liveness only, does not check worker/DB).

## API and privacy

Authenticated GET /api/routes/ returns routes, score, count of reviewed locations, issue categories and approximate positions. Raw survey tracks appear only for your own surveys and fictional demos. GET /survey/{id}/status/ polls job state for owner. GET /export/ returns own CSV, containing sensitive GPS and model version. The web interface uses session authentication and CSRF for changes. This is JSON HTTP API: a separate token-authorized service is not included.

By default, a real survey is private to its uploader. Users can opt in to sharing rounded, reviewed GPS observations (roughly 11 m latitude granularity, which remains sensitive); clips and complete tracks are not shared. Route labels are shared catalogue entries, so do not include private addresses or personal details. Do not upload unredacted footage. Face/plate blurring is not automated. No audio is analysed, but source clips retain any included audio. Originals and evidence are stored on the same machine until explicitly deleted. Shared observations can be withdrawn. Admin access is reserved for trusted operators. Public/govt deployment requires further legal, privacy and security review. Raw data, .env, keys and DB should never be committed.

## Tests
Run `python manage.py test` from the project folder, and if Node is installed `node tests/frontend_smoke.cjs`. The mock-renderer test checks geometry construction and selection, not browser/GPU appearance. CI configuration runs Django tests. See docs/VERIFICATION.md for evidence and outstanding validation.

## Studio interface

The new edition has a separate login/signup experience, sidebar navigation, a drag-and-drop video uploader with local video preview and upload transfer progress, and an expanded animated Three.js model with checkpoint controls. The expressway image is a credited CC BY-SA 4.0 photograph; see roads/static/images/CREDITS.txt. Both the backend and AI model are inherited from the Pro version. Use the new folder and port 8012. For a user migrating from the original small prototype do not copy its database. For a verified Studio/Pro schema database, back up before switching; the new release uses the same model migrations as the Pro release. Docker template still uses port 8000.
