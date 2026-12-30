# redactd browser extension

Hides personal data before you paste text into an AI chat, and puts it back in the reply. Chrome, Edge and Brave.

Build (from `apps/web`):

```bash
npm run extension
```

Try it: open `chrome://extensions`, turn on Developer mode, choose **Load unpacked** and pick `apps/extension/dist`.
`apps/extension/redactd-extension.zip` is the file to upload to the Chrome Web Store.

| | |
|---|---|
| On your device (default) | Pattern rules: emails, phone and account numbers, IDs, keys, plus your own list. **Names are usually missed.** Nothing is sent. |
| With the server (opt-in) | Adds names and places. The selected text is sent to the redactd API and not stored. |
| Send warning (opt-in) | On ChatGPT, Claude and Gemini, stops a message that holds personal data and offers to redact it. Patterns and your list only, so names are usually missed. The sites change their pages: test before each release. |
| Originals | Kept in the browser's session storage until it closes. Never written into a web page. |
| Permissions | The page you act on (`activeTab`), the right-click menu, storage. No access to other pages unless you turn on the send warning, which asks for the three chat sites. |
