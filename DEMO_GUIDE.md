# Seven-minute demonstration

## Prepare beforehand

Start Docker Desktop with Linux containers. Open PowerShell in the Trend2Script folder. Run these commands online once.

```powershell
.\setup.ps1
.\test.ps1 -Integration
.\reset.ps1
.\shutdown.ps1
```

The integration check expects a fresh demo. If an earlier demonstration exists, save its results and reset before testing. Confirm the test exports both exchange files. Rehearse offline once with the cached images. The local environment used for development ran out of disk before this Docker check could run.

## 0:00–1:00 · Infrastructure

```powershell
.\start.ps1
```

Open http://127.0.0.1:8501 and AWS activity. Expect a resource report including Python 3.12, two queues, the rule, topic subscription, SSM setting, bucket response and table status.

Say “We are using seven AWS services locally through Floci. Only the input videos and the offline writing examples are simulated content. No real AWS credentials are needed.”

## 1:00–2:00 · Baseline

Choose MOCK and click Collect mock baseline. Expect two videos, zero alerts, zero briefs. The mint tea video starts at rank 35 with 10,000 views.

Say “We save a snapshot in S3. EventBridge routes its location to SQS. A Python consumer asks Lambda to compute a score and stores the results in DynamoDB. A single observation cannot establish growth.”

## 2:00–3:00 · Detection

Click Simulate 35 → 5. Inspect Moroccan mint tea in Trends. Expect 20,000 views, 1,500 likes and 100 comments. The other video stays at rank 12.

Say “It gained 30 places and doubled its views. Eight percent engagement gives 16 points. Adding 45 for rank and 35 for growth gives 96 out of 100. The second video shows why being in the top 20 alone is insufficient.”

## 3:00–4:00 · Follow the events

Open AWS activity. Read the timestamped timeline from the earliest entry upward. Expect a Lambda result, SNS publication and S3 brief write.

Say “SNS announces the trend. The planner gets its own SQS message. These messages decouple analysis from writing. The foreground worker processes each queue during the request.”

## 4:00–5:00 · Editorial handoff

Open Brief library. Read the hook and scroll to the four 0–30 second scenes. Download Markdown and JSON. Open Markdown in a text editor.

Say “The offline template turns a tea trend into a sound quiz. It includes narration, shot prompts and editing advice. A human decides what to film. This mode performs no model inference.”

## 5:00–6:00 · Replay

Click Replay snapshot. Expect zero new alerts and zero new briefs. Totals remain one and one. History stays 35 → 5.

Say “The worker recognizes the old timestamp. A conditional alert key and a separate brief key also protect against duplicate work.”

## 6:00–7:00 · Optional manual generation

Open Codex exchange. Download trend JSON and the prompt. Show sample-import.json from the project, select it and click Validate and import. Refresh data. Expect one trend and two brief versions. Import again to show duplicate rejection.

Say “This prepared file simulates a Codex response offline. For real generation I submit the prompt and exported data to Codex separately. The application checks structure, identity and timing before saving. A human still reviews accuracy.”

To show manual-only mode, reset, choose CODEX_MANUAL before the jump and repeat the first two buttons. Expect no automatic brief until import.

## Alternate automated run

Leave Streamlit running. In a second PowerShell in the same folder use the following only if the existing demo may be cleared.

```powershell
.\reset.ps1
.\demo.ps1
```

Expect initial rank 35, jump rank 5 with score 96, replay rank 5 with no new work. Refresh the dashboard. The CLI also writes exchange/brief.json and exchange/brief.md. Stop Streamlit with Ctrl+C in its terminal and run `.\shutdown.ps1`.
