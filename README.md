# shorts-factory

Makes and posts short videos for two channels on GitHub Actions, so no computer has to stay on.

- `worker/` - the video pipeline (script -> voice -> HyperFrames render -> QA) and the YouTube / Instagram /
  Facebook upload code.
- `ci/run.py` - runs it on a schedule: `produce` (every 2 h, at most 3 videos a day per channel),
  `poll` (every 10 min: phone Cancel / Approve / Reject taps and due Instagram/Facebook posts),
  `test` (renders one script without uploading).
- `output/*/job.json` - small status files committed after each run. Video files are kept 7 days as
  run artifacts only.

All logins live in GitHub Secrets (`WORKER_ENV`, `YT_CLIENT`, `YT_TOKEN_CPF`, `YT_TOKEN_NTM`,
`GATEWAY_URL`, `GATEWAY_TOKEN`); none are in this repository, and runs mask them in the logs.
Workflows only run on the schedule or by the owner's manual start, never from outside pull requests.
