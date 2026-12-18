"""Build, sign and check the Yours3D Work APK (our own work profile, like Island/Shelter but nothing locked).
Same tools as tools/print_alarm_app/build.py: a JDK and Google's command-line SDK.

    python tools/workspace_app/build.py            APK + lint + checks
    python tools/workspace_app/build.py --new-key  once: make the signing key (never overwrites)

Folders (environment variables of the same name):
    WORK_JDK   C:/Android-build/jdk/<only folder inside>
    WORK_SDK   C:/Android-build/sdk
    WORK_KEYS  ~/Documents/workspace-app-key   the signing key: OUTSIDE the repo, needed for every update
    WORK_OUT   C:/Android-build/out            the APK lands here, never in the repo
"""
import argparse, os, re, secrets, shutil, subprocess, sys, zipfile
from pathlib import Path

VERSION_CODE, VERSION_NAME = 11, "1.10"          # raise BOTH for every APK he installs
MIN_SDK, TARGET_SDK, TOOLS = 28, 36, "36.0.0"
PACKAGE = "app.yours3d.workspace"

HERE = Path(__file__).resolve().parent
JDK = Path(os.environ.get("WORK_JDK") or next(iter(sorted(Path("C:/Android-build/jdk").glob("jdk*"))), "jdk-not-found"))
SDK = Path(os.environ.get("WORK_SDK", "C:/Android-build/sdk"))
KEYS = Path(os.environ.get("WORK_KEYS", Path.home() / "Documents" / "workspace-app-key"))
OUT = Path(os.environ.get("WORK_OUT", "C:/Android-build/out"))
WORK = OUT / "work_workspace"
BT = SDK / "build-tools" / TOOLS
ANDROID = SDK / "platforms" / f"android-{TARGET_SDK}" / "android.jar"
KEYSTORE, PASSFILE = KEYS / "workspace.p12", KEYS / "workspace-password.txt"


def run(*cmd, cwd=None, env=None):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd, env=env)
    if r.returncode:
        sys.exit(f"FAILED: {Path(str(cmd[0])).name}\n{r.stdout}\n{r.stderr}")
    return r.stdout + r.stderr


def java(jar, main, *args):
    return run(JDK / "bin/java", "-cp", jar, main, *args)


def new_key():
    if KEYSTORE.exists() or PASSFILE.exists():
        sys.exit(f"A key already exists in {KEYS}. Keep it: a new key cannot update the installed app.")
    if HERE.parent.parent in KEYS.resolve().parents:
        sys.exit("The key must be outside the repo (the repo is public).")
    KEYS.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        run("icacls", KEYS, "/inheritance:r", "/grant:r", f"{os.environ['USERNAME']}:(OI)(CI)F")
    PASSFILE.write_text(secrets.token_urlsafe(24), encoding="ascii")
    run(JDK / "bin/keytool", "-genkeypair", "-keystore", KEYSTORE, "-storetype", "PKCS12", "-storepass:file", PASSFILE,
        "-alias", "workspace", "-keyalg", "RSA", "-keysize", "3072", "-validity", "18250", "-dname", "CN=Yours3D Work")
    print("key made in", KEYS)


