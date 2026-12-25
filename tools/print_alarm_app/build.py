"""Build, sign and check the Print alarm APK. Needs numpy, a JDK and Google's command-line SDK.

    python tools/print_alarm_app/build.py            tests + APK + checks
    python tools/print_alarm_app/build.py --test     only the tests
    python tools/print_alarm_app/build.py --new-key  once: make the signing key (never overwrites)

Folders (change with the environment variables of the same name):
    ALARM_JDK   C:/Android-build/jdk/<only folder inside>
    ALARM_SDK   C:/Android-build/sdk
    ALARM_KEYS  ~/Documents/print-alarm-key     the signing key: OUTSIDE the repo, needed for every update
                                                v3.9: optional print-live.txt there (line 1 site, line 2 live
                                                key) is built into the APK, so the app follows the website's
                                                prints with no tap (owner 2026-12-19). Never in the repo.
    ALARM_OUT   C:/Android-build/out            the APK lands here, never in the repo
"""
import argparse, os, re, secrets, shutil, subprocess, sys, wave, zipfile
from pathlib import Path

VERSION_CODE, VERSION_NAME = 25, "3.21"          # raise BOTH numbers for every APK he installs
MIN_SDK, TARGET_SDK, TOOLS = 28, 36, "36.0.0"
PACKAGE = "app.yours3d.printalarm"

HERE = Path(__file__).resolve().parent
JDK = Path(os.environ.get("ALARM_JDK") or next(iter(sorted(Path("C:/Android-build/jdk").glob("jdk*"))), "jdk-not-found"))
SDK = Path(os.environ.get("ALARM_SDK", "C:/Android-build/sdk"))
KEYS = Path(os.environ.get("ALARM_KEYS", Path.home() / "Documents" / "print-alarm-key"))
OUT = Path(os.environ.get("ALARM_OUT", "C:/Android-build/out"))
WORK = OUT / "work"
BT = SDK / "build-tools" / TOOLS
ANDROID = SDK / "platforms" / f"android-{TARGET_SDK}" / "android.jar"
KEYSTORE, PASSFILE = KEYS / "print-alarm.p12", KEYS / "print-alarm-password.txt"
LIVEFILE = KEYS / "print-live.txt"
SITES = ("yours3dindia.com", "sparky3dcraft.tech")


def run(*cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"FAILED: {Path(str(cmd[0])).name}\n{r.stdout}\n{r.stderr}")
    return r.stdout + r.stderr


def java(jar, main, *args):
    return run(JDK / "bin/java", "-cp", jar, main, *args)


def tests():
    out = WORK / "test"
    out.mkdir(parents=True)
    src = HERE / "src/app/yours3d/printalarm"
    run(JDK / "bin/javac", "-encoding", "UTF-8", "-Xlint:all,-options,-serial", "-Werror", "--release", "8", "-d", out,
        src / "LinkParser.java", src / "AlarmBook.java", src / "Swap.java", src / "Report.java", src / "Json.java", src / "FeedPlan.java", src / "Heard.java", HERE / "test/app/yours3d/printalarm/Tests.java")
    print("tests:", java(out, f"{PACKAGE}.Tests").strip())


