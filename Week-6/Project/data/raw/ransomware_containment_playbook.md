# Ransomware Detection & Host Isolation Playbook (RESTRICTED - SecOps Admin)

## 1. Trigger Indicators
Triggered by CrowdStrike Falcon `IOA-Ransom-Behavior` alerts, sudden SMB volume spikes on port `445`, mass Volume Shadow Copy deletion (`vssadmin delete shadows`), or canary file modifications on file servers.

## 2. Immediate Containment Steps (First 15 Minutes)
1. **Network Contain Host** via CrowdStrike Falcon Console (`Hosts > Network Contain`) — preserves EDR C2 telemetry while severing all other network traffic.
2. **Disable User & Machine Accounts** in Okta and Active Directory (`Disable-ADAccount`).
3. **Snapshot Memory & Disk** before rebooting; **NEVER** shut down or reimage an infected host before forensic capture is confirmed by the Incident Commander.
4. **Block lateral SMB (`445`)** across affected VLAN segment in Panorama if >2 hosts exhibit encryption indicators.

## 3. Immutable Backup Verification
Clean restoration uses AWS Backup Vault Lock (WORM immutable snapshots retained 35 days) and Veeam Hardened Linux Repositories.
