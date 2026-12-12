# Put it online

**GitHub Pages can't run this app.** Pages only serves static files. Ours has a Python server that calls Claude and Tavily. Putting the keys in the page instead would let anyone copy and spend them.

## Cloudflare (chosen path): a tunnel on our own domain

The app stays on one laptop. Cloudflare gives it a public address such as `handled.YOURDOMAIN`. No code changes.

Checked on Dec 12, 2026:

- **Workers directly: no.** Python Workers run FastAPI, but our app crashed at startup in a local test, inside a library the Claude SDK needs.
- **Containers: not today.** Needs the $5 a month Workers plan, plus Docker or a Git-connected build. The first deploy is slow.

```bash
# Terminal 1: the app. caffeinate keeps the laptop awake.
APP_MODE=live MAX_LIVE_CHECKS=200 caffeinate -dimsu uv run uvicorn backend.app:app --port 8010

# Terminal 2: quick test with a random address. Open it on a phone, off the venue Wi-Fi, then Ctrl-C.
brew install cloudflared
cloudflared tunnel --url http://localhost:8010

# Then the real address
cloudflared tunnel login                 # opens the browser, pick the domain
cloudflared tunnel create handled
cloudflared tunnel route dns handled handled.YOURDOMAIN
cloudflared tunnel run --url http://localhost:8010 handled
```

Keep the laptop plugged in, lid open and online until judging ends. If the venue network blocks the tunnel, use a phone hotspot. If it isn't working by 2:25pm, use Render.

## Fallback: Render, free, connected to GitHub (about 5 minutes)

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
