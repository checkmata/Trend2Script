# Questions to rehearse

**What is the contribution beyond the starting repository?**  
The original project alerts on rankings. Trend2Script adds multi-factor scoring, deterministic replay, an editorial workflow and a local dashboard. It reuses the YouTube collector and preserves the earlier deployment.

**Where is the AI?**  
CODEX_MANUAL uses an external human-operated Codex session. MOCK is deterministic template generation. The demo can validate a prepared import without inference or network access.

**Why use both SQS and SNS?**  
SQS buffers jobs for a consumer. SNS delivers one announcement to subscribers. A second subscription could notify a review team independently.

**Why EventBridge?**  
It selects events by source and routes them to the analysis queue. The demonstration triggers collection manually for repeatability.

**How do you know the score works?**  
The fixed example gives 45 + 35 + 16 = 96. Tests also cover zero views, saturation, no prior history, duplicate requests and a frozen Windows clock. These tests verify arithmetic and behavior. They do not establish predictive accuracy.

**Can you guarantee every result is a Short?**  
No. The optional collector filters popular Moroccan YouTube videos by duration up to 180 seconds. The API result is a proxy and may miss trends.

**What prevents duplicates?**  
An old snapshot is skipped. A conditional DynamoDB write admits one alert per video, region and source. Each mode gets one brief index. This assumes one active worker. Multiple independent systems would need stronger transactional guarantees.

**What if a generated brief is wrong?**  
Validation rejects malformed fields, mismatched IDs and invalid time ranges. Editorial quality, originality, rights and factual accuracy require human review.

**What remains unverified?**  
The supplied unit tests use an in-memory double. Run the integration test on Docker before claiming local service delivery. The AWS activity panel reads service metadata and application logs. No real cloud environment has been tested.

**What would you improve next?**  
Collect at fixed intervals, compare scores against later observations, add recovery for interrupted jobs and calibrate thresholds by region.
