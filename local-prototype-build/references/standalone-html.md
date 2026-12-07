# Standalone single-file HTML bundle

Build a single self-contained HTML file of the dashboard (works offline, no server, no CDN):

- Inline `<style>` with the full `styles.css`.
- Replace `<script src="app.js"></script>` with inline JS; replace the `/api/...` fetch calls with `Promise.resolve({...embedded JSON...})` of the current dataset (incidents + stats + templates).
- Remove server-only controls (e.g. the Refresh/POST-scrape button) and their event handlers.
- Verify the inline JS with `node --check <tmp-file>` after extracting it from the HTML — a garbled embed breaks silently otherwise.
- Send to Telegram via a `MEDIA:/absolute/path/to/file` line in your reply — HTML arrives as a document.

Never embed secrets or tokens in the bundle.
