# Authenticate if needed (usually already authenticated in Cloud Shell/Local)
# gcloud auth login

# Set Project
gcloud config set project studybuddyai-425

# Deploy to Cloud Run
# Service Name: studybuddy-backend
# Region: us-central1 (matching the URL in index.html)
# Source: Current directory (.)
# Env Vars: Loaded from env.yaml

Write-Host "Deploying studybuddy-backend to Cloud Run..."
gcloud run deploy studybuddy-backend `
    --source . `
    --env-vars-file env.yaml `
    --region us-central1 `
    --allow-unauthenticated `
    --project studybuddyai-425 `
    --quiet

Write-Host "Deployment command finished."
