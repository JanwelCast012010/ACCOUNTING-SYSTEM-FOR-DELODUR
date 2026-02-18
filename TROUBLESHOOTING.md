# Troubleshooting

---

## Print Button Doesn't Work (No new window / Nothing opens)

**Symptom:** Clicking "Print" on journal entries does nothing on some computers, but works on others.

**Cause:** The browser's **pop-up blocker** is blocking the print window. Print opens a new window/tab; if it’s blocked, nothing appears.

**Fix:**

1. **Allow pop-ups for this site**
   - **Chrome / Edge:** Click the pop-up icon (🚫) in the address bar → "Always allow pop-ups from localhost"
   - **Firefox:** Click the shield/lock icon → "Options" → Turn off "Block pop-up windows" for this site
   - **Or:** Browser Settings → Site permissions / Privacy → Pop-ups → Add `http://localhost:5001` to allowed sites

2. **Use Firefox or another browser** if your current browser blocks it.

3. **Disable pop-up blocker for localhost**  
   Some corporate/restricted setups block pop-ups; IT may need to add an exception for your accounting URL.

---

## Can't Access Localhost

## Server is Running ✅
The server is running on port 5001. Here's how to access it:

## Try These URLs:

1. **http://localhost:5001**
2. **http://127.0.0.1:5001**
3. **http://0.0.0.0:5001**

## Common Issues:

### 1. Browser Cache
- Clear your browser cache
- Try a different browser
- Try incognito/private mode

### 2. Firewall
- Windows Firewall might be blocking
- Check if port 5001 is allowed

### 3. Wrong Port
- Make sure you're using port **5001** (not 5000)
- Check the terminal output for the correct URL

### 4. Server Not Responding
- Check if the server window shows any errors
- Restart the server (close and run `start-server.bat` again)

### 5. Try Different Browser
- Chrome
- Firefox
- Edge
- Brave

## Quick Fix:

1. Stop the server (Ctrl+C in the terminal)
2. Restart: Double-click `start-server.bat`
3. Look for the message: "Open your browser to: http://localhost:5001"
4. Copy that exact URL and paste it in your browser

## Still Not Working?

Check the terminal/command window for error messages and share them.

