# Trend2Script 🍵

**From a rising YouTube video to a 30-second reel brief.** A Moroccan mint tea video climbs from **#35 to #5**. Trend2Script checks whether the numbers justify an alert, then gives a human creator a script, shot list and editing plan.

[Quick test](#quick-test) · [Floci demo](#floci-demo) · [How it works](#how-it-works) · [Troubleshooting](#troubleshooting)

```mermaid
flowchart LR
    A["First look<br/>Rank 35 · 10k views"] --> B["Second look<br/>Rank 5 · 20k views"]
    B --> C["96 / 100<br/>One trend alert"]
    C --> D["One creative brief<br/>Four scenes"]
    D --> E["Replay<br/>Zero duplicates"]
```

*Figure 1 · The complete simulation. The video and its metrics are fictional. The scoring and duplicate checks run in Python.*

| Choose your path | What you need | What you will see |
|---|---|---|
| **Quick test** | Python 3.12 and PowerShell | Terminal results and two files, fully offline |
| **Floci demo** | Docker Desktop, Python and internet for setup | Streamlit dashboard and seven emulated AWS services |

Neither path needs a YouTube key, AWS account, GPU or paid model. MOCK uses prepared writing templates. A human produces the video.

## Quick test

Open PowerShell in the folder containing `pipeline.py`. If you already have the project, skip the clone commands.

```powershell
git clone https://github.com/checkmata/Trend2Script.git
cd Trend2Script
```

The repository is private. Sign in with an authorized GitHub account if prompted.

### 1. Check the folder and Python

```powershell
Test-Path .\pipeline.py
python --version
```

**Expect** `True` and a Python version such as `Python 3.12.4`.

### 2. Run the six tests

```powershell
python -B -m unittest -v
```

**Expect** six lines ending in `ok`, followed by `Ran 6 tests in ...s` and `OK`. Timing varies. These tests cover scoring, repeated events, Windows clock resolution, manual imports and the order of operations.

### 3. Simulate the rank jump

```powershell
python -B pipeline.py rehearse
```

**Expected Windows output**

```text
REHEARSAL ONLY - memory test double, no Floci or AWS calls
initial rank 35 score 10 {'alerts': 0, 'briefs': 0}
jump rank 5 score 96 {'alerts': 1, 'briefs': 1}
repeat rank 5 score 96 {'alerts': 0, 'briefs': 0}
Verified brief and exported to exchange\rehearsal
```

The counts show **new** work per step. The last two zeros mean the original brief survived and no duplicate was created. Each rehearsal starts fresh in memory. It does not populate the dashboard.

### 4. Inspect the result

```powershell
Get-ChildItem .\exchange\rehearsal -Name
Get-Content .\exchange\rehearsal\brief.json -Raw | ConvertFrom-Json | Select-Object title, language, duration
notepad .\exchange\rehearsal\brief.md
```

**Expect** `brief.json` and `brief.md`. The title is **Can you recognize Morocco by sound?** The language is English and the duration is 30 seconds. Scroll to the storyboard.

| 0–4 seconds | 4–11 seconds | 11–21 seconds | 21–30 seconds |
|:---:|:---:|:---:|:---:|
| 🥛 Glass | 🌿 Mint | 🫖 Teapot | 🪑 Extra chair |
| Hide the setting | Give the first clue | Let the audience hear the pour | Reveal the tray and invite a guest |

*Figure 2 · Four shots turn a trend into an original sound quiz. The exported brief also includes three alternative angles, narration, visual prompts, editing notes, a caption, hashtags and a call to action.*

## Floci demo

Use this path to show the cloud architecture. **The quick test passed locally. The full Docker and Streamlit walkthrough still needs end-to-end verification.** The following checkpoints describe expected behavior on a clean stack.

### 1. Prepare Windows

Start Docker Desktop with Linux containers. Keep several GB free and use a trusted machine because Floci mounts the Docker socket to run Lambda. In the project folder run

```powershell
docker info --format '{{.OSType}}'
docker compose version
Get-PSDrive C
```

**Expect** `linux`, a Compose version and a drive report. Check the Free column before downloading images.

### 2. Install once while online

```powershell
.\setup.ps1
```

**Expect** Python packages installed in `.trend-env`, Floci and Python Lambda images downloaded, a resource report, six passing tests and `Run .\start.ps1 next.` Allow the command to finish before continuing.

### 3. Launch the dashboard

```powershell
.\start.ps1
```

**Expect** a resource report and a running Streamlit server. Leave this window open. Visit [http://127.0.0.1:8501](http://127.0.0.1:8501) and look for **Reel planning studio**. Floci uses port 4576.

### 4. Walk through the demo

Select **MOCK**. Start with an empty demo and wait for each action to complete.

| Action | Expected result |
|---|---|
| Click **Collect mock baseline** | Two videos, zero trends, zero briefs. Mint tea starts at #35. |
| Click **Simulate 35 → 5** | One trend and one brief. Tea scores 96. The Rabat sketch video stays at #12. |
| Open **Trends** and select the tea video | Rank history #35 → #5, growth 100%, engagement 8%. |
| Open **AWS activity** | Resource details and a timeline including Lambda scoring, SNS publication and the S3 brief write. |
| Open **Brief library** | Read the hook and four scenes. Download Markdown and JSON using the two buttons. |
| Click **Replay snapshot** | Zero new alerts and zero new briefs. The totals stay at one each. |

<details>
<summary><strong>Prefer a single command for the Floci simulation?</strong></summary>

With the server running, open a second PowerShell in the project folder. On a clean demo run

```powershell
.\demo.ps1
```

Expect the resource report, the same three rank and score lines as the rehearsal, then `Verified brief and exported to exchange`. Click **Refresh data** in the dashboard. This route writes `exchange/brief.md` and `exchange/brief.json`. If you already used the buttons, save your results and reset first. Run one consumer at a time.

For a combined unit and integration check, use `.\test.ps1 -Integration` on a clean demo. It runs the demo itself.

</details>

### 5. Repeat or stop

To repeat, save any demo imports you need. In a second PowerShell in the project folder run

```powershell
.\reset.ps1
```

**Expect** `Demo records removed`. Click **Refresh data**. Reset deletes simulated snapshots, alerts, timeline entries and briefs, including manual demo imports. It keeps live records and local downloads.

To stop, press **Ctrl+C** in the Streamlit window and then run

```powershell
.\shutdown.ps1
```

**Expect** the Floci container to stop. Before presenting offline, complete one connected run, reset and rehearse again with the network disconnected.

## How it works

```mermaid
flowchart TD
    UI["Streamlit or PowerShell"] --> C["Python collector"]
    SSM["SSM · configuration"] --> C
    C --> S3[("S3 · snapshots")]
    C --> EB["EventBridge · route snapshot event"]
    EB --> Q["SQS · jobs"]
    Q --> W["Python worker"]
    S3 --> W
    W <--> L["Lambda · score the video"]
    W <--> DB[("DynamoDB · history and alert keys")]
    W -->|First qualifying alert| SNS["SNS · announce trend"]
    SNS --> A["SQS · alerts"]
    A --> P["Brief planner"]
    P --> B[("S3 · brief JSON")]
    P --> DB
    B --> UI
```

*Figure 3 · Floci emulates the seven AWS services. The foreground Python worker processes queued events when you trigger a collection. This demo has no background timer.*

### Why 96 points?

| Signal | Calculation | Points |
|---|---|---:|
| Rank | 35 − 5 = 30 places gained | 45 / 45 |
| View growth | (20,000 − 10,000) ÷ 10,000 = 100% | 35 / 35 |
| Engagement | (1,500 likes + 100 comments) ÷ 20,000 = 8% | 16 / 20 |
| **Total** | **45 + 35 + 16** | **96 / 100** |

A video needs a previous observation, a top-20 rank and at least 65 points. The first observation scores 10 from engagement alone. The score measures recent momentum and cannot guarantee future popularity.

### Try a different brief

In **Codex exchange**, export the tea trend and download the [writing prompt](CODEX_PROMPT.md). Use Codex separately or upload [sample-import.json](sample-import.json) offline. Click **Validate and import**, then **Refresh data**. Expect one trend and two versions if you already generated a MOCK brief. Repeating the import should show **Already imported**.

For manual generation only, select **CODEX_MANUAL** before the jump. Expect one trend and no brief until import. Review generated claims and originality yourself.

<details>
<summary>Optional live YouTube collection</summary>

With Floci running, enter a YouTube Data API v3 key at the hidden prompt.

```powershell
.\.trend-env\Scripts\python.exe pipeline.py key
```

Click **Collect live YouTube MA** twice at different times. This uses internet and API quota. Results vary and an alert is not guaranteed. The collector filters popular Moroccan videos by duration up to 180 seconds, which cannot confirm Shorts status. Run the command again and enter `MOCK` to restore the default. Keep keys out of Git.

</details>

## Troubleshooting

| Symptom | What to do |
|---|---|
| Python cannot find pipeline.py | Open the folder containing this README and run `Test-Path .\pipeline.py`. |
| Docker is unavailable or the drive is nearly full | Use the quick test. For Floci, free several GB and wait for Docker Desktop to report a running engine. |
| Dashboard is empty after rehearsal | Use the dashboard buttons or the Floci demo command. The rehearsal is isolated. |
| Baseline already exists | Save your demo results, then run `.\reset.ps1` while Floci is running. |
| Queue timeout or Lambda error | Check `docker image ls` and `docker compose -p trend2script -f compose.trend.yml logs --tail 100 floci`. Reset does not purge pending queue messages. |

## Further reading

[Seven-minute professor demo](DEMO_GUIDE.md) · [Architecture](ARCHITECTURE.md) · [Presentation Q&A](PRESENTATION_GUIDE.md)

Built on [Yassine Agouram’s Shorts Trend Alert](https://github.com/YassineAgouram/shorts-trend-alert). The [original French instructions](ORIGINAL_README.md) describe the separate legacy deployment. Use `compose.trend.yml` through the PowerShell scripts for Trend2Script.
