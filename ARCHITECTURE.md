# Trend2Script architecture

The original Python collector supplies the optional regional YouTube fetcher. The new entry point shares a foreground worker between Streamlit and PowerShell. It makes each queue boundary visible without a permanent worker process. All boto3 services use dummy credentials and http://127.0.0.1:4576. Only live YouTube collection contacts an external content provider.

```mermaid
flowchart LR
  UI[Streamlit or CLI] --> C[Collector]
  SSM[SSM source setting] --> C
  C --> S3[(S3 snapshot)]
  C --> E[EventBridge Snapshot event]
  E --> Q[SQS jobs]
  Q --> A[Python consumer]
  S3 --> A
  A <--> L[Lambda score]
  A <--> D[(DynamoDB)]
  A --> N[SNS trend]
  N --> R[SQS alerts]
  R --> P[Planner]
  P --> B[(S3 brief)]
  P --> D
  B --> UI
  D --> UI
```

| Service | Teaching purpose |
|---|---|
| SSM /t2s/youtube | Read configuration separately from source code |
| S3 trend2script-local | Keep snapshots and briefs as JSON documents |
| EventBridge t2s-collect | Route events by source t2s.collect to a queue |
| SQS t2s-jobs and t2s-alerts | Buffer work, acknowledge after processing |
| Lambda t2s-score | Run pure Python 3.12 scoring in a Docker runtime |
| DynamoDB Trend2Script | Store last 50 measurements per video, alert snapshots, brief indexes and application events |
| SNS t2s-alerts | Publish detected trends to the planner queue and allow more subscribers |

The new rule matches events on demand. There is no background timer in this entry point. The legacy scheduled implementation is preserved. The application invokes Lambda after dequeuing the S3 pointer. The timeline is an application audit trail, not provider telemetry.

## Scoring

Each term is clamped to its range and rounded separately. Growth is relative to the previous observation. Engagement uses current totals. Missing likes and comments count as zero. Denominators have a minimum of one.

| Component | Formula | Demo |
|---|---|---|
| Rank | 45 × places gained / 30, capped at 45 | 45 |
| Growth | 35 × additional views / prior views, capped at 35 | 35 |
| Engagement | 20 × (likes + comments) / views / 0.10, capped at 20 | 16 |

Alert at score ≥65 and rank ≤20 with prior data. The demo score is 96. These weights are editorial choices. Unequal collection intervals affect growth and the score does not predict future popularity.

## Planning and replay

```mermaid
sequenceDiagram
    participant W as Worker
    participant D as DynamoDB
    participant H as Human
    participant S as S3
    W->>D: Conditional alert insert by source, region and video
    alt First alert in MOCK
        W->>S: Save template brief
        W->>D: Index by id and mode
    else First alert in CODEX_MANUAL
        W->>H: Export trend JSON
        H->>W: Import generated JSON
        W->>W: Validate fields, id and scene timing
        W->>S: Save manual brief
        W->>D: Index by id and mode
    else Replay
        W->>W: Skip old snapshot or existing alert
    end
```

Manual imports can coexist with MOCK for comparison. A duplicate cannot intentionally replace an indexed brief. Within a demo, one alert is retained per video until reset. Live alerts are retained indefinitely. This single-operator design does not guarantee exactly-once processing across crashes or concurrent writers. A failure between writing state and publishing can lose an alert. Reset only after completed runs. Queue receipts are acknowledged after callbacks, and stale messages after interruption can require a clean stack. Production would need a transactional outbox, retries and independent workers. Floci emulates services and cannot prove AWS IAM behavior or production scalability.
