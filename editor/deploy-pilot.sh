#!/usr/bin/env bash
# Deploy only to the isolated pilot. Keep the existing Cloud Run invocation policy.
set -euo pipefail

: "${PROJECT:?Google Cloud pilot project ID}"
: "${CLIENT_ID:?Google web OAuth client ID}"
: "${INBOX:?Private inbox bucket name}"
: "${PUBLIC_BUCKET:?Pilot calendar bucket name}"
: "${REGION:=europe-west1}"
: "${REPOSITORY:=mixtape}"
if [[ $PUBLIC_BUCKET == ut-mixtape || $INBOX == ut-mixtape || $INBOX == "$PUBLIC_BUCKET" ]]; then
  echo 'Use two isolated pilot buckets.' >&2
  exit 1
fi

cd "$(dirname "$0")/.."
service=mixtape-editor-pilot
account="$service@$PROJECT.iam.gserviceaccount.com"
image="$REGION-docker.pkg.dev/$PROJECT/$REPOSITORY/$service:$(git rev-parse --short HEAD)"
cloud=(gcloud --project="$PROJECT")
"${cloud[@]}" storage objects describe "gs://$PUBLIC_BUCKET/advent-2026/data/submissions.json" >/dev/null
if [[ $("${cloud[@]}" storage buckets describe "gs://$INBOX" --format='value(public_access_prevention)') != enforced ]]; then
  echo 'Enable public access prevention on the inbox before deploying.' >&2
  exit 1
fi

docker build --platform linux/amd64 -t "$image" -f editor/Dockerfile .
docker push "$image"
"${cloud[@]}" run deploy "$service" --image="$image" --region="$REGION" \
  --service-account="$account" --min=0 --max=1 --min-instances=0 --cpu-throttling \
  --concurrency=1 --max-instances=1 --memory=4Gi --cpu=2 \
  --timeout=600 --set-env-vars="INBOX=$INBOX,PUBLIC_BUCKET=$PUBLIC_BUCKET,CLIENT_ID=$CLIENT_ID" \
  --set-secrets=/etc/mixtape/editors.json=mixtape-pilot-editors:latest,SESSION_KEY=mixtape-pilot-session:latest \
  --quiet
"${cloud[@]}" run services describe "$service" --region="$REGION" --format='value(status.url)'
