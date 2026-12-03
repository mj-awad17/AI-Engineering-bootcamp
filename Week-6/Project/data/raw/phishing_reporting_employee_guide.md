# How to Spot and Report Phishing & Suspicious Messages

## 1. One-Click Reporting
Do **not** forward suspicious emails as regular attachments. Instead, click the **Report Phish** button in Outlook/Gmail, which automatically submits the full MIME headers to the SecOps SOAR pipeline (`phish-triage@aegistech.com`). For suspicious Slack DMs or SMS (smishing), take a screenshot and submit it via **ServicePortal > Report Security Incident** or `#secops-help`.

## 2. If You Clicked a Link or Entered Credentials
1. **Immediately** disconnect from Wi-Fi / unplug Ethernet (do not power off the laptop).
2. Call the 24/7 SecOps Hotline at **ext. 9111** (external: `+1-800-555-9111`) within 15 minutes.
3. Never attempt to delete browser history or logs; SecOps needs forensic artifacts for triage.

## 3. Red Flags
Watch for urgent wire-transfer requests, unexpected Okta MFA push notifications (MFA fatigue), lookalike domains (e.g., `aegistech-support.com`), and password-protected ZIP attachments.