def sounds(folder, rate=32000):
    """Three alarm sounds, 2 s loops, made here so there is nothing to license. 1-3 kHz: loudest on a phone."""
    import numpy as np
    t = np.arange(rate * 2) / rate

    def beacon():
        v = np.zeros_like(t)
        for start, f in [(0.00, 1175), (0.22, 1480), (0.44, 1175), (0.66, 1480), (1.10, 1175), (1.32, 1480)]:
            x = t - start
            edge = np.clip(np.minimum(x / 0.004, (0.18 - x) / 0.012), 0, 1)
            v += edge * sum(a * np.sin(2 * np.pi * f * k * x) for k, a in ((1, 0.62), (2, 0.34), (3, 0.16)))
        return v

    def bells():
        v = np.zeros_like(t)
        for start, f in [(0.0, 1319), (0.3, 1568), (0.6, 2093), (1.0, 1319), (1.3, 1568), (1.6, 2093)]:
            x = (t - start) % 2  # the tail runs into the next loop
            v += np.minimum(x / 0.003, 1) * sum(a * np.exp(-x * d) * np.sin(2 * np.pi * f * k * x)
                                                for k, a, d in ((1, 0.6, 4), (2.0, 0.3, 6), (2.76, 0.22, 9), (5.4, 0.08, 16)))
        return v

    def siren():
        f = 1500 - 650 * np.cos(2 * np.pi * t)  # 850 to 2150 Hz, once a second
        ph = 2 * np.pi * np.cumsum(f) / rate
        return 0.6 * np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)

    for make in (beacon, bells, siren):
        v = make()
        data = (v / np.abs(v).max() * 31000).astype("<i2")
        with wave.open(str(folder / f"{make.__name__}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(data.tobytes())


def new_key():
    if KEYSTORE.exists() or PASSFILE.exists():
        sys.exit(f"A key already exists in {KEYS}. Keep it: a new key cannot update the installed app.")
    if HERE.parent.parent in KEYS.resolve().parents:
        sys.exit("The key must be outside the repo (the repo is public).")
    KEYS.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":  # only this Windows user may read it
        run("icacls", KEYS, "/inheritance:r", "/grant:r", f"{os.environ['USERNAME']}:(OI)(CI)F")
    PASSFILE.write_text(secrets.token_urlsafe(24), encoding="ascii")
    run(JDK / "bin/keytool", "-genkeypair", "-keystore", KEYSTORE, "-storetype", "PKCS12", "-storepass:file", PASSFILE,
        "-alias", "printalarm", "-keyalg", "RSA", "-keysize", "3072", "-validity", "18250", "-dname", "CN=Print alarm")
    print("key made in", KEYS)


def feed_values(out):
    """v3.9: the website's live feed site + key from the private folder, built in (empty = he taps a link once)."""
    site = key = ""
    if LIVEFILE.exists():
        lines = [l.strip() for l in LIVEFILE.read_text(encoding="utf-8").splitlines() if l.strip()]
        if len(lines) == 2 and lines[0] in SITES and re.fullmatch(r"[A-Za-z0-9]{16,80}", lines[1]):
            site, key = lines
        else:
            sys.exit(f"FAILED: {LIVEFILE} must hold 2 lines: the site ({' or '.join(SITES)}) and the live key")
    out.write_text('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                   f'    <string name="feed_site" translatable="false">{site}</string>\n'
                   f'    <string name="feed_key" translatable="false">{key}</string>\n</resources>\n', encoding="utf-8")
    print("live feed:", f"built in for {site}" if key else "not built in (a website alarm link gives it)")


def build():
    gen, classes, dex = WORK / "gen", WORK / "classes", WORK / "dex"
    for d in (gen, classes, dex, WORK / "raw/raw", WORK / "raw/values"):
        d.mkdir(parents=True)
    sounds(WORK / "raw/raw")
    feed_values(WORK / "raw/values/feed.xml")
    run(BT / "aapt2", "compile", "--dir", HERE / "res", "-o", WORK / "res.zip")
    run(BT / "aapt2", "compile", "--dir", WORK / "raw", "-o", WORK / "raw.zip")
    base = WORK / "base.apk"
    run(BT / "aapt2", "link", "-o", base, "-I", ANDROID, "--manifest", HERE / "AndroidManifest.xml", "--java", gen,
        "--min-sdk-version", MIN_SDK, "--target-sdk-version", TARGET_SDK,
        "--version-code", VERSION_CODE, "--version-name", VERSION_NAME, WORK / "res.zip", WORK / "raw.zip")
    # -bootclasspath android.jar: code that Android does not have cannot compile
    run(JDK / "bin/javac", "-encoding", "UTF-8", "-source", "8", "-target", "8", "-Xlint:all,-options,-deprecation,-serial,-this-escape", "-Werror",
        "-bootclasspath", os.pathsep.join(map(str, (ANDROID, BT / "core-lambda-stubs.jar"))), "-d", classes,
        *sorted((HERE / "src").rglob("*.java")), *gen.rglob("*.java"))
    java(BT / "lib/d8.jar", "com.android.tools.r8.D8", "--release", "--min-api", MIN_SDK, "--lib", ANDROID,
         "--output", dex, *classes.rglob("*.class"))
    with zipfile.ZipFile(base, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(dex / "classes.dex", "classes.dex")
    run(BT / "zipalign", "-f", "-P", "16", "4", base, WORK / "aligned.apk")
    apk = OUT / f"PrintAlarm-{VERSION_NAME}.apk"
    java(BT / "lib/apksigner.jar", "com.android.apksigner.ApkSignerTool", "sign", "--ks", KEYSTORE,
         "--ks-pass", f"file:{PASSFILE}", "--v4-signing-enabled", "false", "--out", apk, WORK / "aligned.apk")
    return apk


def lint():
    """Google's lint: finds calls that older Android versions do not have. Each source FILE must be listed;
    with a folder it silently reads no Java at all (found by breaking a copy on purpose)."""
    d = WORK / "lint"
    d.mkdir(parents=True)
    manifest = (HERE / "AndroidManifest.xml").read_text(encoding="utf-8").replace(
        "<uses-permission", f'<uses-sdk android:minSdkVersion="{MIN_SDK}" android:targetSdkVersion="{TARGET_SDK}" />\n    <uses-permission', 1)
    (d / "AndroidManifest.xml").write_text(manifest, encoding="utf-8")
    files = [*(HERE / "src").rglob("*.java"), *(WORK / "gen").rglob("*.java")]
    (d / "project.xml").write_text("\n".join([
        f'<project><sdk dir="{SDK.as_posix()}"/>',
        f'<module name="app" android="true" library="false" compile-sdk-version="{TARGET_SDK}">',
        f'<manifest file="{(d / "AndroidManifest.xml").as_posix()}"/>',
        f'<resource dir="{(HERE / "res").as_posix()}"/><resource dir="{(WORK / "raw").as_posix()}"/>',
        *(f'<src file="{f.as_posix()}"/>' for f in files),
        f'<classes dir="{(WORK / "classes").as_posix()}"/></module></project>']), encoding="utf-8")
    env = dict(os.environ, JAVA_HOME=str(JDK))
    r = subprocess.run([str(SDK / "cmdline-tools/latest/bin/lint.bat"), "--project", "project.xml", "--text", "stdout",
                        "--disable", "MissingVersion,OldTargetApi,DataExtractionRules,ApplySharedPref"],
                       cwd=d, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    errors = re.search(r"(\d+) errors?, (\d+) warnings?", r.stdout)
    if "No issues found" not in r.stdout and (not errors or errors.group(1) != "0"):
        sys.exit(f"LINT FAILED\n{r.stdout}\n{r.stderr}")
    print("lint:", "no issues" if not errors else r.stdout.strip())


def check(apk):
    """Read the finished APK back with Google's tools."""
    sig = java(BT / "lib/apksigner.jar", "com.android.apksigner.ApkSignerTool", "verify", "--verbose", "--print-certs", apk)
    run(BT / "zipalign", "-c", "-P", "16", "4", apk)
    badge = run(BT / "aapt2", "dump", "badging", apk)
    tree = run(BT / "aapt2", "dump", "xmltree", "--file", "AndroidManifest.xml", apk)
    perms = sorted(re.findall(r"uses-permission: name='android\.permission\.(\w+)'", badge))
    allowed = sorted(["USE_EXACT_ALARM", "SCHEDULE_EXACT_ALARM", "RECEIVE_BOOT_COMPLETED", "POST_NOTIFICATIONS",
                      "USE_FULL_SCREEN_INTENT", "FOREGROUND_SERVICE", "FOREGROUND_SERVICE_SYSTEM_EXEMPTED", "VIBRATE",
                      "WAKE_LOCK", "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS", "INTERNET", "ACCESS_NETWORK_STATE"])
    # every component with what it says about "exported"
    parts = re.split(r"\n\s+E: (?=activity|service|receiver|provider)", tree)[1:]
    exported = sorted(re.search(r'name\(0x\w+\)="([^"]+)"', p).group(1) for p in parts if re.search(r"exported\(0x\w+\)=true", p))
    with zipfile.ZipFile(apk) as z:
        wavs = [i for i in z.infolist() if i.filename.endswith(".wav")]
        stored = len(wavs) == 3 and all(i.compress_type == zipfile.ZIP_STORED for i in wavs)
    results = {
        "signature valid (v3, for Android 9 and later)": "(APK Signature Scheme v3): true" in sig,
        "package and version": f"name='{PACKAGE}' versionCode='{VERSION_CODE}' versionName='{VERSION_NAME}'" in badge,
        "only the listed permissions (INTERNET only for the reports and the live feed)": perms == allowed,
        "only 2 doors from outside + the listener only Android may open": [e.rsplit(".", 1)[1] for e in exported] == ["LinkActivity", "MainActivity", "PrinterNews"] and "BIND_NOTIFICATION_LISTENER_SERVICE" in tree,
        "link yours3dalarm:// with BROWSABLE and DEFAULT": all(s in tree for s in ('scheme(0x01010027)="yours3dalarm"', "category.BROWSABLE", "category.DEFAULT")),
        "5 parts work before the first unlock (v3.6: + the feed timer)": sum("directBootAware(0x01010505)=true" in p for p in parts) == 5,
        "not debuggable": "application-debuggable" not in badge,
        "3 alarm sounds inside, not compressed": stored,
    }
    for what, good in results.items():
        print("PASS" if good else "FAIL", what)
    print(re.search(r"certificate SHA-256 digest: \w+", sig).group(0))
    print(f"{apk}  {apk.stat().st_size / 1024:.0f} KB")
    if not all(results.values()):
        sys.exit(f"CHECKS FAILED\nexported: {exported}\npermissions: {perms}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--new-key", action="store_true")
    a = ap.parse_args()
    if a.new_key:
        new_key()
        sys.exit()
    shutil.rmtree(WORK, ignore_errors=True)
    tests()
    if not a.test:
        apk = build()
        lint()
        check(apk)
