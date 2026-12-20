# Trend2Script — Automated Trend Detection and AI-Powered Content Planning Using Floci

Track short videos, explain why one is gaining momentum and hand a human producer a complete original reel brief. No rendering, uploading, paid model or GPU. The dashboard uses Floci data only. The mock inputs and template outputs are labeled.

## Quick start on Windows

Install Python 3.12 with pip and Docker Desktop with Linux containers and Compose v2. Start Docker Desktop, allow several GB for images and install dependencies online once. Use a trusted machine because Floci needs the Docker socket for [Lambda containers](https://floci.io/floci/services/lambda/). Open PowerShell in this repository.

```powershell
.\setup.ps1
.\start.ps1
```

Open http://127.0.0.1:8501 and follow [the walkthrough](DEMO_GUIDE.md). Startup is foreground. For an automated run use a second PowerShell window in the same folder.

```powershell
.\test.ps1
.\demo.ps1
```

Demo expects a clean simulation and exports exchange/brief.json and exchange/brief.md. To repeat, run .\reset.ps1 first. Reset removes demo rows and demo/ objects including manual demo imports. It keeps live records and local downloads. Stop Streamlit with Ctrl+C then run .\shutdown.ps1. This stops the dedicated Compose service. Avoid removing its container if you need its state.

## Operation

For a dependency-free logic rehearsal run `python -B pipeline.py rehearse`. It uses the unit-test double, prints rank and score checks, then writes exchange/rehearsal/brief.md and brief.json. This cannot verify Floci. The Streamlit application always uses Floci.

- MOCK runs without YouTube or a model service after setup. Warm up with a complete run while connected, then reset and rehearse disconnected. Keep the downloaded image versions until after the presentation.
- CODEX_MANUAL exports one alert. Use [the prompt](CODEX_PROMPT.md) externally and import one JSON object in Codex exchange. The bundled sample-import.json tests the interface offline. Actual Codex access is separate and may require connectivity and an account. There is no API billing integration.
- Optional live collection requires internet and a YouTube Data API v3 key. Run `.\.trend-env\Scripts\python.exe pipeline.py key` and enter it at the hidden prompt. Select Collect live YouTube MA twice at different times. Enter MOCK to restore the default. Treat local SSM as demonstration storage. No secrets belong in Git. Live requests consume quota. Short duration alone does not establish Shorts status.
- [Architecture](ARCHITECTURE.md) and [presentation Q&A](PRESENTATION_GUIDE.md) explain the tradeoffs. The new entry point uses compose.trend.yml and dedicated resources. The original scripts below remain available separately. Do not mix the two deployments.

## Verification and recovery

Run .\test.ps1 for dependency-free unit tests. Run .\test.ps1 -Integration on a clean demo to provision resources, invoke the real local stack, check rank and event counts and read back the brief. This writes demo data. Only run one consumer at a time.

During development the Windows drive ran out of space. Unit tests and Compose configuration checks passed. Docker execution, the Streamlit interface, real YouTube and disconnected Lambda startup still need verification. Ports 4576 and 8501 must be available. Inspect failures with `docker compose -p trend2script -f compose.trend.yml logs --tail 100 floci`. Check both images with `docker image ls`. For an interrupted demo with stale queue messages, first save any important results. A fresh isolated stack can be created by changing the Compose project name in common.ps1 after shutting down the old stack.

---

## Original Shorts Trend Alert (Floci / AWS local)

Alerte quand un YouTube Short (« reel ») monte dans les tendances.

## Architecture

```
EventBridge (rate 15 min)
        │
        ▼
Lambda collector ──► SSM (clé API YouTube)
   │  YouTube Data API v3 : videos.list chart=mostPopular, par région
   │  filtre Shorts (durée ≤ MAX_SHORT_SECONDS)
   ├──► S3  snapshots/<ts>.json        (historique brut)
   └──► SQS shorts-snapshot-queue ──(DLQ après 3 échecs)
                │
                ▼
        Lambda analyzer ◄──► DynamoDB ShortsTrendState (dernier rang, best rank, cooldown, TTL 7 j)
                │  règles : NEW_ENTRY (entrée dans le top N) | RANK_UP (≥ RANK_JUMP places) | cooldown
                ▼
        SNS shorts-trend-alerts
          ├──► Lambda notifier ──► Telegram (ou simple log)
          └──► SQS shorts-notifications-queue (pour vérifier en local)
```

## Prérequis
Docker, AWS CLI v2, Python 3, curl.

## Étapes
1. `cp _env.example .env` (laisser `YOUTUBE_API_KEY=MOCK` pour tester sans clé)
2. `docker compose up -d` puis `curl localhost:4566/_floci/health`
3. `bash scripts/01_infra.sh`   # S3, DynamoDB, SQS, SNS, SSM, IAM
4. `bash scripts/02_deploy.sh`  # Lambdas + triggers + EventBridge
5. `bash scripts/03_test.sh`    # 2 runs mock, lecture des notifications
   (ou `bash scripts/run_all.sh` pour tout enchaîner)
6. Logs : `aws --endpoint-url http://localhost:4566 logs tail /aws/lambda/shorts-notifier`
   (ou `docker logs`) si les logs CloudWatch sont supportés par votre version de Floci.

## Passer en réel
- Créer une clé YouTube Data API v3 (Google Cloud Console), mettre-la dans `.env`
  (`YOUTUBE_API_KEY=...`) puis relancer `01_infra.sh` (met à jour SSM) et `02_deploy.sh`.
- Telegram : créer un bot via @BotFather, renseigner `TELEGRAM_BOT_TOKEN` et `TELEGRAM_CHAT_ID`.
- Les conteneurs Lambda doivent avoir un accès internet sortant.

## Limites à connaître
- YouTube n'expose pas d'API « trending Shorts » : on utilise `mostPopular` et on filtre par durée.
  Les Shorts y sont peu nombreux ; pour plus de couverture, ajouter des `videoCategoryId`
  (ex. 10 Musique, 23 Comédie, 24 Divertissement) ou compléter avec `search.list` (coût de quota élevé).
- Quota API : 1 unité par appel `videos.list`. 3 régions × 96 runs/jour ≈ 288 unités (quota 10 000/jour).

## Dépannage
- Lambda ne joint pas Floci : ajuster `LAMBDA_AWS_ENDPOINT` (Linux : `http://host.docker.internal:4566`
  grâce à `extra_hosts`, sinon l'IP du bridge Docker, ex. `http://172.17.0.1:4566`).
- Le planificateur ne déclenche rien : appelez le collector à la main (`03_test.sh`) ; la logique en aval est identique.
- Vérifier que votre version de Floci supporte SNS→Lambda ; sinon la file `shorts-notifications-queue` reste la sortie de référence.
