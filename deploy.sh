#!/usr/bin/env bash
# =============================================================================
# deploy.sh – Build & Deploy Krishi Bondhu to Google Cloud Run
#
# Prerequisites:
#   1. gcloud CLI installed and authenticated  (gcloud auth login)
#   2. Docker installed
#   3. .env file with GOOGLE_API_KEY present locally
#   4. Set GCP_PROJECT below (or export GCP_PROJECT=<your-project-id>)
#
# Usage:  bash deploy.sh
# =============================================================================
set -euo pipefail

# ── Config – edit these ───────────────────────────────────────────────────────
GCP_PROJECT="${GCP_PROJECT:-YOUR_GCP_PROJECT_ID}"
REGION="${REGION:-asia-south1}"           # Mumbai – closest to Bangladesh
SERVICE_NAME="krishi-bondhu"
IMAGE="gcr.io/${GCP_PROJECT}/${SERVICE_NAME}:latest"

# ── Validate ──────────────────────────────────────────────────────────────────
if [[ "$GCP_PROJECT" == "YOUR_GCP_PROJECT_ID" ]]; then
  echo "❌  Please set GCP_PROJECT before running this script."
  exit 1
fi

if [[ ! -f ".env" ]]; then
  echo "❌  No .env file found. Create one with GOOGLE_API_KEY=<key> first."
  exit 1
fi

GOOGLE_API_KEY="$(grep -m1 '^GOOGLE_API_KEY=' .env | cut -d= -f2- | tr -d '"' | tr -d "'")"
if [[ -z "$GOOGLE_API_KEY" ]]; then
  echo "❌  GOOGLE_API_KEY not found in .env"
  exit 1
fi

echo "✅  Project: ${GCP_PROJECT}"
echo "✅  Region:  ${REGION}"
echo "✅  Image:   ${IMAGE}"
echo ""

# ── Step 1: Enable required APIs ─────────────────────────────────────────────
echo "🔧 Enabling Cloud APIs…"
gcloud services enable \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  containerregistry.googleapis.com \
  secretmanager.googleapis.com \
  --project="${GCP_PROJECT}" --quiet

# ── Step 2: Store API key in Secret Manager ───────────────────────────────────
echo "🔐 Storing GOOGLE_API_KEY in Secret Manager…"
echo -n "${GOOGLE_API_KEY}" | \
  gcloud secrets create google-api-key \
    --project="${GCP_PROJECT}" \
    --data-file=- \
    --replication-policy=automatic 2>/dev/null || \
  echo -n "${GOOGLE_API_KEY}" | \
  gcloud secrets versions add google-api-key \
    --project="${GCP_PROJECT}" \
    --data-file=-

# ── Step 3: Build & push image ────────────────────────────────────────────────
echo "🐳 Building Docker image…"
gcloud auth configure-docker --quiet
docker build --platform linux/amd64 -t "${IMAGE}" .

echo "📤 Pushing image to GCR…"
docker push "${IMAGE}"

# ── Step 4: Grant Cloud Run SA access to the secret ──────────────────────────
PROJECT_NUMBER="$(gcloud projects describe "${GCP_PROJECT}" --format='value(projectNumber)')"
SA="service-${PROJECT_NUMBER}@serverless-robot-prod.iam.gserviceaccount.com"

gcloud secrets add-iam-policy-binding google-api-key \
  --project="${GCP_PROJECT}" \
  --member="serviceAccount:${SA}" \
  --role="roles/secretmanager.secretAccessor" --quiet 2>/dev/null || true

# ── Step 5: Deploy to Cloud Run ──────────────────────────────────────────────
echo "🚀 Deploying to Cloud Run (region: ${REGION})…"
gcloud run deploy "${SERVICE_NAME}" \
  --project="${GCP_PROJECT}" \
  --region="${REGION}" \
  --image="${IMAGE}" \
  --platform=managed \
  --allow-unauthenticated \
  --memory=1Gi \
  --cpu=1 \
  --timeout=120 \
  --min-instances=0 \
  --max-instances=3 \
  --set-secrets="GOOGLE_API_KEY=google-api-key:latest" \
  --quiet

# ── Done ──────────────────────────────────────────────────────────────────────
SERVICE_URL="$(gcloud run services describe "${SERVICE_NAME}" \
  --project="${GCP_PROJECT}" --region="${REGION}" \
  --format='value(status.url)')"

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ✅  Krishi Bondhu deployed!"
echo "  🌐  URL: ${SERVICE_URL}"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "Test queries to run against the live URL:"
echo "  → আমার আলুর পাতায় বাদামি দাগ, কি করব?"
echo "  → Rangpur-এ এই সপ্তাহে বৃষ্টি হবে কি?"
echo "  → পেঁয়াজের দাম কেমন এখন?"