def build():
    gen, classes, dex = WORK / "gen", WORK / "classes", WORK / "dex"
    for d in (gen, classes, dex):
        d.mkdir(parents=True)
    run(BT / "aapt2", "compile", "--dir", HERE / "res", "-o", WORK / "res.zip")
    base = WORK / "base.apk"
    run(BT / "aapt2", "link", "-o", base, "-I", ANDROID, "--manifest", HERE / "AndroidManifest.xml", "--java", gen,
        "--min-sdk-version", MIN_SDK, "--target-sdk-version", TARGET_SDK,
        "--version-code", VERSION_CODE, "--version-name", VERSION_NAME, WORK / "res.zip")
    run(JDK / "bin/javac", "-encoding", "UTF-8", "-source", "8", "-target", "8", "-Xlint:all,-options,-deprecation,-serial,-this-escape", "-Werror",
        "-bootclasspath", os.pathsep.join(map(str, (ANDROID, BT / "core-lambda-stubs.jar"))), "-d", classes,
        *sorted((HERE / "src").rglob("*.java")), *gen.rglob("*.java"))
    java(BT / "lib/d8.jar", "com.android.tools.r8.D8", "--release", "--min-api", MIN_SDK, "--lib", ANDROID,
         "--output", dex, *classes.rglob("*.class"))
    with zipfile.ZipFile(base, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(dex / "classes.dex", "classes.dex")
    run(BT / "zipalign", "-f", "-P", "16", "4", base, WORK / "aligned.apk")
    apk = OUT / f"Yours3DWork-{VERSION_NAME}.apk"
    java(BT / "lib/apksigner.jar", "com.android.apksigner.ApkSignerTool", "sign", "--ks", KEYSTORE,
         "--ks-pass", f"file:{PASSFILE}", "--v4-signing-enabled", "false", "--out", apk, WORK / "aligned.apk")
    return apk


def lint():
    """Google's lint (calls older Android does not have). Every source FILE listed: a folder reads no Java at all."""
    d = WORK / "lint"
    d.mkdir(parents=True)
    manifest = (HERE / "AndroidManifest.xml").read_text(encoding="utf-8").replace(
        "<queries>", f'<uses-sdk android:minSdkVersion="{MIN_SDK}" android:targetSdkVersion="{TARGET_SDK}" />\n    <queries>', 1)
    (d / "AndroidManifest.xml").write_text(manifest, encoding="utf-8")
    files = [*(HERE / "src").rglob("*.java"), *(WORK / "gen").rglob("*.java")]
    (d / "project.xml").write_text("\n".join([
        f'<project><sdk dir="{SDK.as_posix()}"/>',
        f'<module name="app" android="true" library="false" compile-sdk-version="{TARGET_SDK}">',
        f'<manifest file="{(d / "AndroidManifest.xml").as_posix()}"/>',
        f'<resource dir="{(HERE / "res").as_posix()}"/>',
        *(f'<src file="{f.as_posix()}"/>' for f in files),
        f'<classes dir="{(WORK / "classes").as_posix()}"/></module></project>']), encoding="utf-8")
    env = dict(os.environ, JAVA_HOME=str(JDK))
    r = subprocess.run([str(SDK / "cmdline-tools/latest/bin/lint.bat"), "--project", "project.xml", "--text", "stdout",
                        "--disable", "MissingVersion,OldTargetApi,DataExtractionRules,SetTextI18n,HardcodedText,QueryAllPackagesPermission"],
                       cwd=d, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    errors = re.search(r"(\d+) errors?, (\d+) warnings?", r.stdout)
    if "No issues found" not in r.stdout and (not errors or errors.group(1) != "0"):
        sys.exit(f"LINT FAILED\n{r.stdout}\n{r.stderr}")
    print("lint:", "no issues" if not errors else r.stdout.strip())


def check(apk):
    sig = java(BT / "lib/apksigner.jar", "com.android.apksigner.ApkSignerTool", "verify", "--verbose", "--print-certs", apk)
    run(BT / "zipalign", "-c", "-P", "16", "4", apk)
    badge = run(BT / "aapt2", "dump", "badging", apk)
    tree = run(BT / "aapt2", "dump", "xmltree", "--file", "AndroidManifest.xml", apk)
    perms = sorted(re.findall(r"uses-permission: name='([\w.]+)'", badge))
    parts = re.split(r"\n\s+E: (?=activity|service|receiver|provider)", tree)[1:]
    name = lambda p: re.search(r'name\(0x\w+\)="([^"]+)"', p).group(1).split(".")[-1]
    exported = {name(p): ('permission(0x01010006)="android.permission.BIND_DEVICE_ADMIN"' in p)
                for p in parts if re.search(r"exported\(0x\w+\)=true", p)}
    results = {
        "signature valid (v3)": "(APK Signature Scheme v3): true" in sig,
        "package and version": f"name='{PACKAGE}' versionCode='{VERSION_CODE}' versionName='{VERSION_NAME}'" in badge,
        "only boot, install-request and delete-request permissions (+ Android's own DYNAMIC_RECEIVER one)": [p for p in perms if not p.endswith("DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION")] == ["android.permission.RECEIVE_BOOT_COMPLETED", "android.permission.REQUEST_DELETE_PACKAGES", "android.permission.REQUEST_INSTALL_PACKAGES"],
        "5 doors: Main, Freeze (re-checks the clock), Lister (answers only this app), Admin + Setup only Android may call": exported == {"Main": False, "Freeze": False, "Lister": False, "Admin": True, "Setup": True},
        "not debuggable": "application-debuggable" not in badge,
    }
    for what, good in results.items():
        print("PASS" if good else "FAIL", what)
    print(re.search(r"certificate SHA-256 digest: \w+", sig).group(0))
    print(f"{apk}  {apk.stat().st_size / 1024:.0f} KB")
    if not all(results.values()):
        sys.exit(f"CHECKS FAILED\nexported: {exported}\npermissions: {perms}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--new-key", action="store_true")
    a = ap.parse_args()
    if a.new_key:
        new_key()
        sys.exit()
    shutil.rmtree(WORK, ignore_errors=True)
    apk = build()
    lint()
    check(apk)
