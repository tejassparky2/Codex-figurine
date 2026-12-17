"""Open a print file on this PC from a link on the website ("Open 3D model").

The website stores only a key such as  kick-girl/figure .  The link is
    y3dprint://open/kick-girl/figure    open in the slicer (U1 -> Snapmaker Orca, A1 -> Bambu Studio)
    y3dprint://show/kick-girl/figure    open the folder with the file selected
Keys and files: docs/print_files.json (finished AND owner-approved files only).  Only keys listed there work, only .3mf files inside this repo,
and nothing from the link is ever run or used as a path.

    python scripts/open_print_file.py open kick-girl/figure [--dry-run]
    python scripts/open_print_file.py check          every key: is the file there?
    python scripts/open_print_file.py register       switch the links on for this Windows user
    python scripts/open_print_file.py unregister     switch them off
"""
import json, re, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LIST = REPO / "docs" / "print_files.json"
SLICER = {"U1": r"C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe",
          "A1": r"C:\Program Files\Bambu Studio\bambu-studio.exe"}
KEY = re.compile(r"[a-z0-9-]{1,40}/[a-z0-9-]{1,40}")
LINK = re.compile(r"y3dprint://(open|show)/([a-z0-9-]{1,40}/[a-z0-9-]{1,40})/?")
REG = r"Software\Classes\y3dprint"


class Refused(Exception):
    pass


def lookup(key):
    """(path, printer) for a key, or Refused with a message for the owner."""
    if not KEY.fullmatch(key):
        raise Refused("This link is not valid.")
    row = json.loads(LIST.read_text(encoding="utf-8"))["files"].get(key)
    if row is None:
        raise Refused(f"No print file is listed for {key} yet.")
    if row.get("hold"):                                            # still being fixed: never offered at all
        raise Refused(f"{key} is not ready to print yet.\n\n{row['hold']}")
    if not row.get("file"):
        raise Refused(f"The print file for {key} is not made yet.")
    path = (REPO / row["file"]).resolve()
    if path.suffix.lower() != ".3mf" or not path.is_relative_to(REPO):
        raise Refused(f"The file listed for {key} is not a print file in the figurines folder.")
    if not path.is_file():
        raise Refused(f"The file for {key} was moved or deleted:\n\n{path}")
    if row["printer"] not in SLICER:
        raise Refused(f"No printer is set for {key}.")
    return path, row["printer"]


def command(action, key):
    path, printer = lookup(key)
    if action == "show":
        return f'explorer.exe /select,"{path}"'
    return [SLICER[printer], str(path)]


def say(text):
    import ctypes
    ctypes.windll.user32.MessageBoxW(0, text, "Yours3D print file", 0x40 | 0x40000)


def main(argv):
    if len(argv) == 1 and argv[0].startswith("y3dprint:"):        # called by Windows from a link
        m = LINK.fullmatch(argv[0])
        try:
            if not m:
                raise Refused("This link is not valid.")
            subprocess.Popen(command(*m.groups()))
        except Refused as e:
            say(str(e))
        except Exception as e:
            say(f"Could not open the file: {e}")
        return 0
    if argv[:1] == ["check"]:
        bad = 0
        for key, row in json.loads(LIST.read_text(encoding="utf-8"))["files"].items():
            try:
                print("OK   ", key, "->", lookup(key)[0].name)
            except Refused as e:
                missing = bool(row.get("file")) and not row.get("hold")
                bad += missing
                print("ERROR" if missing else "-    ", key, "->", str(e).replace("\n", " "))
        return 1 if bad else 0
    if argv[:1] in (["open"], ["show"]) and len(argv) >= 2:
        try:
            cmd = command(argv[0], argv[1])
        except Refused as e:
            print("REFUSED:", e)
            return 1
        print(cmd)
        if "--dry-run" not in argv:
            subprocess.Popen(cmd)
        return 0
    if argv[:1] == ["register"]:
        import winreg
        exe = Path(sys.executable).with_name("pythonw.exe")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG) as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "URL:Yours3D print file")
            winreg.SetValueEx(k, "URL Protocol", 0, winreg.REG_SZ, "")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG + r"\shell\open\command") as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, f'"{exe}" "{Path(__file__).resolve()}" "%1"')
        print("Links switched on for this Windows user.")
        return 0
    if argv[:1] == ["unregister"]:
        import winreg
        for sub in (r"\shell\open\command", r"\shell\open", r"\shell", ""):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, REG + sub)
            except FileNotFoundError:
                pass
        print("Links switched off.")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
