# Put it online

**GitHub Pages can't run this app.** Pages only serves static files. Ours has a Python server that calls Claude and Tavily. Putting the keys in the page instead would let anyone copy and spend them.

## Render, free, connected to GitHub (about 5 minutes)

1. Sign in at https://render.com with GitHub and let it see this repo.
2. **New > Blueprint**, choose `heat-check-chicago`. It reads `render.yaml`.
3. Paste `ANTHROPIC_API_KEY` and `TAVILY_API_KEY` when asked, then **Apply**.
4. Open the `onrender.com` link on a phone, off the venue Wi-Fi. Run the heat example.

The free plan sleeps after about 15 quiet minutes and takes up to a minute to wake. **Open the link a few minutes before judging.** Every push to `main` redeploys, so stop pushing before the demo.

`MAX_LIVE_CHECKS` (200) protects the credits. After that, visitors get the saved run. Restart the service to reset the count.

## Backup: share from a laptop with ngrok

```bash
MAX_LIVE_CHECKS=200 uv run uvicorn backend.app:app --port 8000
ngrok http 8000
```

Works only while the laptop is awake and online. Visitors may see an ngrok notice first and tap through.
