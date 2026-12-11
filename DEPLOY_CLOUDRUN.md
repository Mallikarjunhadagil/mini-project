# Deploy to Google Cloud Run (always online, no program to start)

Run these in PowerShell from the project folder. Replace the words in CAPITALS.

## What you need first
- A Google account and a project at https://console.cloud.google.com with **billing enabled** (new accounts get free credit; a card is asked for).
- The Google Cloud CLI: https://cloud.google.com/sdk/docs/install  (then reopen PowerShell).

## One-time setup
```powershell
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com
```

## Secrets (kept out of the code)
Make a random session key and store your data.gov.in key as secrets:
```powershell
$sk = -join ((48..57)+(97..122) | Get-Random -Count 48 | ForEach-Object {[char]$_})
$sk | gcloud secrets create SECRET_KEY --data-file=-
"PASTE_YOUR_DATA_GOV_KEY" | gcloud secrets create DATA_GOV_API_KEY --data-file=-

$num = gcloud projects describe YOUR_PROJECT_ID --format="value(projectNumber)"
foreach ($s in "SECRET_KEY","DATA_GOV_API_KEY") {
  gcloud secrets add-iam-policy-binding $s --member="serviceAccount:$num-compute@developer.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
}
```

## Deploy
```powershell
gcloud run deploy farm-assistant --source . --region asia-south1 --allow-unauthenticated `
  --min-instances 1 --max-instances 1 --memory 1Gi `
  --set-secrets "SECRET_KEY=SECRET_KEY:latest,DATA_GOV_API_KEY=DATA_GOV_API_KEY:latest" `
  --set-env-vars "ADMIN_EMAILS=YOUR_EMAIL,SEED_DEMO=1"
```
The first build takes a few minutes. It ends by printing a **Service URL** (`https://farm-assistant-....run.app`). That link works on any phone, all the time.

- `SEED_DEMO=1` loads clearly labelled demo farmers/listings so the app is never empty. Remove it (`gcloud run services update farm-assistant --remove-env-vars SEED_DEMO`) for real use.
- `--allow-unauthenticated` makes it public, which a website needs.

## Update after changing code
Run the same `gcloud run deploy ...` command again (or just `gcloud run deploy farm-assistant --source . --region asia-south1`).

## Important limits (be honest in your demo)
- **Data is not permanent.** The database is a file inside the container. It is kept while the service keeps running, but it is **reset on every new deploy and whenever Google restarts the container**. Accounts, expenses, listings and uploaded photos can disappear. For permanent data the app must move to Cloud SQL (PostgreSQL); that is a code change, ask for it if needed.
- **Disease detection stays in demo mode** (TensorFlow is not in this container, to keep it small).
- `--min-instances 1` keeps one copy always on, so there is no slow wake-up. It costs a small amount per month beyond the free credit. Use `--min-instances 0` to pay nothing when idle (the first visit after a quiet period then takes ~10 seconds, and the data resets more often).
- Chat uses auto-refresh (no instant push) on this setup.

## Check it
```powershell
gcloud run services describe farm-assistant --region asia-south1 --format="value(status.url)"
gcloud run services logs read farm-assistant --region asia-south1 --limit 50
```

## Stop / delete (to avoid charges)
```powershell
gcloud run services delete farm-assistant --region asia-south1
```
