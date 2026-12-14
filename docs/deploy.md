# Evaluation deployment

1. Use a private machine with Python 3.12, Docker Compose and local Ollama. Run the README setup. Keep the Ollama listener on loopback. Only the FastAPI process is a public origin.
2. Run `make up` and `make browser`. Confirm `docker ps` shows the HydraDB port bound to 127.0.0.1. Never route public traffic to Bolt, the admin port or Ollama. The compose file uses plaintext Bolt only on the local host.
3. For a short public demo run `cloudflared tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:8030`. Record the printed HTTPS address and run `APP_URL=https://your-assigned-host make browser`. Verify a new claim and check the downloaded document in output/playwright.
4. Keep the host powered on, awake, plugged in and online. A Quick Tunnel can expire. Verify the current address shortly before sharing it. Update the README and any entry link after a restart. See [Cloudflare's guidance](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).
5. Stop the tunnel before stopping the app. Stop only this project's database with `docker compose stop db` or `docker-compose stop db`. Keep the graph volume for reproduction. The benchmark uses local files under runs and needs the database running for inference.

For a durable pilot, first acquire model rights, a dedicated always-on host, audited TLS and access controls, encrypted storage and a tested retention policy. Budget for compute, monitoring and legal review. None of that infrastructure is included in the free demo.

For the hosted configuration use `CLAUSETRACE_READER=qwen make up` after downloading the specified 9B revision. The original local setup remains available for the released test. The server serializes 9B generation and checks the digest before every call. Verify the export names the expected reader. The rate limit and two in-flight request cap still apply. Avoid running sustained evaluation and a live walkthrough on the same 16 GB host. The MLX runner consumed substantially more memory during hundreds of calls than during a five-check session. Allow time for a cold start after idle periods.
